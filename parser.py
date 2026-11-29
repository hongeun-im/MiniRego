"""Parsing phase: source text -> Lark parse tree (grammar2.lark, LALR).

Conventions (same as the S-language skeleton):
* `rule: a b c`  production, `|` separates alternatives.
* `?rule`        inlined when it produces exactly one child (precedence chains).
* `alt -> name`  the ASTBuilder method `name` is called for that alternative.
* `_TERMINAL`    terminals starting with `_` are filtered out of the tree, so
                 the builder only receives the children that matter.
                 IDENT, NUMBER and STRING are the only terminals that are kept.

Pipeline:  source text --lexer/parser--> parse tree --ast_builder--> rego_ast.Module
"""

from lark import Tree
from lark.exceptions import UnexpectedInput

import rego_ast as ast
from ast_builder import ASTBuilder
from errors import from_lark
from lexer import PARSER


def parse_tree(source: str) -> Tree:
    try:
        return PARSER.parse(source)
    except UnexpectedInput as e:
        raise from_lark(e) from None


def parse(source: str) -> ast.Module:
    return ASTBuilder().transform(parse_tree(source))
