"""Command line: print the token stream or the AST of a policy file."""

import argparse
import sys

from ast_builder import dump_ast
from errors import RegoParseError
from lexer import dump_tokens
from parser import parse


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
        print(dump_tokens(src) if args.tokens else dump_ast(parse(src)))
    except RegoParseError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
