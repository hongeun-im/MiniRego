"""#39: the grammar file is grammar.lark (grammar2.lark is gone) and no
module, README.md or docs/ file still names grammar2.lark."""
import sys
from pathlib import Path

tree = Path(sys.argv[1])
print("grammar.lark:", (tree / "grammar.lark").is_file())
print("grammar2.lark:", (tree / "grammar2.lark").exists())
files = [p for p in sorted(tree.glob("*.py")) + sorted(tree.glob("*/*.py"))
         if p.parent.name not in ("tests", "test-history")]
files += [tree / "README.md"] + sorted(tree.glob("docs/*.md"))
named = [str(p.relative_to(tree)) for p in files
         if p.is_file() and "grammar2" in p.read_text(encoding="utf-8")]
print("files naming grammar2:", named)
