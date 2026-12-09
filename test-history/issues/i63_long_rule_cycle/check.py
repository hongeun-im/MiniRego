"""#63: a cycle of 250 rules passes sema and is IR001 (recursive rules) in
ir, without a RecursionError; so is a two-rule cycle; a 250-rule chain
without a cycle passes both. The inputs are generated here."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1])
n = 250
inputs = {
    "cycle of 250": "".join(f"r{i} := r{(i + 1) % n}\n" for i in range(n)),
    "cycle of 2": "p := q\nq := p\n",
    "chain of 250": "".join(f"r{i} := r{i + 1}\n" for i in range(n))
    + f"r{n} := 1\n",
}
with tempfile.TemporaryDirectory() as d:
    for k, (name, body) in enumerate(inputs.items()):
        f = Path(d) / f"in{k}.rego"
        f.write_text("package demo\n" + body, encoding="utf-8")
        for emit in ("types", "ir"):
            p = subprocess.run([sys.executable, str(tree / "cli.py"), str(f),
                                "--emit", emit], cwd=tree, capture_output=True,
                               text=True)
            last = (p.stderr.strip().splitlines() or [""])[-1]
            last = re.sub(r"^\S+\.rego:", "", last)[:80]
            print(f"{name} --emit {emit}: rc={p.returncode} {last}".rstrip())
