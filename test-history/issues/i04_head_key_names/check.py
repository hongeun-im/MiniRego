"""#4: _HeadKey uses the same field names as _Head and rego_ast.Rule."""
import dataclasses
import importlib
import sys
from pathlib import Path

tree = Path(sys.argv[1])
sys.path.insert(0, str(tree))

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


mod = importlib.import_module(module_name("ast_builder") if find("ast_builder")
                              else "parser")
import rego_ast  # noqa: E402

names = lambda cls: [f.name for f in dataclasses.fields(cls)]  # noqa: E731
key, head, rule = names(mod._HeadKey), names(mod._Head), names(rego_ast.Rule)
print(f"_HeadKey: {key}")
ok = all(n in head and n in rule for n in key)
print("same as _Head and Rule" if ok else "differs from _Head / Rule")
sys.exit(0 if ok else 1)
