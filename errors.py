"""Errors reported by the MiniRego front-end.

Same code/format as OPA: rego_parse_error (line L, col C): msg
"""

from lark.exceptions import (UnexpectedCharacters, UnexpectedInput,
                             UnexpectedToken)


class RegoParseError(Exception):
    code = "rego_parse_error"

    def __init__(self, msg, line, col):
        super().__init__(f"{self.code} (line {line}, col {col}): {msg}")
        self.msg, self.line, self.col = msg, line, col


def _tok_name(t):
    return "EOF" if t == "$END" else t.lstrip("_")


def from_lark(e: UnexpectedInput) -> RegoParseError:
    if isinstance(e, UnexpectedCharacters):
        if e.char == '"':
            return RegoParseError("non-terminated string", e.line, e.column)
        return RegoParseError(f"illegal character {e.char!r}", e.line, e.column)
    if isinstance(e, UnexpectedToken):
        t = e.token
        what = "EOF" if t.type == "$END" else f"{_tok_name(t.type)} {str(t)!r}"
        # e.accepts also lists keywords the contextual lexer matches via IDENT
        exp = sorted({_tok_name(x) for x in (e.accepts or e.expected)})
        hint = f" (expected one of: {', '.join(exp[:10])}{', ...' if len(exp) > 10 else ''})" if exp else ""
        return RegoParseError(f"unexpected {what}{hint}",
                              t.line or 0, t.column or 0)
    return RegoParseError("unexpected end of input", 0, 0)
