"""#5: each phase is its own module and can be called on its own."""
import sys
from pathlib import Path

tree = Path(sys.argv[1])
sys.path.insert(0, str(tree))
src = (tree / "policy.rego").read_text(encoding="utf-8")

import ast_builder  # noqa: E402
import lexer  # noqa: E402
import parser  # noqa: E402

print("lexer.dump_tokens:", lexer.dump_tokens(src).splitlines()[0])
print("parser.parse_tree:", parser.parse_tree(src).data)
print("ast_builder.ASTBuilder:",
      type(ast_builder.ASTBuilder().transform(parser.parse_tree(src))).__name__)
