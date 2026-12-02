"""Symbol table phase (S1): rego_ast.Module -> module SymbolTable.

One entry per rule name (kind, arity, number of definitions, default) and
one per import. Rules in Rego may have several definitions with the same
name (`allow if {...}` twice), so add_entry merges them and reports the
combinations Rego forbids:
    multiple default rules       two `default` definitions of one rule
    rules must not shadow input  a rule named `input` or `data`
    import must not shadow import   two imports bind the same name
    rule x conflicts with import    a rule has the name an import binds
                                    (#22, team decision B)
    conflicting rules            one name defined with two kinds, or a
                                 function defined with two arities
"""

from dataclasses import dataclass, field
from typing import List, Optional

import rego_ast as ast
from errors import RegoCompileError


@dataclass
class RuleEntry:
    name: str
    kind: str                       # rego_ast.Rule.kind
    arity: Optional[int]            # functions only
    defs: List[ast.Rule] = field(default_factory=list)
    defaults: int = 0

    category = "rule"


@dataclass
class ImportEntry:
    name: str                       # alias, or the last path element
    path: ast.Ref

    category = "import"


# Root documents; a rule, argument or variable of that name would hide them.
ROOT_NAMES = ("input", "data")

# Imports that only switch on language features; they bind no name.
_FEATURE_IMPORTS = ("future", "rego")


class SymbolTable:
    def __init__(self, package: ast.Ref):
        self.package = package
        self.entries = {}           # name -> RuleEntry | ImportEntry
        self.errors = []

    def path(self, name):
        return f"{self.package}.{name}"

    def lookup(self, name):
        return self.entries.get(name)

    def add_entry(self, rule: ast.Rule):
        if rule.name in ROOT_NAMES:
            self._error("rego_compile_error",
                        f"rules must not shadow {rule.name} "
                        f"(use a different rule name)", rule.loc)
        e = self.entries.get(rule.name)
        if e is not None and e.category == "import":
            self._error("rego_compile_error",
                        f"rule {rule.name} conflicts with import {e.path}",
                        rule.loc)
            return                      # the name stays the import
        arity = len(rule.args) if rule.args is not None else None
        if e is None:
            e = RuleEntry(rule.name, rule.kind, arity)
            self.entries[rule.name] = e
        elif e.kind != rule.kind:
            self._error("rego_type_error",
                        f"conflicting rules {self.path(rule.name)} found "
                        f"({e.kind} and {rule.kind})", rule.loc)
        elif e.arity != arity:
            self._error("rego_type_error",
                        f"conflicting rules {self.path(rule.name)} found "
                        f"(arity {e.arity} and {arity})", rule.loc)
        e.defs.append(rule)
        if rule.default:
            e.defaults += 1
            if e.defaults == 2:
                self._error("rego_type_error",
                            f"multiple default rules {self.path(rule.name)} "
                            f"found", rule.loc)

    def add_import(self, imp: ast.Import):
        head = imp.path.terms[0]
        if isinstance(head, ast.Var) and head.name in _FEATURE_IMPORTS:
            return
        last = imp.path.terms[-1]
        name = imp.alias or (last.value if isinstance(last, ast.String)
                             else str(last))
        prev = self.entries.get(name)
        if prev is not None:            # only imports are added so far
            self._error("rego_compile_error",
                        f"import must not shadow import {prev.path}", imp.loc)
            return
        self.entries[name] = ImportEntry(name, imp.path)

    def _error(self, code, msg, loc):
        self.errors.append(RegoCompileError(code, msg, loc))


def build_symtab(m: ast.Module) -> SymbolTable:
    """Errors are in `.errors` (empty when the module is fine)."""
    st = SymbolTable(m.package)
    for imp in m.imports:
        st.add_import(imp)
    for rule in m.rules:
        st.add_entry(rule)
    return st


def dump_symtab(st: SymbolTable) -> str:
    out = [f"SymbolTable({st.package})"]
    for i, e in enumerate(st.entries.values()):
        branch = "└─ " if i == len(st.entries) - 1 else "├─ "
        if e.category == "import":
            out.append(f"{branch}{e.name}: import {e.path}")
            continue
        info = [e.kind]
        if e.arity is not None:
            info.append(f"arity={e.arity}")
        info.append(f"defs={len(e.defs)}")
        if e.defaults:
            info.append(f"default={e.defaults}")
        out.append(f"{branch}{e.name}: rule {', '.join(info)}")
    return "\n".join(out)
