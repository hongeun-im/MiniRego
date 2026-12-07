"""A chain of 1000 rules (p1 := p2, p2 := p3, ...) and of 1000 functions
must type-check without a Python RecursionError traceback."""
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1])
cli = tree / "cli.py"
n = 1000
rules = [f"p{i} := p{i + 1}" for i in range(1, n)] + [f"p{n} := 1"]
funcs = [f"f{i}(x) := f{i + 1}(x)" for i in range(1, n)] + [f"f{n}(x) := 1"]
ok = True
with tempfile.TemporaryDirectory() as d:
    for name, lines in (("rules", rules), ("functions", funcs)):
        f = Path(d) / f"{name}.rego"
        f.write_text("package a\n" + "\n".join(lines) + "\n", encoding="utf-8")
        p = subprocess.run([sys.executable, str(cli), str(f), "--emit", "types"],
                           cwd=tree, capture_output=True, text=True)
        out = p.stdout.splitlines()
        last = (p.stderr.strip().splitlines() or [""])[-1]
        print(f"{name}: rc={p.returncode}, {len(out)} lines, first: "
              f"{out[0] if out else ''} {last}")
        ok &= "Traceback" not in p.stderr
sys.exit(0 if ok else 1)
