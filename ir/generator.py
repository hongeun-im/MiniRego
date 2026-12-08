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
    """A lowering error, including unsupported terms in caller-supplied ASTs."""

    def __init__(self, node, message):
        super().__init__(message)
        self.loc = getattr(node, "loc", None)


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

    def scan(self, src, *, need_key):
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