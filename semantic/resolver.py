"""Name resolution phase (S3, S5): rego_ast.Module + SymbolTable -> entries.

Every Var and Call in a rule gets `.entry`, a plain attribute like `loc`:
    Local    a variable of this rule: function argument, `some x`, `x := ...`,
             or bound implicitly (a bare var in `x = ...` or in `xs[x]`)
    RuleEntry / ImportEntry   from the symbol table
    Root     `input` or `data`
    Builtin  from rego_builtins.BUILTINS
    External a call through `data.` or an import (not checked further)

Each body (and each `else` body) is one scope; function arguments are in all
of them. Declarations are collected before lookups, so order inside a body
does not matter here (whether a var is bound *before* it is used is safety,
a later phase). Errors:
    var x assigned above / declared above   `:=` or `some` redeclares x
    variables must not shadow input|data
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
    """A call target with any import alias expanded to its document path."""

    name: str
    category = "external"


ROOTS = {"input": Root("input"), "data": Root("data")}
WILDCARD = "_"


def _vars_in(node):
    """Vars of a pattern: `x`, `[x, [y, _]]`."""
    if isinstance(node, ast.Var):
        yield node
    elif isinstance(node, ast.Array):
        for item in node.items:
            yield from _vars_in(item)


class _Resolver:
    def __init__(self, st: SymbolTable):
        self.st = st
        self.errors = []

    def error(self, code, loc, **values):
        self.errors.append(RegoError(code, loc, **values))

    # ---- scopes
    def rule(self, rule: ast.Rule):
        patterns = rule.args or []
        args = {v.name: Local(v.name, "arg")
                for pattern in patterns for v in _vars_in(pattern)
                if v.name != WILDCARD}
        # A reference or call in one pattern may use a name bound by another.
        for pattern in patterns:
            self.term(pattern, args)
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

    def declare(self, scope, body):
        """Add the explicit, then the implicit declarations of `body`."""