"""Command line: print the token stream or the AST of a policy file.

This is the only place that chains the phases and handles their input and
output; each phase module exposes just its own step:
    lexer.tokens(source)        source -> tokens
    parser.parse_tree(source)   source -> parse tree
    ast_builder.build_ast(tree) parse tree -> rego_ast.Module
"""

import argparse
import sys

from ast_builder import build_ast, dump_ast
from errors import RegoParseError
from lexer import dump_tokens
from parser import parse_tree


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="MiniRego front-end: print the AST (default) or tokens.")
    ap.add_argument("policy", help="path to a .rego file")
    ap.add_argument("--tokens", action="store_true",
                    help="print the token stream instead of the AST")
    args = ap.parse_args(argv)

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
        if args.tokens:
            print(dump_tokens(src))
        else:
            print(dump_ast(build_ast(parse_tree(src))))
    except RegoParseError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
