"""#5: each phase is its own module and can be called on its own."""
import importlib
import sys
from pathlib import Path

tree = Path(sys.argv[1])
sys.path.insert(0, str(tree))
src = (tree / "policy.rego").read_text(encoding="utf-8")

def find(name):
    """`name`.py at the root (older trees) or in a phase directory."""
    hits = [tree / f"{name}.py"] + sorted(tree.glob(f"*/{name}.py"))
    return next((p for p in hits if p.exists()
                 and p.parent.name not in ("tests", "test-history")),
                None)


def module_name(name):
    """Dotted import name of `name`.py: `parser` or `syntax.parser`."""
    p = find(name)
    return name if p is None or p.parent == tree else f"{p.parent.name}.{name}"


ast_builder = importlib.import_module(module_name("ast_builder"))
lexer = importlib.import_module(module_name("lexer"))
parser = importlib.import_module(module_name("parser"))

print("lexer.dump_tokens:", lexer.dump_tokens(src).splitlines()[0])
print("parser.parse_tree:", parser.parse_tree(src).data)
print("ast_builder.ASTBuilder:",
      type(ast_builder.ASTBuilder().transform(parser.parse_tree(src))).__name__)
