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
Shared by several phases, at the root: errors.py, rego_ast.py, grammar2.lark.

`--emit X` runs the phases up to X and prints X's output. Semantic errors of
all phases that ran are printed together, by position (exit code 1).
"""

import argparse
import sys

from errors import RegoCompileError, RegoParseError
from lexical.lexer import dump_tokens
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
            return "", [RegoCompileError("rego_compile_error", str(e), e.loc)]
    return dump_types(module), errors


def main(argv=None) -> int:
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
        with open(args.policy, encoding="utf-8") as f:
            src = f.read()
    except OSError as e:
        print(f"{ap.prog}: cannot read {args.policy}: {e.strerror}",
              file=sys.stderr)
        return 1
    except UnicodeDecodeError:
        print(f"{ap.prog}: {args.policy} is not UTF-8 text", file=sys.stderr)
        return 1

    try:
        if args.emit == "tokens":
            print(dump_tokens(src))
            return 0
        module = build_ast(parse_tree(src))
    except RegoParseError as e:
        print(e, file=sys.stderr)
        return 1
    if args.emit == "ast":
        print(dump_ast(module))
        return 0
    out, errors = run_semantic(module, args.emit)
    if errors:
        errors.sort(key=lambda e: (e.line, e.col))
        if len(errors) > 1:
            print(f"{len(errors)} errors occurred:", file=sys.stderr)
        for e in errors:
            print(e, file=sys.stderr)
        return 1
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
