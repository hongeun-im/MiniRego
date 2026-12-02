"""#31: dump_tokens no longer checks for COMMENT tokens (grammar2.lark
%ignore-s comments, so the parser never yields one), and a commented policy
still dumps the same tokens."""
import re
import sys
from pathlib import Path

tree = Path(sys.argv[1])
lexer = next(p for p in (tree / "lexical" / "lexer.py", tree / "lexer.py")
             if p.exists())
src = lexer.read_text(encoding="utf-8")
body = src[src.index("def dump_tokens"):]
mentions = bool(re.search(r'"COMMENT"', body))
print("dump_tokens checks COMMENT:", mentions)

sys.path.insert(0, str(tree))
sys.path.insert(0, str(lexer.parent))
from lexer import dump_tokens  # noqa: E402
out = dump_tokens("package a  # c\n# only a comment\nx := 1 # c\n")
print(out)
sys.exit(1 if mentions or "COMMENT" in out else 0)
