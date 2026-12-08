"""Errors reported by the MiniRego front-end.

Every error the compiler can find has a code in MESSAGES (listed with an
example program in docs/errors.md). A phase reports an error by its code and
the values its message needs:
    RegoError("SEM007", var.loc, name="x")
and cli.py prints it as one line, `<file>:<line>:<col>: error[SEM007]: ...`.

The lexical and syntax phases stop at the first error (raise RegoLexError /
RegoParseError); the semantic phases collect every error (RegoError) and
return them.
"""

from lark.exceptions import UnexpectedCharacters, UnexpectedToken

MESSAGES = {
    # reading the input file (no position: there is no text yet)
    "IO001": "cannot read file: {reason}",
    # lexical analysis
    "LEX001": "illegal character {char!r}",
    "LEX002": "non-terminated string",
    "LEX003": "file is not UTF-8 text",
    "LEX004": "illegal escape sequence {seq} in string",
    # syntax analysis
    "SYN001": "unexpected {found}{expected}",
    "SYN002": "nesting too deep (more than {limit} levels)",
    "SYN003": "{name} keyword cannot be used for rule name",
    "SYN004": "integer literal too long ({digits} digits, at most {limit})",
    # symbol table
    "SEM001": "multiple default rules {path} found",
    "SEM002": "conflicting rules {path} found ({kind1} and {kind2})",
    "SEM003": "conflicting rules {path} found (arity {arity1} and {arity2})",
    # name resolution
    "SEM004": "var {name} assigned above",
    "SEM005": "var {name} declared above",
    "SEM006": "variables must not shadow {name} (use a different variable "
              "name)",
    "SEM007": "var {name} is undeclared",
    "SEM008": "undefined ref: {ref}",
    "SEM009": "function {path} used without arguments",
    "SEM010": "undefined function {name}",
    "SEM011": "{name}: arity mismatch (have {have}, want {want})",
    "SEM012": "function {path} has arity {want}, got {have}",
    # type checking
    "SEM013": "{name}: invalid argument(s): have ({have}), want {want}",
    # intermediate representation (three-address code)
    "IR001": "{msg}",
    # added with the bug fixes (#21-#24)
    "SEM014": "rules must not shadow {name} (use a different rule name)",
    "SEM015": "args must not shadow {name} (use a different variable name)",
    "SEM016": "import must not shadow import {path}",
    "SEM017": "rule {name} conflicts with import {path}",
    "SEM018": "var {name} referenced above",
    "SEM019": "arg {name} redeclared",
    "SEM020": "match error: left {left}, right {right}",
}


class RegoError(Exception):
    def __init__(self, code, loc, **values):
        self.code = code
        self.line, self.col = loc or (0, 0)
        self.msg = MESSAGES[code].format(**values)
        super().__init__(f"{self.line}:{self.col}: error[{code}]: {self.msg}")

    def report(self, path):
        """The line cli.py prints: `<path>:<line>:<col>: error[CODE]: msg`."""
        return f"{path}:{self}"


class RegoIOError(RegoError):
    """The input file cannot be read; printed without a position."""

    def __init__(self, code, **values):
        super().__init__(code, None, **values)
        Exception.__init__(self, f"error[{code}]: {self.msg}")

    def report(self, path):
        """`<path>: error[CODE]: msg`."""
        return f"{path}: {self}"


class RegoLexError(RegoError):
    """A lexical error: the source has no token at this position."""


class RegoParseError(RegoError):
    """A syntax error: the token here does not fit the grammar."""


def _tok_name(t):
    return "EOF" if t == "$END" else t.lstrip("_")


def from_lark(e):
    """Lark's lexer/parser exception -> RegoLexError / RegoParseError."""
    if isinstance(e, UnexpectedCharacters):
        if e.char == '"':
            return RegoLexError("LEX002", (e.line, e.column))
        return RegoLexError("LEX001", (e.line, e.column), char=e.char)
    if isinstance(e, UnexpectedToken):
        t = e.token
        found = "EOF" if t.type == "$END" else f"{_tok_name(t.type)} {str(t)!r}"
        # e.accepts also lists keywords the contextual lexer matches via IDENT
        exp = sorted({_tok_name(x) for x in (e.accepts or e.expected)})
        hint = (f" (expected one of: {', '.join(exp[:10])}"
                f"{', ...' if len(exp) > 10 else ''})") if exp else ""
        return RegoParseError("SYN001", (t.line or 0, t.column or 0),
                              found=found, expected=hint)
    raise e     # the LALR parser raises no other kind: a compiler bug
