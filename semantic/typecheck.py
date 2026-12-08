"""Type checking phase (S7): resolved rego_ast.Module -> types.

Bottom-up inference: every expression node gets `.type`, a synthesized
attribute computed from its children (types in rego_builtins.TYPES).
    literals          their own type; arrays are `array` (no element types)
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
Needs resolver.resolve to have run (it reads `.entry`). Error:
    f: invalid argument(s)   with the argument types it got and wanted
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
        for pattern in rule.args or []:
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
        b.type = "boolean"