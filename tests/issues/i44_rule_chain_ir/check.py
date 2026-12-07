"""#44: a chain of 12000 rules (p0 := p1, p1 := p2, ...) passes type checking
and gives three-address code with --emit ir, with no RecursionError; a cycle
is still reported as IR001. The inputs are generated here so the case folder
stays small."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1])
n = 12000
inputs = {
    "chain": "".join(f"p{i} := p{i + 1}\n" for i in range(n)) + f"p{n} := 1\n",
    "cycle": "p if q\nq if r\nr if p\n",
}
with tempfile.TemporaryDirectory() as d:
    for name, body in inputs.items():
        f = Path(d) / f"{name}.rego"
        f.write_text("package a\n" + body, encoding="utf-8")
        for emit in ("types", "ir"):
            p = subprocess.run([sys.executable, str(tree / "cli.py"), str(f),
                                "--emit", emit], cwd=tree, capture_output=True,
                               text=True)
            last = (p.stderr.strip().splitlines() or [""])[-1]
            last = re.sub(r"^\S+\.rego:", "", last)     # temp file path
            print(f"{name} --emit {emit}: rc={p.returncode} {last}".rstrip())
