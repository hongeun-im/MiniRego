"""run.sh (demo checklist): it starts with a shebang and is executable, runs
the four phases with exit codes 0 and 2, and when its Python cannot import
lark it prints one line and exits 1 instead of a traceback. python3 and
python on PATH are replaced by stubs that runs this interpreter (with or without its
site-packages) and a .venv in the tree is hidden, so the result does not
depend on the machine."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1])
here = Path(__file__).resolve().parent
run = tree / "run.sh"
first = run.read_text(encoding="utf-8").splitlines()[0]
print("shebang:", first if first.startswith("#!") else "missing")
print("executable:", os.access(run, os.X_OK))


def call(args, site=True):
    with tempfile.TemporaryDirectory() as d:
        flag = "" if site else " -S"
        for name in ("python3", "python"):
            stub = Path(d) / name
            stub.write_text(f'#!/bin/sh\nexec "{sys.executable}"{flag} "$@"\n')
            stub.chmod(0o755)
        env = dict(os.environ, PATH=f"{d}:{os.environ.get('PATH', '')}")
        # the tree without a .venv of its own, so python3 on PATH is used
        copy = Path(d) / "tree"
        copy.mkdir()
        for entry in tree.iterdir():
            if entry.name != ".venv":
                (copy / entry.name).symlink_to(entry)
        p = subprocess.run(["sh", str(copy / "run.sh")] + args, cwd=copy,
                           env=env, capture_output=True, text=True)
    err = p.stderr.strip().splitlines()
    last = err[-1] if err else ""
    return p.returncode, len(p.stdout.splitlines()), last


for phase in ("lex", "parse", "sema", "ir"):
    rc, n, _ = call(["--phase", phase, "policy.rego"])
    print(f"--phase {phase} policy.rego: rc={rc} output={'yes' if n else 'no'}")
rc, _, last = call(["--phase", "ir", str(here / "empty.rego")])
print(f"--phase ir empty.rego: rc={rc} {last.split(': ', 1)[-1]}")
rc, _, last = call(["--phase", "lex"])
print(f"missing SOURCE: rc={rc}")
rc, _, last = call(["--phase", "lex", "policy.rego"], site=False)
print(f"no lark: rc={rc} traceback={'Traceback' in last or 'Error' in last}")
