"""Each phase has its own directory; the root keeps only what several phases
share (errors.py, rego_ast.py, grammar2.lark) and cli.py, which chains them."""
import sys
from pathlib import Path

tree = Path(sys.argv[1])
LAYOUT = {
    ".": ["cli.py", "errors.py", "rego_ast.py", "grammar2.lark"],
    "lexical": ["__init__.py", "lexer.py"],
    "syntax": ["__init__.py", "parser.py", "ast_builder.py"],
    "semantic": ["__init__.py", "symtab.py", "resolver.py", "typecheck.py",
                 "rego_builtins.py"],
}
ok = True
for d, names in LAYOUT.items():
    missing = [n for n in names if not (tree / d / n).is_file()]
    print(f"{d}/: {'ok' if not missing else 'missing ' + ', '.join(missing)}")
    ok &= not missing
root_code = sorted(p.name for p in tree.iterdir()
                   if p.suffix in (".py", ".lark"))
print("root .py/.lark:", root_code)
ok &= root_code == sorted(LAYOUT["."])
sys.exit(0 if ok else 1)
