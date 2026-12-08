"""Type checking phase (S7): resolved rego_ast.Module -> types.

Bottom-up inference: every expression node gets `.type`, a synthesized
attribute computed from its children (types as in rego_builtins).
    literals          their own type; arrays are `array`, objects `object`
                      (no element types)
    input / data      any (no schema)
    local var         the type of what it was bound to (`x := 1` -> number),
                      taken in body order; `some x` and implicit vars are any
    rule              complete: the type of its values (`allow if ...` is
                      boolean), partial set: set, partial object: object,
                      function call: the type of its values; several types
                      join to any
    call / operator   the result in rego_builtins after checking each
                      argument against its parameter; any fits every
                      parameter
Needs resolver.resolve to have run (it reads `.entry`). Errors:
    f: invalid argument(s)   with the argument types it got and wanted
    match error              `a = b` or `a == b` whose sides have different
                             types (only the top-level type: no element
                             types); `!=` and `<` etc. accept any types
"""

import rego_ast as ast
from errors import RegoError
from .rego_builtins import OPERATORS, accepts, show
from .resolver import walk_names
from .symtab import SymbolTable


def _join(types):
    types = set(types)
    return types.pop() if len(types) == 1 else "any"


class _Checker:
    def __init__(self, st: SymbolTable):
        self.st = st
        self.errors = []
        self.done = {}              # id(Rule) -> value type
        self.active = set()

    # ---- rules
    def rule_type(self, entry):
        if entry.kind == "partial_set":
            for d in entry.defs:
                self.definition(d)
            return "set"
        if entry.kind == "partial_object":
            for d in entry.defs:
                self.definition(d)
            return "object"
        return _join(self.definition(d) for d in entry.defs)

    def definition(self, rule):
        """Check one definition; returns the type of its value(s)."""
        key = id(rule)
        if key in self.done:
            return self.done[key]
        if key in self.active:      # recursion: handled in a later phase
            return "any"
        self.active.add(key)
        for pattern in rule.args or []:     # #61: calls inside arg patterns
            self.infer(pattern)
        self.body(rule.body or [])
        types = []
        if rule.key is not None:
            self.infer(rule.key)
        types.append(self.infer(rule.value) if rule.value is not None
                     else "boolean")
        for el in rule.elses:
            self.body(el.body)
            types.append(self.infer(el.value) if el.value is not None
                         else "boolean")
        self.active.discard(key)
        self.done[key] = _join(types)
        rule.type = {"partial_set": "set", "partial_object": "object"}.get(
            rule.kind, self.done[key])
        return self.done[key]

    def body(self, body):
        for e in body:
            v = e.value
            if isinstance(v, ast.SomeDecl):
                if v.domain is not None:
                    self.infer(v.domain)
            elif isinstance(v, ast.BinOp) and v.op in (":=", "="):
                self.binding(v)
            else:
                self.infer(v)
            e.type = getattr(v, "type", "any")

    def binding(self, b):
        right = self.infer(b.right)
        left = self.infer(b.left)
        if b.op == ":=" or left == "any":
            self.bind(b.left, right)
        if b.op == "=" and right == "any":
            self.bind(b.right, left)
        if b.op == "=":
            self.mismatch(b, left, right)
        b.type = "boolean"

    def mismatch(self, node, left, right):
        """SEM020 when `left = right` / `left == right` can never hold."""
        if "any" not in (left, right) and left != right:
            self.errors.append(RegoError("SEM020", node.loc, left=left,
                                         right=right))

    def bind(self, target, t):
        entry = getattr(target, "entry", None)
        if isinstance(target, ast.Var) and getattr(entry, "category",
                                                   None) == "local":
            entry.type = target.type = t

    # ---- expressions
    def infer(self, n):
        n.type = self._infer(n)
        return n.type

    def _infer(self, n):
        if isinstance(n, ast.Number):
            return "number"
        if isinstance(n, ast.String):
            return "string"
        if isinstance(n, ast.Boolean):
            return "boolean"
        if isinstance(n, ast.Null):
            return "null"
        if isinstance(n, ast.Array):
            for item in n.items:
                self.infer(item)
            return "array"
        if isinstance(n, ast.Object):
            for key, value in n.items:
                self.infer(key)
                self.infer(value)
            return "object"
        if isinstance(n, ast.Var):
            e = getattr(n, "entry", None)
            if e is None:
                return "any"
            if e.category == "local":
                return e.type
            if e.category == "rule" and e.kind != "function":
                return self.rule_type(e)
            return "any"
        if isinstance(n, ast.Ref):
            for t in n.terms:
                self.infer(t)
            return "any"
        if isinstance(n, ast.Call):
            have = [self.infer(a) for a in n.args]
            e = getattr(n, "entry", None)
            if e is None or e.category == "external":
                return "any"
            if e.category == "rule":
                return self.rule_type(e)
            if len(have) == e.arity:    # arity errors come from resolver
                self.check_args(n, e.name, [(e.params, e.result)], have)
            return e.result
        if isinstance(n, ast.BinOp):
            have = [self.infer(n.left), self.infer(n.right)]
            if n.op in ("=", "=="):         # never true (#51); `=` nested
                self.mismatch(n, *have)     # in an expression too (#66)
            if n.op in (":=", "="):
                return "boolean"
            name, sigs = OPERATORS[n.op]
            return self.check_args(n, name, sigs, have)
        if isinstance(n, ast.UnaryMinus):
            have = [self.infer(n.operand)]
            return self.check_args(n, "minus", [([("number",)], "number")],
                                   have)
        return "any"

    def check_args(self, node, name, sigs, have):
        """Result type of the first signature that fits `have`."""
        for params, result in sigs:
            if all(accepts(p, t) for p, t in zip(params, have)):
                return result
        want = " or ".join("(" + ", ".join(map(show, p)) + ")"
                           for p, _ in sigs)
        self.errors.append(RegoError("SEM013", node.loc, name=name,
                                     have=", ".join(have), want=want))
        return sigs[0][1]


def check_types(m: ast.Module, st: SymbolTable) -> list:
    """Sets `.type` on rules and expressions; returns the errors found."""
    c = _Checker(st)
    for rule in _dependencies_first(m.rules):
        c.definition(rule)
    return c.errors


def _dependencies_first(rules):
    """Rule definitions, each after the rules it refers to (iterative DFS).

    `definition` infers a referenced rule on demand, recursively; checking
    the rules in this order keeps that one rule deep, so a long chain
    `p1 := p2`, `p2 := p3`, ... does not end in a RecursionError."""
    deps = {}
    for rule in rules:
        deps[id(rule)] = [d for n in walk_names(rule)
                          for d in getattr(getattr(n, "entry", None), "defs", [])]
    order, seen = [], set()
    for root in rules:
        if id(root) in seen:
            continue
        seen.add(id(root))
        stack = [(root, iter(deps[id(root)]))]
        while stack:
            rule, rest = stack[-1]
            nxt = next((d for d in rest if id(d) not in seen), None)
            if nxt is None:
                stack.pop()
                order.append(rule)
            else:
                seen.add(id(nxt))
                stack.append((nxt, iter(deps[id(nxt)])))
    return order


def dump_types(m: ast.Module) -> str:
    """Each rule definition with its type, its locals, and each body line."""
    out = []
    for rule in m.rules:
        out.append(f"Rule {rule.name}: {getattr(rule, 'type', '?')}")
        bodies = [rule.body or []] + [el.body for el in rule.elses]
        for body in bodies:
            for e in body:
                out.append(f"  Expr {e} : {getattr(e, 'type', '?')}")
        local = {}
        for v in _locals(rule):
            local.setdefault(v.entry.name, v.entry.type)
        for name, t in local.items():
            out.append(f"  local {name} : {t}")
    return "\n".join(out)


def _locals(rule):
    for n in walk_names(rule):
        e = getattr(n, "entry", None)
        if isinstance(n, ast.Var) and getattr(e, "category", None) == "local" \
                and e.name != "_":
            yield n
