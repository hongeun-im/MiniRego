"""Name resolution phase (S3, S5): rego_ast.Module + SymbolTable -> entries.

Every Var and Call in a rule gets `.entry`, a plain attribute like `loc`:
    Local    a variable of this rule: function argument, `some x`, `x := ...`,
             or bound implicitly (a bare var in `x = ...` or in `xs[x]`)
    RuleEntry / ImportEntry   from the symbol table
    Root     `input` or `data`
    Builtin  from rego_builtins.BUILTINS
    External a call through `data.` or an import (not checked further),
             except `data.<this package>.f(...)`, which is the RuleEntry of f

Each body (and each `else` body) is one scope; function arguments are in all
of them. Declarations are collected before lookups; only `referenced above`
looks at the order of the lines (whether a var is bound *before* it is used
is safety, a later phase). Errors:
    var x assigned above / declared above / arg x redeclared
                                           `:=` or `some` redeclares x (the
                                           wording names the first declaration)
    var x referenced above                 `:=` or `some` of a name that an
                                           earlier line of the body used
    variables must not shadow input|data / args must not shadow input|data
    var x is undeclared                    bare var that nothing declares
    undefined ref: a.b                     ref whose head nothing declares
    undefined function f
    f: arity mismatch
"""

from dataclasses import dataclass

import rego_ast as ast
from errors import RegoError
from .rego_builtins import BUILTINS
from .symtab import SymbolTable


@dataclass(eq=False)
class Local:
    name: str
    decl: str                       # "arg" | "some" | ":=" | "implicit"
    type: str = "any"               # set by typecheck.py

    category = "local"


@dataclass
class Root:
    name: str
    category = "root"


@dataclass
class External:
    name: str
    category = "external"


ROOTS = {"input": Root("input"), "data": Root("data")}
WILDCARD = "_"


def _vars_in(node):
    """Vars of a pattern: `x`, `[x, [y, _]]`, `{"k": x}` (values only;
    object keys are not patterns)."""
    if isinstance(node, ast.Var):
        yield node
    elif isinstance(node, ast.Array):
        for item in node.items:
            yield from _vars_in(item)
    elif isinstance(node, ast.Object):
        for _, value in node.items:
            yield from _vars_in(value)


class _Resolver:
    def __init__(self, st: SymbolTable):
        self.st = st
        self.errors = []

    def error(self, code, loc, **values):
        self.errors.append(RegoError(code, loc, **values))

    # ---- scopes
    def rule(self, rule: ast.Rule):
        args = {}
        for a in rule.args or []:
            for v in _vars_in(a):
                if v.name in ROOTS:
                    self.error("SEM015", v.loc, name=v.name)
                v.entry = Local(v.name, "arg")
                if v.name != WILDCARD:          # `_` binds nothing
                    args[v.name] = v.entry
        for a in rule.args or []:       # #61: after every arg is bound
            self.head_pattern(a, args)
        scope = self.declare(dict(args), rule.body or [])
        for t in (rule.key, rule.value):
            if t is not None:
                self.term(t, scope)
        self.body(rule.body or [], scope)
        for el in rule.elses:
            scope = self.declare(dict(args), el.body)
            if el.value is not None:
                self.term(el.value, scope)
            self.body(el.body, scope)

    def head_pattern(self, node, args):
        """Resolve the expressions inside a function argument pattern (#61):
        object keys, calls and refs (`f(input.x)`, `f(g())`), with every
        argument's variables in scope. The pattern's own vars are already
        bound as args, so they are skipped."""
        if isinstance(node, ast.Array):
            for item in node.items:
                self.head_pattern(item, args)
        elif isinstance(node, ast.Object):
            for key, value in node.items:
                self.term(key, args)
                self.head_pattern(value, args)
        elif not isinstance(node, ast.Var):
            self.term(node, args)

    def declare(self, scope, body):
        """Add the explicit, then the implicit declarations of `body`.

        Explicit ones are taken in source order, so a `:=`/`some` of a name
        that an earlier line already used is caught (`referenced above`)."""
        seen = set()
        for e in body:
            v = e.value
            if isinstance(v, ast.SomeDecl):
                for var in v.vars:
                    self.add_local(scope, var, "some", seen)
            elif isinstance(v, ast.BinOp) and v.op == ":=":
                for var in _vars_in(v.left):
                    self.add_local(scope, var, ":=", seen)
            seen.update(n.name for n in _var_nodes(v))
        for e in body:
            found = list(self.implicit(e.value))
            if isinstance(e.value, ast.Ref) and not e.negated:
                # a whole line `input.xs[i]` binds i too (#47); under `not`
                # nothing can bind it, so `not input.xs[i]` stays SEM007
                found += _ref_keys(e.value)
            for var in found:
                if self.lookup(var.name, scope) is None:
                    scope[var.name] = Local(var.name, "implicit")
        return scope

    def add_local(self, scope, var, decl, seen):
        if var.name == WILDCARD:
            return
        if var.name in ROOTS:
            self.error("SEM006", var.loc, name=var.name)
        elif var.name in scope:         # the code follows the first declaration
            self.error(_REDECLARED[scope[var.name].decl], var.loc,
                       name=var.name)
        elif var.name in seen:
            self.error("SEM018", var.loc, name=var.name)
        scope[var.name] = Local(var.name, decl)

    def implicit(self, node):
        """Bare vars that a body line binds without `some` or `:=`."""
        if isinstance(node, ast.BinOp) and node.op == "=":
            yield from _vars_in(node.left)
            yield from _vars_in(node.right)
        for child in _children(node):
            if isinstance(child, ast.Ref):
                yield from _ref_keys(child)
            yield from self.implicit(child)

    def lookup(self, name, scope):
        if name in scope:
            return scope[name]
        return self.st.lookup(name) or ROOTS.get(name)

    # ---- lookups
    def body(self, body, scope):
        for e in body:
            v = e.value
            if isinstance(v, ast.SomeDecl):
                for var in v.vars:
                    var.entry = scope.get(var.name)
                if v.domain is not None:
                    self.term(v.domain, scope)
            else:
                self.term(v, scope)

    def term(self, node, scope, ref=None):
        if isinstance(node, ast.Var):
            self.var(node, scope, ref)
        elif isinstance(node, ast.Ref):
            self.term(node.terms[0], scope, ref=node)
            for t in node.terms[1:]:
                self.term(t, scope)
        elif isinstance(node, ast.Call):
            self.call(node, scope)
        else:
            for child in _children(node):
                self.term(child, scope)

    def var(self, v, scope, ref):
        if v.name == WILDCARD:
            v.entry = Local(WILDCARD, "implicit")
            return
        v.entry = self.lookup(v.name, scope)
        if v.entry is not None:
            if v.entry.category == "rule" and v.entry.kind == "function":
                self.error("SEM009", v.loc, path=self.st.path(v.name))
            return
        if ref is not None:
            self.error("SEM008", v.loc, ref=ref)
        else:
            self.error("SEM007", v.loc, name=v.name)

    def call(self, c, scope):
        for a in c.args:
            self.term(a, scope)
        head = c.name.split(".")[0]
        e = None
        if "." not in c.name:               # own functions shadow built-ins
            e = self.st.lookup(c.name)
            if e is not None and getattr(e, "kind", None) != "function":
                e = None
        if e is None:
            e = BUILTINS.get(c.name)
        own = f"{self.st.package}."
        if e is None and c.name.startswith(own) and "." not in c.name[len(own):]:
            e = self.st.lookup(c.name[len(own):])   # data.<this package>.f(...)
            if getattr(e, "kind", None) != "function":
                e = None                # another module may define it
        if e is None and "." in c.name and (
                head == "data" or getattr(self.st.lookup(head), "category",
                                          None) == "import"):
            e = External(c.name)
        c.entry = e
        if e is None:
            self.error("SEM010", c.loc, name=c.name)
        elif e.category != "external" and e.arity != len(c.args):
            n = len(c.args)
            have = f"{n} argument{'s' if n != 1 else ''}"
            if e.category == "builtin":
                self.error("SEM011", c.loc, name=c.name, have=have,
                           want=e.arity)
            else:
                self.error("SEM012", c.loc, path=self.st.path(e.name),
                           have=have, want=e.arity)


_REDECLARED = {"arg": "SEM019", "some": "SEM005", ":=": "SEM004"}


def _ref_keys(ref):
    """Vars used as keys of a ref: `i` in `input.xs[i]`."""
    return [t for t in ref.terms[1:] if isinstance(t, ast.Var)]


def _var_nodes(node):
    """Every Var in `node`, ref heads and call arguments included."""
    if isinstance(node, ast.Var):
        yield node
    for child in _children(node):
        yield from _var_nodes(child)


def _children(node):
    if isinstance(node, ast.BinOp):
        return [node.left, node.right]
    if isinstance(node, ast.UnaryMinus):
        return [node.operand]
    if isinstance(node, ast.Array):
        return node.items
    if isinstance(node, ast.Object):
        return [t for item in node.items for t in item]
    if isinstance(node, ast.Ref):
        return node.terms
    if isinstance(node, ast.Call):
        return node.args
    if isinstance(node, ast.SomeDecl):
        return [node.domain] if node.domain is not None else []
    return []


def resolve(m: ast.Module, st: SymbolTable) -> list:
    """Sets `.entry` on every Var and Call; returns the errors found."""
    r = _Resolver(st)
    for rule in m.rules:
        r.rule(rule)
    return r.errors


def describe(entry) -> str:
    if entry is None:
        return "?"
    if entry.category == "local":
        return f"local({entry.decl})"
    if entry.category == "rule":
        return f"rule {entry.kind}"
    if entry.category == "import":
        return f"import {entry.path}"
    if entry.category == "root":
        return "root"
    if entry.category == "external":
        return "external"
    return "builtin"


def dump_names(m: ast.Module) -> str:
    """Every Var and Call of each rule with what it resolved to."""
    out = []
    for rule in m.rules:
        line = rule.loc[0] if rule.loc else "?"
        out.append(f"Rule {rule.name} (line {line})")
        for n in walk_names(rule):
            label = n.name if isinstance(n, ast.Var) else f"{n.name}()"
            loc = f"{n.loc[0]}:{n.loc[1]}" if n.loc else "?"
            out.append(f"  {loc:>6} {label} -> "
                       f"{describe(getattr(n, 'entry', None))}")
    return "\n".join(out)


def walk_names(rule):
    roots = list(rule.args or []) + [rule.key, rule.value]
    for e in rule.body or []:
        roots.append(e.value)
    for el in rule.elses:
        roots += [el.value] + [e.value for e in el.body]
    seen = []

    def walk(n):
        if n is None:
            return
        if isinstance(n, (ast.Var, ast.Call)):
            seen.append(n)
        if isinstance(n, ast.SomeDecl):
            seen.extend(n.vars)
        for c in _children(n):
            walk(c)
    for r in roots:
        walk(r)
    return seen
