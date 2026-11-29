"""Command line: print the token stream or the AST of a policy file."""

import sys

from ast_builder import dump_ast
from errors import RegoParseError
from lexer import dump_tokens
from parser import parse


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python minirego_parser.py policy.rego [--tokens]")
    src = open(sys.argv[1], encoding="utf-8").read()
    try:
        if "--tokens" in sys.argv:
            print(dump_tokens(src))
        else:
            print(dump_ast(parse(src)))
    except RegoParseError as e:
        sys.exit(str(e))
