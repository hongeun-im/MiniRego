"""Command line: run the phases on a policy file and print one phase's output.

This is the only place that chains the phases and handles their input and
output; each phase module exposes just its own step:
    lexical/lexer.tokens(source)          source -> tokens
    syntax/parser.parse_tree(source)      source -> parse tree
    syntax/ast_builder.build_ast(tree)    parse tree -> rego_ast.Module
    semantic/symtab.build_symtab(module)  module -> SymbolTable (+ .errors)
    semantic/resolver.resolve(module, st) sets .entry on Vars/Calls -> errors
    semantic/typecheck.check_types(module, st)
                                          sets .type on expressions -> errors
ir/generator.generate_ir(module, st)  analyzed module -> three-address code
Shared by several phases, at the root: errors.py, rego_ast.py, grammar.lark.

`--emit X` runs the phases up to X and prints X's output. Errors are printed
one per line, `<file>:<line>:<col>: error[CODE]: message` (codes in
errors.py and docs/errors.md): every lexical error (then nothing is parsed),
else the first syntax error, else the semantic errors of all phases that ran,
by position.

Exit code: 0 the program is good (output printed), 2 the program is bad or
cannot be read (errors printed), 1 the compiler itself failed (a bug).
"""

import argparse
import sys

from errors import RegoError, RegoIOError
from lexical.lexer import dump_tokens, lex_errors
from semantic.resolver import dump_names, resolve
from semantic.symtab import build_symtab, dump_symtab
from semantic.typecheck import check_types, dump_types
from syntax.ast_builder import build_ast, dump_ast
from syntax.parser import parse_tree
from ir import GenerationError, dump_ir, generate_ir

EMITS = ["tokens", "ast", "symbols", "names", "types", "ir"]   # in phase order


def run_semantic(module, emit):
    """Run from symbol collection through the requested phase."""
    st = build_symtab(module)
    errors = list(st.errors)
    if emit == "symbols":
        return dump_symtab(st), errors
    errors += resolve(module, st)
    if emit == "names":
        return dump_names(module), errors
    errors += check_types(module, st)
    if emit == "ir":
        if errors:
            return "", errors
        try:
            return dump_ir(generate_ir(module, st)), []
        except GenerationError as e:
            return "", [RegoError("IR001", e.loc, msg=str(e))]
    return dump_types(module), errors


def main(argv=None) -> int:
    try:
        return run(argv)
    except Exception as e:      # a bug in a phase: no traceback, exit 1
        print(f"internal compiler error: {type(e).__name__}: {e}",
              file=sys.stderr)
        return 1


def read_source(path):
    """The file's text without a leading UTF-8 BOM; a RegoError when it is
    not UTF-8 text."""
    with open(path, "rb") as f:
        data = f.read()
    if data.startswith(b"\xef\xbb\xbf"):    # UTF-8 BOM (some editors add it)
        data = data[3:]
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as e:
        before = data[:e.start]
        line = before.count(b"\n") + 1
        col = len(before) - (before.rfind(b"\n") + 1) + 1
        raise RegoError("LEX003", (line, col)) from None


def run(argv) -> int:
    ap = argparse.ArgumentParser(
        description="Print one MiniRego compiler phase (the AST by default).")
    ap.add_argument("policy", help="path to a .rego file")
    ap.add_argument("--tokens", action="store_true",
                    help="print the token stream (same as --emit tokens)")
    ap.add_argument("--emit", choices=EMITS, default="ast",
                    help="print tokens, ast, symbols (symbol table), names "
                         "(name resolution), types, or ir (three-address code)")
    args = ap.parse_args(argv)
    if args.tokens:
        args.emit = "tokens"

    try:
        src = read_source(args.policy)
        lexical = lex_errors(src)       # every lexical error, then stop
        if lexical:
            for e in lexical:
                print(e.report(args.policy), file=sys.stderr)
            return 2
        if args.emit == "tokens":
            print(dump_tokens(src))
            return 0
        module = build_ast(parse_tree(src))
    except OSError as e:
        err = RegoIOError("IO001", reason=e.strerror)
        print(err.report(args.policy), file=sys.stderr)
        return 2
    except RegoError as e:      # LEX003 or the first syntax error
        print(e.report(args.policy), file=sys.stderr)
        return 2
    if args.emit == "ast":
        print(dump_ast(module))
        return 0
    out, errors = run_semantic(module, args.emit)
    if errors:
        for e in sorted(errors, key=lambda e: (e.line, e.col)):
            print(e.report(args.policy), file=sys.stderr)
        return 2
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
