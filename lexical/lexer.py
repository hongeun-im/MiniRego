"""Lexing phase: source text -> token stream.

The grammar file holds both the terminals (tokens) and the productions, so the
Lark object built here is shared with parser.py.
"""

from pathlib import Path

from lark import Lark
from lark.exceptions import UnexpectedInput, UnexpectedToken

from errors import from_lark

GRAMMAR_PATH = Path(__file__).resolve().parent.parent / "grammar2.lark"
GRAMMAR = GRAMMAR_PATH.read_text(encoding="utf-8")

PARSER = Lark(GRAMMAR, parser="lalr", propagate_positions=True,
              maybe_placeholders=False)


def tokens(source: str):
    """The tokens exactly as the parser receives them.

    The parser uses Lark's contextual lexer, which picks terminals by parser
    state (e.g. `contains` is IDENT where a keyword cannot appear), so the
    stream comes from stepping the parser itself, not from PARSER.lex()
    (that builds a separate basic lexer). A syntax error therefore also
    stops the token dump, and is reported as PARSER.parse() reports it.
    """
    ip = PARSER.parse_interactive(source)
    last = None
    try:
        for last in ip.iter_parse():
            yield last
        ip.feed_eof(last)       # EOF at the last token, as PARSER.parse() does
    except UnexpectedToken as e:
        # PARSER.parse() attaches the parser state to the error, which is how
        # e.accepts also lists keywords the contextual lexer matches via
        # IDENT; the interactive path does not, so attach it here.
        if e.interactive_parser is None:
            e.interactive_parser = ip
        raise


_SHOW_VALUE = {"IDENT", "NUMBER", "STRING", "ASSIGN", "UNIFY", "EQ", "NEQ",
               "LT", "LTE", "GT", "GTE", "PLUS", "MINUS", "STAR", "SLASH",
               "PERCENT", "PIPE", "AMP"}


def dump_tokens(source: str) -> str:
    """Token list, one source line per output line (newlines are skipped)."""
    lines, cur, cur_line = [], [], None
    try:
        for tok in tokens(source):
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
