"""#62: an integer literal of 4301 digits (one more than Python's default
int() limit) is SYN004 with exit 2 in parse, sema and ir; 4300 digits pass.
The inputs are generated here so the case folder stays small."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1])
with tempfile.TemporaryDirectory() as d:
    for n in (4301, 4300):
        f = Path(d) / f"integer{n}.rego"
        f.write_text("package demo\np := " + "1" * n + "\n", encoding="utf-8")
        for emit in ("ast", "types", "ir"):
            p = subprocess.run([sys.executable, str(tree / "cli.py"), str(f),
                                "--emit", emit], cwd=tree, capture_output=True,
                               text=True)
            last = (p.stderr.strip().splitlines() or [""])[-1]
            last = re.sub(r"^\S+\.rego:", "", last)
            print(f"{n} digits --emit {emit}: rc={p.returncode} {last}".rstrip())
