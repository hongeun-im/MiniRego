"""#4: _HeadKey uses the same field names as _Head and rego_ast.Rule."""
import dataclasses
import sys
from pathlib import Path

tree = Path(sys.argv[1])
sys.path.insert(0, str(tree))
mod = __import__("ast_builder" if (tree / "ast_builder.py").exists() else "parser")
import rego_ast  # noqa: E402

names = lambda cls: [f.name for f in dataclasses.fields(cls)]  # noqa: E731
key, head, rule = names(mod._HeadKey), names(mod._Head), names(rego_ast.Rule)
print(f"_HeadKey: {key}")
ok = all(n in head and n in rule for n in key)
print("same as _Head and Rule" if ok else "differs from _Head / Rule")
sys.exit(0 if ok else 1)
