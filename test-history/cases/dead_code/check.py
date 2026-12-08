"""Dead code (demo checklist): every .lark file of the tree is read by the
code, and every module-level constant, function and class of the compiler is
used somewhere (a grammar rule's builder method counts as used)."""
import ast
import re
import sys
from pathlib import Path

tree = Path(sys.argv[1])


def _skipped(p):
    """The test folder and hidden folders such as .venv (lark's own grammars)."""
    parts = p.relative_to(tree).parts
    return bool({"tests", "test-history"} & set(parts)) or any(
        part.startswith(".") for part in parts)
mods = [p for p in sorted(tree.glob("*.py")) + sorted(tree.glob("*/*.py"))
        if p.parent.name not in ("tests", "test-history") and p.name != "__init__.py"]
code = {p: p.read_text(encoding="utf-8") for p in mods}
grammar = "".join(p.read_text(encoding="utf-8") for p in tree.rglob("*.lark")
                  if not _skipped(p))

unread = 0
for lark in sorted(p for p in tree.rglob("*.lark")
                   if not _skipped(p)):
    read = any(lark.name in src for src in code.values())
    unread += not read
    print(f"{lark.relative_to(tree)}: {'read' if read else 'not read by any module'}")


def names_used(src):
    t = ast.parse(src)
    docs = {id(n.body[0].value) for n in ast.walk(t)
            if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef))
            and n.body and isinstance(n.body[0], ast.Expr)
            and isinstance(n.body[0].value, ast.Constant)}
    for n in ast.walk(t):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            yield n.id
        elif isinstance(n, ast.Attribute):
            yield n.attr
        elif isinstance(n, ast.alias):
            yield n.name
        elif (isinstance(n, ast.Constant) and isinstance(n.value, str)
              and id(n) not in docs):
            yield from re.findall(r"\w+", n.value)


used = {}
for p, src in code.items():
    for name in names_used(src):
        used[name] = used.get(name, 0) + 1
unused = []
for p, src in code.items():
    for n in ast.parse(src).body:
        targets = ([t.id for t in n.targets if isinstance(t, ast.Name)]
                   if isinstance(n, ast.Assign) else
                   [n.name] if isinstance(n, (ast.FunctionDef, ast.ClassDef))
                   else [])
        for name in targets:
            # the definition itself is not a use; a grammar rule is
            if used.get(name, 0) == 0 and not re.search(
                    rf"\b{re.escape(name.rstrip('_'))}\b", grammar):
                unused.append(f"{p.relative_to(tree)}:{n.lineno} {name}")
print("\n".join(unused) if unused else "no unused module-level names")
sys.exit(1 if unused or unread else 0)
