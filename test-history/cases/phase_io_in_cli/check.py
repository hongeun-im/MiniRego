"""Phase chaining lives in cli.py only: each phase module exposes its own
step, and no phase module imports a later phase."""
import ast
import sys
from pathlib import Path

tree = Path(sys.argv[1])
PHASES = ["errors", "lexer", "parser", "ast_builder"]   # in pipeline order


def find(name):
    """`name`.py at the root (older trees) or in a phase directory."""
    hits = [tree / f"{name}.py"] + sorted(tree.glob(f"*/{name}.py"))
    return next((p for p in hits if p.exists()
                 and p.parent.name not in ("tests", "test-history")),
                None)


def imports(name):
    mod = ast.parse(find(name).read_text(encoding="utf-8"))
    found = set()
    for node in ast.walk(mod):
        if isinstance(node, ast.Import):
            found |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
    # `lexical.lexer` and `from .symtab import ...` count as lexer / symtab
    return {m.rsplit(".", 1)[-1] for m in found}


def defs(name):
    mod = ast.parse(find(name).read_text(encoding="utf-8"))
    return {n.name for n in mod.body if isinstance(n, ast.FunctionDef)}


ok = True
for i, name in enumerate(PHASES):
    later = sorted(imports(name) & set(PHASES[i + 1:]))
    print(f"{name}.py imports later phases: {later or 'none'}")
    ok &= not later
print("parser.py functions:", sorted(defs("parser")))
ok &= defs("parser") == {"parse_tree"}
print("ast_builder.build_ast:", "build_ast" in defs("ast_builder"))
ok &= "build_ast" in defs("ast_builder")
cli_imports = imports("cli")
print("cli.py imports:", sorted(cli_imports & set(PHASES)))
ok &= {"lexer", "parser", "ast_builder"} <= cli_imports
sys.exit(0 if ok else 1)
