"""#3: no module at the repo root imports a name it never uses."""
import ast
import sys
from pathlib import Path

tree = Path(sys.argv[1])
unused = []
for path in sorted(tree.glob("*.py")):
    mod = ast.parse(path.read_text(encoding="utf-8"))
    imported = {}
    for node in mod.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for a in node.names:
                imported[(a.asname or a.name).split(".")[0]] = node.lineno
    used = {n.id for n in ast.walk(mod) if isinstance(n, ast.Name)}
    unused += [f"{path.name}:{line} {name}" for name, line in imported.items()
               if name not in used]
print("\n".join(unused) if unused else "no unused imports")
sys.exit(1 if unused else 0)
