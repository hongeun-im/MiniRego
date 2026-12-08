"""AST phase: Lark parse tree -> rego_ast.Module (semantic actions).

Each method is named after a grammar rule or an `-> alias` in grammar.lark.
"""

import json
import sys
from dataclasses import dataclass
from typing import Optional

from lark import Transformer, Tree, v_args
from lark.exceptions import VisitError

import rego_ast as ast
from errors import RegoParseError


# Small helper objects used only while building the AST.
class _Default: pass

@dataclass
class _HeadArgs: args: list

@dataclass
class _HeadKey: key_kind: str; key: object

@dataclass
class _HeadValue: term: object

@dataclass
class _SomeIn: domain: object

@dataclass
class _CallArgs: args: list

@dataclass
class _Head:
    name: str
    args: Optional[list] = None
    key_kind: Optional[str] = None
    key: object = None
    value: object = None


def _at(node, meta):
    if not meta.empty:
        node.loc = (meta.line, meta.column)
    return node


def _binop(op):
    def action(self, meta, children):
        return _at(ast.BinOp(op, children[0], children[1]), meta)
    return action


def _package_ref(node):
    """`package a.b` -> data.a.b  (every path element is a String)."""
    terms = node.terms if isinstance(node, ast.Ref) else [node]
    parts = [ast.String(t.name) if isinstance(t, ast.Var) else t for t in terms]
    return ast.Ref([ast.Var("data")] + parts)


@v_args(meta=True)
class ASTBuilder(Transformer):

    def start(self, meta, children):
        return children[0]

    # ---- module / imports
    def module(self, meta, children):
        pkg, *rest = children
        return _at(ast.Module(
            package=_at(_package_ref(pkg), meta),
            imports=[c for c in rest if isinstance(c, ast.Import)],
            rules=[c for c in rest if isinstance(c, ast.Rule)]), meta)

    def import_stmt(self, meta, children):
        path = children[0]
        if not isinstance(path, ast.Ref):
            path = ast.Ref([path])
        alias = children[1].name if len(children) > 1 else None
        return _at(ast.Import(path, alias), meta)

    # ---- rules
    def default_kw(self, meta, children):
        return _Default()

    def rule(self, meta, children):
        default, head, body, elses = False, None, None, []
        for c in children:
            if isinstance(c, _Default):
                default = True
            elif isinstance(c, _Head):
                head = c
            elif isinstance(c, list):
                body = c
            elif isinstance(c, ast.Else):
                elses.append(c)
        return _at(ast.Rule(name=head.name, default=default, args=head.args,
                            key_kind=head.key_kind, key=head.key,
                            value=head.value, body=body, elses=elses), meta)

    def rule_head(self, meta, children):
        var, *rest = children
        head = _Head(var.name)
        for c in rest:
            if isinstance(c, _HeadArgs):
                head.args = c.args
            elif isinstance(c, _HeadKey):
                head.key_kind, head.key = c.key_kind, c.key
            elif isinstance(c, _HeadValue):
                head.value = c.term
        return head

    def head_args(self, meta, children):
        return _HeadArgs(list(children))

    def head_contains(self, meta, children):
        return _HeadKey("contains", children[0])

    def head_index(self, meta, children):
        return _HeadKey("index", children[0])

    def head_value(self, meta, children):
        return _HeadValue(children[0])

    def else_clause(self, meta, children):
        value = children[0].term if isinstance(children[0], _HeadValue) else None
        return _at(ast.Else(value, children[-1]), meta)

    def body_single(self, meta, children):
        return [children[0]]

    def body_block(self, meta, children):
        return children[0]

    def query_block(self, meta, children):
        return children[0]

    def query(self, meta, children):
        return list(children)

    # ---- body lines
    def lit_some(self, meta, children):
        return _at(ast.Expr(False, children[0]), meta)

    def lit_pos(self, meta, children):
        return _at(ast.Expr(False, children[0]), meta)

    def lit_neg(self, meta, children):
        return _at(ast.Expr(True, children[0]), meta)

    def some_decl(self, meta, children):
        vars_ = [c for c in children if isinstance(c, ast.Var)]
        domain = next((c.domain for c in children if isinstance(c, _SomeIn)), None)
        return _at(ast.SomeDecl(vars_, domain), meta)

    def some_in(self, meta, children):
        return _SomeIn(children[0])

    # ---- expressions
    assign = _binop(":=")
    unify = _binop("=")
    bit_or = _binop("|")
    bit_and = _binop("&")
    eq = _binop("==")
    neq = _binop("!=")
    lt = _binop("<")
    lte = _binop("<=")
    gt = _binop(">")
    gte = _binop(">=")
    add = _binop("+")
    sub = _binop("-")
    mul = _binop("*")
    div = _binop("/")
    mod = _binop("%")

    def neg(self, meta, children):
        x = children[0]
        if isinstance(x, ast.Number):          # fold `-1` into Number(-1)
            return _at(ast.Number(-x.value), meta)
        return _at(ast.UnaryMinus(x), meta)

    # ---- terms
    def ref(self, meta, children):
        # `a.b.f(x).c` -> Ref([Call("a.b.f", [x]), String("c")]): the terms
        # before each call suffix become the call's name.
        terms = []
        for c in children:
            if isinstance(c, _CallArgs):
                name = terms[0] if len(terms) == 1 else ast.Ref(terms)
                terms = [_at(ast.Call(str(name), c.args), meta)]
            else:
                terms.append(c)
        if len(terms) == 1:                    # bare variable / call
            return terms[0]
        return _at(ast.Ref(terms), meta)

    def arg_dot(self, meta, children):
        return _at(ast.String(children[0].name), meta)

    def arg_index(self, meta, children):
        return children[0]

    def arg_call(self, meta, children):
        return _CallArgs(list(children))

    def array(self, meta, children):
        return _at(ast.Array(list(children)), meta)

    def object(self, meta, children):
        return _at(ast.Object(list(children)), meta)

    def obj_item(self, meta, children):
        return (children[0], children[1])

    def var(self, meta, children):
        tok = children[0]
        node = ast.Var(str(tok))
        node.loc = (tok.line, tok.column)
        return node

    def number(self, meta, children):
        t = str(children[0])
        if any(c in t for c in ".eE"):
            v = float(t)
        else:
            try:
                v = int(t)
            except ValueError:  # Python's limit on digits in int() (#62)
                raise RegoParseError("SYN004", (meta.line, meta.column),
                                     digits=len(t),
                                     limit=sys.get_int_max_str_digits()
                                     ) from None
        return _at(ast.Number(v), meta)

    def string(self, meta, children):
        # the lexer has checked the escapes (LEX004); strict=False keeps a
        # raw tab inside the string instead of failing
        v = json.loads(str(children[0]), strict=False)
        return _at(ast.String(v), meta)

    def true_(self, meta, children):
        return _at(ast.Boolean(True), meta)

    def false_(self, meta, children):
        return _at(ast.Boolean(False), meta)

    def null(self, meta, children):
        return _at(ast.Null(), meta)


# The builder and the semantic phases walk the tree recursively; deeper input
# (e.g. 1000 nested `[`) would end in a Python RecursionError, so it is
# rejected up front with a parse error at the first node that is too deep.
MAX_DEPTH = 200


def _check_depth(tree: Tree):
    stack = [(tree, 1)]
    while stack:
        node, depth = stack.pop()
        if depth > MAX_DEPTH:
            line, col = (node.meta.line, node.meta.column) \
                if not node.meta.empty else (0, 0)
            raise RegoParseError("SYN002", (line, col), limit=MAX_DEPTH)
        stack.extend((c, depth + 1) for c in node.children
                     if isinstance(c, Tree))


# Rego keywords the contextual lexer reads as IDENT where a rule name goes
# (`else := 2` on its own line became a rule named else, #49). OPA rejects
# them as rule names; package, import and default are already parse errors.
RESERVED_RULE_NAMES = ("as", "contains", "else", "every", "false", "if", "in",
                       "not", "null", "some", "true", "with")


def build_ast(tree: Tree) -> ast.Module:
    """Raises RegoParseError when the tree is nested deeper than MAX_DEPTH or
    a rule is named after a keyword."""
    _check_depth(tree)
    try:
        module = ASTBuilder().transform(tree)
    except VisitError as e:     # Lark wraps what a builder method raises
        if isinstance(e.orig_exc, RegoParseError):
            raise e.orig_exc from None
        raise
    for rule in module.rules:
        if rule.name in RESERVED_RULE_NAMES:
            raise RegoParseError("SYN003", rule.loc, name=rule.name)
    return module


def dump_ast(m: ast.Module) -> str:
    out = [f"Module(package={m.package})"]
    items = [("import", i) for i in m.imports] + [("rule", r) for r in m.rules]
    for idx, (kind, it) in enumerate(items):
        last = idx == len(items) - 1
        out.append(("└─ " if last else "├─ ") + _head_str(kind, it))
        pad = "   " if last else "│  "
        children = []                          # (label, text) per child line
        if kind == "rule":
            if it.body is not None:
                children += [("Expr", str(e)) for e in it.body]
            for el in it.elses:
                value = f" := {el.value}" if el.value is not None else ""
                body = "; ".join(str(e) for e in el.body)
                children.append(("else", f"{value} {{ {body} }}"))
        for j, (label, text) in enumerate(children):
            branch = "└─ " if j == len(children) - 1 else "├─ "
            line = f"Expr {text}" if label == "Expr" else f"else{text}"
            out.append(pad + branch + line)
    return "\n".join(out)


def _head_str(kind, n):
    if kind == "import":
        return f"Import({n.path}" + (f" as {n.alias}" if n.alias else "") + ")"
    parts = ["default"] if n.default else []
    parts.append(f"{n.kind}")
    head = n.name
    if n.args is not None:
        head += "(" + ", ".join(map(str, n.args)) + ")"
    if n.key_kind == "contains":
        head += f" contains {n.key}"
    elif n.key_kind == "index":
        head += f"[{n.key}]"
    if n.value is not None:
        head += f" := {n.value}"
    return f"Rule({', '.join(parts)}: {head})"
