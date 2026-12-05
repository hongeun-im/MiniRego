"""Input nested 2000 levels deep (arrays, objects, unary minus, a long `+`
chain) must give a syntax error (rego_parse_error, later SYN002), not a Python RecursionError traceback.
The inputs are generated here so the case folder stays small."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1])
cli = tree / "cli.py"
n = 2000
inputs = {
    "array": "[" * n + "1" + "]" * n,
    "minus": "-" * n + "1",
    "plus": "1" + " + 1" * n,
}
if (tree / "rego_ast.py").read_text(encoding="utf-8").find("class Object") >= 0:
    inputs["object"] = '{"a": ' * n + "1" + "}" * n
ok = True
with tempfile.TemporaryDirectory() as d:
    for name, value in inputs.items():
        f = Path(d) / f"{name}.rego"
        f.write_text(f"package a\nx := {value}\n", encoding="utf-8")
        p = subprocess.run([sys.executable, str(cli), str(f), "--emit", "types"],
                           cwd=tree, capture_output=True, text=True)
        last = (p.stderr.strip().splitlines() or [""])[-1]
        last = re.sub(r"^\S+\.rego:", "", last)     # temp file path
        print(f"{name}: rc={p.returncode} {last}")
        ok &= "Traceback" not in p.stderr
sys.exit(0 if ok else 1)
