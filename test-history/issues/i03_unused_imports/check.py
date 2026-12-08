"""#3: no module of the front-end (root and phase directories, not the test folder)
imports a name it never uses. A package's __init__.py re-exports what it
imports, so it is not checked."""
import ast
import sys
from pathlib import Path

tree = Path(sys.argv[1])
unused = []
paths = sorted(tree.glob("*.py")) + sorted(
    p for p in tree.glob("*/*.py")
    if p.parent.name not in ("tests", "test-history") and p.name != "__init__.py")
for path in paths:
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
