"""The semantic phases follow the same rule as phase_io_in_cli: each module
exposes its own step, no phase imports a later phase, and only cli.py chains
them (parser.py and ast_builder.py never call a semantic phase)."""
import ast
import sys
from pathlib import Path

tree = Path(sys.argv[1])
PHASES = ["errors", "lexer", "parser", "ast_builder",
          "symtab", "resolver", "typecheck"]            # in pipeline order
STEPS = {"symtab": "build_symtab", "resolver": "resolve",
         "typecheck": "check_types"}


def find(name):
    """`name`.py at the root (older trees) or in a phase directory."""
    hits = [tree / f"{name}.py"] + sorted(tree.glob(f"*/{name}.py"))
    return next((p for p in hits if p.exists()
                 and p.parent.name not in ("tests", "test-history")),
                None)


def parse(name):
    path = find(name)
    return ast.parse(path.read_text(encoding="utf-8")) if path else None


def imports(mod):
    found = set()
    for node in ast.walk(mod):
        if isinstance(node, ast.Import):
            found |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
    # `lexical.lexer` and `from .symtab import ...` count as lexer / symtab
    return {m.rsplit(".", 1)[-1] for m in found}


ok = True
for i, name in enumerate(PHASES):
    mod = parse(name)
    if mod is None:
        print(f"{name}.py: missing")
        ok = False
        continue
    later = sorted(imports(mod) & set(PHASES[i + 1:]))
    print(f"{name}.py imports later phases: {later or 'none'}")
    ok &= not later
    if name in STEPS:
        defs = {n.name for n in mod.body if isinstance(n, ast.FunctionDef)}
        print(f"{name}.{STEPS[name]}:", STEPS[name] in defs)
        ok &= STEPS[name] in defs
cli = parse("cli")
print("cli.py imports:", sorted(imports(cli) & set(PHASES)))
ok &= set(STEPS) <= imports(cli)
sys.exit(0 if ok else 1)
