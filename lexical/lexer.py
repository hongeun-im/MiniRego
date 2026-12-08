"""Lexing phase: source text -> token stream.

The grammar file holds both the terminals (tokens) and the productions, so the
Lark object built here is shared with parser.py.
"""

import re
from pathlib import Path

from lark import Lark
from lark.lexer import LexerState
from lark.exceptions import (UnexpectedCharacters, UnexpectedInput,
                             UnexpectedToken)
from lark.utils import TextSlice

from errors import RegoLexError, from_lark

GRAMMAR_PATH = Path(__file__).resolve().parent.parent / "grammar.lark"
GRAMMAR = GRAMMAR_PATH.read_text(encoding="utf-8")

# The escapes a Rego (JSON) string may use; the STRING terminal takes any
# `\x`, so the others are rejected here, as OPA does.
_ESCAPE = re.compile(r'\\(?:["\\/bfnrt]|u[0-9A-Fa-f]{4})')


def _check_escapes(tok):
    """Lexer callback for STRING: LEX004 at the first invalid escape."""
    text, i = str(tok), 1
    while (i := text.find("\\", i)) != -1:
        m = _ESCAPE.match(text, i)
        if m is None:
            raise RegoLexError("LEX004", (tok.line, tok.column + i),
                               seq=text[i:i + 2])
        i = m.end()
    return tok


PARSER = Lark(GRAMMAR, parser="lalr", propagate_positions=True,
              maybe_placeholders=False,
              lexer_callbacks={"STRING": _check_escapes})

# The same terminals without parser states, to look for every lexical error.
_SCANNER = PARSER._build_lexer()


def lex_errors(source: str) -> list:
    """Every lexical error in the source (LEX001, LEX002, LEX004), in order.

    The parser stops at its first error, so the whole text is scanned first
    with the terminals alone: an illegal character is skipped, a
    non-terminated string skips to the end of its line, and a string with an
    illegal escape is reported once and passed over. A character that no
    terminal matches is illegal in every parser state, so these are the same
    errors the parser would report one at a time.
    """
    state = LexerState(TextSlice.cast_from(source))
    found = []
    while True:
        try:
            for _ in _SCANNER.lex(state, None):
                pass
            return found
        except RegoLexError as e:       # LEX004 from _check_escapes
            found.append(e)
        except UnexpectedCharacters as e:
            found.append(from_lark(e))
            pos = state.line_ctr.char_pos
            if e.char == '"':
                end = source.find("\n", pos)
                state.line_ctr.feed(source[pos:len(source) if end < 0 else end])
            else:
                state.line_ctr.feed(source[pos:pos + 1])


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


def dump_tokens(source: str) -> str:
    """One token per line: `line:col  KIND  'text'`, then EOF at the end of
    the input. Newlines are skipped."""
    rows, end = [], (1, 1)
    try:
        for tok in tokens(source):
            end = (tok.end_line, tok.end_column)
            if tok.type != "_NL":   # comments are %ignore-d by the grammar
                rows.append((f"{tok.line}:{tok.column}", tok.type.lstrip("_"),
                             repr(str(tok))))
    except UnexpectedInput as e:
        raise from_lark(e) from None
    rows.append((f"{end[0]}:{end[1]}", "EOF", "''"))
    pos_w = max(len(r[0]) for r in rows)
    kind_w = max(len(r[1]) for r in rows)
    return "\n".join(f"{p:<{pos_w}}  {k:<{kind_w}}  {t}" for p, k, t in rows)
