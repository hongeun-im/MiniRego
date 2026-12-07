"""Translate an analyzed MiniRego AST to classical three-address code."""

import json
import math
from urllib.parse import quote

import rego_ast as ast
from semantic.resolver import _children
from semantic.symtab import build_symtab
from .tac import ARRAY, BOOL, COMPARE, END, NULL, NUM, OBJECT, SET, STR, Code, Program


# To enforce a condition, jump on its opposite.
REL = {"==": "!=", "!=": "==", "<": ">=", "<=": ">", ">": "<=", ">=": "<"}


class GenerationError(ValueError):
    def __init__(self, node, message):
        super().__init__(message)
        self.loc = node.loc


class _Need(GenerationError):
    """Another positive body expression may supply this variable."""


def _scalar(n):
    if isinstance(n, ast.String):
        return STR, json.dumps(n.value)
    if isinstance(n, ast.Number):
        if isinstance(n.value, float) and not math.isfinite(n.value):
            raise GenerationError(n, "non-finite numeric literal")
        return NUM, n.value
    if isinstance(n, ast.Boolean):
        return BOOL, int(n.value)
    if isinstance(n, ast.Null):
        return NULL, 0
    return None


class _Generator(Code):
    def __init__(self, module, symbols):
        super().__init__()
        self.symbols = symbols
        self.rules = {e.name: e for e in symbols.entries.values() if e.category == "rule"}
        self.paths = {symbols.path(n): n for n in self.rules}
        self.package = module.package.terms[1:]
        self.edges = {n: set() for n in self.rules}
        self.constants = {}

    def literal(self, tag, raw):
        key = (tag, str(raw))
        if key not in self.constants:
            self.constants[key] = self.fresh("k")
        return self.constants[key]

    def invoke(self, target, args, *, local=False, optional=False):
        if local:
            self.edges[self.current].add(target)
            target = "rule_" + target

        back = self.fresh("resume")
        for i, arg in enumerate(args):
            self.assign(f"arg{i}", arg)
        self.assign("ra", self.continuation(back))
        self.jump(target)

        self.mark(back)
        val = self.let("result")
        if not optional:
            self.branch(val, "==", 0, self.fail)
        return val

    def scan(self, src, need_key=True):
        """Produce one entry. Subsequent failures jump back for the next."""
        kind = self.read(src)
        self.branch(kind, "<", ARRAY, self.fail)
        p = self.addr(src, 3)
        idx = self.let("0", "index") if need_key else None
        loop, ready = self.fresh("scan"), self.fresh("entry")

        self.mark(loop)
        self.branch(self.read(p), "==", END, self.fail)
        key, val = None, self.let(p, "value")

        if need_key:
            key, other = self.let(p, "key"), self.fresh("nonarray")
            self.branch(kind, "!=", ARRAY, other)
            self.assign(key, self.box(NUM, idx))
            self.emit(f"{idx} = {idx} + 1")
            self.jump(ready)
            self.mark(other)

        self.branch(kind, "!=", OBJECT, ready)
        self.assign(val, self.after(p))

        self.mark(ready)
        self.assign(p, self.after(val))
        self.fail = loop
        return key, val

    def predicate(self, val):
        ok = self.fresh("truth")
        self.branch(self.read(val), "!=", BOOL, ok)
        self.branch(self.read(val, 1), "==", 0, self.fail)
        self.mark(ok)

    def test_scalar(self, value, op, scalar):
        tag, raw = scalar
        kind = self.read(value)
        if op == "==":
            self.branch(kind, "!=", tag, self.fail)
            self.branch(self.read(value, 1), "!=", raw, self.fail)
            return

        same, passed = self.fresh("same_type"), self.fresh("passed")
        self.branch(kind, "==", tag, same)
        self.branch(kind, REL[op], tag, self.fail)
        self.jump(passed)
        self.mark(same)
        self.branch(self.read(value, 1), REL[op], raw, self.fail)
        self.mark(passed)

    def numeric(self, node, op, a, b):
        if op in ("|", "&"):
            return self.set_op(op, a, b, self.fail)
        if op not in ("+", "-", "*", "/", "%"):
            raise GenerationError(node, f"unknown operator {op}")

        out = self.fresh()
        join = self.fresh("arithmetic")
        if op == "-":
            numbers = self.fresh("numbers")
            self.branch(self.read(a), "!=", SET, numbers)
            self.assign(out, self.set_op("-", a, b, self.fail))
            self.jump(join)
            self.mark(numbers)

        for val in (a, b):
            self.branch(self.read(val), "!=", NUM, self.fail)
        x, y = self.read(a, 1), self.read(b, 1)
        if op in ("/", "%"):
            self.branch(y, "==", 0, self.fail)
        if op == "%":
            for v in (x, y):
                self.branch(self.let(f"{v} % 1"), "!=", 0, self.fail)

        raw = self.let(f"{x} {op} {y}")
        self.assign(out, self.box(NUM, raw))
        if op == "-":
            self.mark(join)
        return out

    def term(self, n):
        scalar = _scalar(n)
        if scalar is not None:
            return self.literal(*scalar)

        if isinstance(n, ast.Array):
            return self.collection(ARRAY, [self.term(x) for x in n.items])

        if isinstance(n, (ast.Var, ast.Ref)):
            return self.reference(n)

        if isinstance(n, ast.Call):
            args = [self.term(x) for x in n.args]
            entry = getattr(n, "entry", None)
            if entry is None:
                raise GenerationError(n, f"unresolved function {n.name}")
            if entry.category == "builtin":
                return self.invoke("builtin." + entry.name, args)
            if entry.category == "rule":
                return self.invoke(entry.name, args, local=True)

            head, dot, tail = n.name.partition(".")
            alias = self.symbols.lookup(head)
            name = n.name
            if head != "data" and getattr(alias, "category", None) == "import":
                name = str(alias.path) + dot + tail
            if name in self.paths:
                target = self.rules[self.paths[name]]
                if target.kind != "function" or target.arity != len(args):
                    raise GenerationError(n, f"invalid call to {name}")
                return self.invoke(target.name, args, local=True)
            return self.invoke("external." + quote(name, safe="."), args)

        if isinstance(n, ast.UnaryMinus):
            val = self.term(n.operand)
            self.branch(self.read(val), "!=", NUM, self.fail)
            return self.box(NUM, self.let(f"- {self.read(val, 1)}"))

        if isinstance(n, ast.BinOp):
            if n.op in ("=", ":="):
                self.binding(n)
                return self.literal(BOOL, 1)
            a, b = self.term(n.left), self.term(n.right)
            if n.op in REL:
                cmp = self.compare(a, b)
                return self.box(BOOL, self.let(f"{cmp} {n.op} 0"))
            return self.numeric(n, n.op, a, b)

        raise GenerationError(n, f"unsupported term {type(n).__name__}")

    def local(self, var):
        if var.name not in self.env:
            raise _Need(var, f"variable {var.name} has no ground binding")
        return self.env[var.name]

    def reference(self, n):
        head, *keys = n.terms if isinstance(n, ast.Ref) else [n]
        if isinstance(head, ast.Call):
            value = self.term(head)
        else:
            e = getattr(head, "entry", None)
            if head.name == "_":
                raise _Need(head, "wildcard used as a ground value")
            if e is None:
                raise GenerationError(head, f"unresolved name {head.name}")

            if e.category == "local":
                value = self.local(head)
            elif e.category == "rule":
                value = self.invoke(e.name, [], local=True)
            else:
                root = head.name
                if e.category == "import":
                    base, *path = e.path.terms
                    root, keys = base.name, path + keys
                value, keys = self.document(root, keys)

        for key in keys:
            wildcard = isinstance(key, ast.Var) and key.name == "_"
            actual, value = self.scan(value, need_key=not wildcard)
            self.match(key, actual)
        return value

    def document(self, root, keys):
        if root == "data":
            size = len(self.package)
            if keys[:size] == self.package and len(keys) > size:
                name = keys[size]
                if isinstance(name, ast.String) and name.value in self.rules:
                    target = self.rules[name.value]
                    if target.kind == "function":
                        raise GenerationError(name, "function used as a document")
                    return self.invoke(name.value, [], local=True), keys[size + 1:]

            # A dynamic key or a reference to a parent document can reach
            # local rules. Include the rules consistent with the static keys.
            possible = []
            for e in self.rules.values():
                path = self.package + [ast.String(e.name)]
                literals = (ast.String, ast.Number, ast.Boolean, ast.Null, ast.Array)
                overlaps = all(not isinstance(k, literals) or k == part
                               for k, part in zip(keys, path))
                if e.kind != "function" and overlaps:
                    possible.append(e.name)
            if possible:
                return self.overlay(root, self.package, possible), keys

        self.branch(root, "==", 0, self.fail)
        return root, keys

    def overlay(self, base, path, names):
        dest = self.let(base)
        present = self.fresh("document")
        self.branch(dest, "!=", 0, present)
        self.assign(dest, self.collection(OBJECT))
        self.mark(present)
        self.branch(self.read(dest), "!=", OBJECT, "conflict")

        if path:
            key = self.term(path[0])
            pos, cmp = self.position(dest, key, True)
            child, build = self.let("0"), self.fresh("child")
            self.branch(cmp, "!=", 0, build)
            self.assign(child, self.after(pos))
            self.mark(build)
            value = self.overlay(child, path[1:], names)
            self.insert(dest, key, value, replace=True)
        else:
            for name in names:
                skip = self.fresh("missing")
                value = self.invoke(name, [], local=True, optional=True)
                self.branch(value, "==", 0, skip)
                self.insert(dest, self.literal(STR, json.dumps(name)), value)
                self.mark(skip)
        return dest

    def match(self, pattern, value):
        scalar = _scalar(pattern)
        if scalar is not None:
            self.test_scalar(value, "==", scalar)
            return

        if isinstance(pattern, ast.Var):
            if pattern.name == "_":
                return
            if getattr(getattr(pattern, "entry", None), "category", None) == "local":
                if pattern.name not in self.env:
                    self.env[pattern.name] = self.let(value, "v_" + pattern.name)
                    return

        if isinstance(pattern, ast.Array):
            self.branch(self.read(value), "!=", ARRAY, self.fail)
            p = self.addr(value, 3)
            parts = []
            for item in pattern.items:
                self.branch(self.read(p), "==", END, self.fail)
                parts.append((item, p))
                p = self.after(p)
            self.branch(self.read(p), "!=", END, self.fail)
            self.schedule(parts, lambda pair: self.match(*pair))
        else:
            self.branch(self.compare(self.term(pattern), value), "!=", 0, self.fail)

    def attempt(self, action, *args):
        """Roll back code if an input must first be bound by another goal."""
        start, env, fail = len(self.code), self.env.copy(), self.fail
        tables = [(t, len(t)) for t in (self.returns, self.constants)]
        edges, used_compare = self.edges[self.current].copy(), self.uses_compare

        try:
            return action(*args)
        except _Need:
            del self.code[start:]
            for table, size in tables:
                while len(table) > size:
                    table.popitem()
            self.edges[self.current], self.uses_compare = edges, used_compare
            self.env, self.fail = env, fail
            raise

    def schedule(self, tasks, action):
        pending = list(tasks)
        while pending:
            for i, task in enumerate(pending):
                try:
                    self.attempt(action, task)
                except _Need as exc:
                    missing = exc
                else:
                    pending.pop(i)
                    break
            else:
                raise missing

    def equation(self, pair):
        left, right = pair
        if isinstance(left, ast.Array) and isinstance(right, ast.Array):
            if len(left.items) != len(right.items):
                self.jump(self.fail)
            else:
                self.schedule(zip(left.items, right.items), self.equation)
            return

        try:
            value = self.attempt(self.term, right)
        except _Need:
            self.match(right, self.term(left))
        else:
            self.match(left, value)

    def binding(self, n):
        if n.op == ":=":
            self.match(n.left, self.term(n.right))
        else:
            self.equation((n.left, n.right))

    def goal(self, n):
        if isinstance(n, ast.SomeDecl):
            if n.domain is not None:
                if len(n.vars) not in (1, 2):
                    raise GenerationError(n, "some ... in needs one or two variables")
                need_key = len(n.vars) == 2 and n.vars[0].name != "_"
                key, val = self.scan(self.term(n.domain), need_key)
                if len(n.vars) == 2:
                    self.match(n.vars[0], key)
                self.match(n.vars[-1], val)

        elif isinstance(n, ast.BinOp) and n.op in REL:
            left = self.term(n.left)
            scalar = _scalar(n.right)
            if scalar is not None:
                self.test_scalar(left, n.op, scalar)
            else:
                order = self.compare(left, self.term(n.right))
                self.branch(order, REL[n.op], 0, self.fail)

        elif isinstance(n, ast.BinOp) and n.op in ("=", ":="):
            self.binding(n)
        else:
            self.predicate(self.term(n))

    def expr(self, e):
        if not e.negated:
            self.goal(e.value)
            return

        def require_inputs(node):
            if isinstance(node, ast.Var) and node.name != "_":
                if getattr(getattr(node, "entry", None), "category", None) == "local":
                    self.local(node)
            for child in _children(node):
                require_inputs(child)

        require_inputs(e.value)
        env, outer = self.env.copy(), self.fail
        absent = self.fresh("absent")
        self.fail = absent
        self.goal(e.value)
        self.jump(outer)
        self.mark(absent)
        self.env, self.fail = env, outer

    def definition(self, rule, args, dest, found):
        end = self.fresh("definition_done")
        hit = self.let("0", "matched") if rule.elses else None
        clauses = [(rule.body, rule.value)] + [(e.body, e.value) for e in rule.elses]

        for body, value in clauses:
            exhausted = self.fresh("exhausted")
            self.env, self.fail = {}, exhausted
            for pat, arg in zip(rule.args or [], args):
                self.match(pat, arg)

            self.schedule(body or [], self.expr)
            key = self.term(rule.key) if rule.key is not None else None

            if rule.kind == "partial_set":
                self.insert(dest, key)
            else:
                answer = self.term(value) if value is not None else self.literal(BOOL, 1)
                if rule.kind == "partial_object":
                    self.insert(dest, key, answer)
                else:
                    first = self.fresh("accept")
                    self.branch(found, "==", 0, first)
                    self.branch(self.compare(dest, answer), "!=", 0, "conflict")
                    self.mark(first)
                    self.assign(dest, answer)

            self.assign(found, 1)
            if hit:
                self.assign(hit, 1)

            # Search for another solution of this clause.
            self.jump(self.fail)
            self.mark(exhausted)
            if hit:
                self.branch(hit, "!=", 0, end)

        self.mark(end)

    def procedure(self, entry):
        self.current = entry.name
        self.mark("rule_" + entry.name)
        saved = self.let("ra", "return_to")
        args = [self.let(f"arg{i}") for i in range(entry.arity or 0)]
        found = self.let("0", "found")
        tag = {"partial_set": SET, "partial_object": OBJECT}.get(entry.kind)
        dest = self.collection(tag) if tag is not None else self.let("0", "answer")
        done = self.fresh("return")

        for rule in sorted(entry.defs, key=lambda r: r.default):
            if rule.default:
                self.branch(found, "!=", 0, done)
            self.definition(rule, args, dest, found)

        self.mark(done)
        self.assign("result", dest)
        self.resume(saved)

    def check_recursion(self):
        """Depth-first search over the rule dependencies for a cycle. The search
        keeps its own stack, so a long chain of rules does not hit Python's
        recursion limit (#44)."""
        visited = set()
        for root in self.rules:
            if root in visited:
                continue
            path, on_path = [root], {root}
            pending = [iter(sorted(self.edges[root]))]
            while pending:
                dep = next(pending[-1], None)
                if dep is None:             # all dependencies of path[-1] done
                    pending.pop()
                    done = path.pop()
                    on_path.discard(done)
                    visited.add(done)
                elif dep in on_path:
                    cycle = " -> ".join(path[path.index(dep):] + [dep])
                    raise GenerationError(self.rules[dep].defs[0],
                                          f"recursive rules: {cycle}")
                elif dep not in visited:
                    path.append(dep)
                    on_path.add(dep)
                    pending.append(iter(sorted(self.edges[dep])))

    def finish(self):
        for entry in self.rules.values():
            self.procedure(entry)

        self.check_recursion()

        procedures, self.code = self.code, []
        self.mark("start")
        self.assign("error", 0)
        for (tag, raw), name in self.constants.items():
            self.assign(name, self.box(tag, raw))

        self.assign("ra", 0)
        entries = {path: "rule_" + name for path, name in self.paths.items()}
        for path, label in entries.items():
            self.branch("entry", "==", json.dumps(path), label)
        self.jump("bad_target")

        self.code.extend(procedures)
        if self.uses_compare:
            self.code.extend(COMPARE)

        self.mark("dispatch")
        for label, number in self.returns.items():
            self.branch("target", "==", number, label)

        self.mark("bad_target")
        self.assign("error", 2)
        self.assign("result", 0)
        self.jump("done")

        self.mark("conflict")
        self.assign("error", 1)
        self.assign("result", 0)

        self.mark("done")
        return Program(self.code, entries)


def generate_ir(module, symbols=None):
    """Generate TAC after successful name resolution and type checking."""
    return _Generator(module, symbols or build_symtab(module)).finish()