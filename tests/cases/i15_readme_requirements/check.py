"""#15: README, pinned lark version, and working .gitignore entries."""
import sys
from pathlib import Path

tree = Path(sys.argv[1])
ok = True
for name in ("README.md", "requirements.txt", ".gitignore"):
    exists = (tree / name).is_file()
    print(f"{name}: {'present' if exists else 'missing'}")
    ok &= exists
if ok:
    req = (tree / "requirements.txt").read_text().split()
    print("requirements.txt:", req)
    ok &= "lark[interegular]==1.3.1" in req
    lines = (tree / ".gitignore").read_text().split()
    print(".gitignore:", lines)
    ok &= {"__pycache__/", "*.pyc", ".venv/"} <= set(lines)
sys.exit(0 if ok else 1)
