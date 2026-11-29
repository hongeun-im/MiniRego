"""Lexing phase: source text -> token stream.

The grammar file holds both the terminals (tokens) and the productions, so the
Lark object built here is shared with parser.py.
"""

from lark import Lark
from lark.exceptions import UnexpectedInput

from errors import from_lark

with open("grammar2.lark") as f:
    GRAMMAR = f.read()

PARSER = Lark(GRAMMAR, parser="lalr", propagate_positions=True,
              maybe_placeholders=False)


_SHOW_VALUE = {"IDENT", "NUMBER", "STRING", "ASSIGN", "UNIFY", "EQ", "NEQ",
               "LT", "LTE", "GT", "GTE", "PLUS", "MINUS", "STAR", "SLASH",
               "PERCENT", "PIPE", "AMP"}


def dump_tokens(source: str) -> str:
    """Token list, one source line per output line (newlines are skipped)."""
    lines, cur, cur_line = [], [], None
    try:
        for tok in PARSER.lex(source):
            if tok.type in ("_NL", "COMMENT"):
                continue
            name = tok.type.lstrip("_")
            text = f"{name}({tok.value})" if name in _SHOW_VALUE else name
            if cur_line is not None and tok.line != cur_line:
                lines.append(" ".join(cur)); cur = []
            cur_line = tok.line
            cur.append(f"{text}({tok.line}:{tok.column})")
    except UnexpectedInput as e:
        raise from_lark(e) from None
    if cur:
        lines.append(" ".join(cur))
    lines.append("EOF")
    return "\n".join(lines)
