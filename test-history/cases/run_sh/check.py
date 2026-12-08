"""run.sh (demo checklist, #55): it starts with a shebang and is executable,
runs the four phases with exit codes 0 and 2, and when .venv is missing it
creates it and installs requirements.txt by itself (messages on stderr only,
stdout the same as cli.py's). It exits 1 with one line, never a traceback,
when python3 is missing or the install fails.

Machine independent: the tree is copied without its .venv, and python3 on PATH
is a stub. `python3 -m venv DIR` makes DIR/bin/python, a stub that runs this
interpreter (with or without its site-packages, so lark can be missing) and
answers `-m pip install` with success or failure without the network."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
here = Path(__file__).resolve().parent
first = (tree / "run.sh").read_text(encoding="utf-8").splitlines()[0]
print("shebang:", first if first.startswith("#!") else "missing")
print("executable:", os.access(tree / "run.sh", os.X_OK))

VENV_PYTHON = """#!/bin/sh
if [ "$1" = "-m" ] && [ "$2" = "pip" ]; then
    echo "pip stub" >&2
    exit {pip_rc}
fi
exec "{exe}"{flag} "$@"
"""
PYTHON3 = """#!/bin/sh
if [ "$1" = "-m" ] && [ "$2" = "venv" ]; then
    mkdir -p "$3/bin"
    cat > "$3/bin/python" <<'STUB'
{venv_python}STUB
    chmod +x "$3/bin/python"
    exit 0
fi
exec "{exe}"{flag} "$@"
"""


def setup(d, python3=True, lark=True, pip_ok=True):
    """A copy of the tree without .venv and a PATH for it."""
    copy = Path(d) / "tree"
    copy.mkdir()
    for entry in tree.iterdir():
        if entry.name != ".venv":
            (copy / entry.name).symlink_to(entry)
    bin_dir = Path(d) / "bin"
    bin_dir.mkdir()
    for tool in ("sh", "dirname", "mkdir", "cat", "chmod"):
        found = subprocess.run(["sh", "-c", f"command -v {tool}"],
                               capture_output=True, text=True).stdout.strip()
        (bin_dir / tool).symlink_to(found)
    flag = "" if lark else " -S"
    if python3:
        venv_python = VENV_PYTHON.format(pip_rc=0 if pip_ok else 1,
                                         exe=sys.executable, flag=flag)
        stub = bin_dir / "python3"
        stub.write_text(PYTHON3.format(venv_python=venv_python,
                                       exe=sys.executable, flag=flag))
        stub.chmod(0o755)
    return copy, dict(os.environ, PATH=str(bin_dir))


def run(copy, env, args):
    p = subprocess.run(["sh", str(copy / "run.sh")] + args, cwd=copy,
                       env=env, capture_output=True, text=True)
    err = [line.replace(str(copy), "<tree>") for line in p.stderr.splitlines()]
    return p, err


with tempfile.TemporaryDirectory() as d:
    copy, env = setup(d)
    p, err = run(copy, env, ["--phase", "lex", "policy.rego"])
    direct = subprocess.run([sys.executable, str(tree / "cli.py"), "--emit",
                             "tokens", "policy.rego"], cwd=tree,
                            capture_output=True, text=True).stdout
    print(f"no .venv, --phase lex: rc={p.returncode} "
          f"stdout same as cli.py: {p.stdout == direct}")
    print("  stderr:", err)
    print("  .venv created:", (copy / ".venv" / "bin" / "python").exists())
    for phase in ("lex", "parse", "sema", "ir"):
        p, err = run(copy, env, ["--phase", phase, "policy.rego"])
        print(f"again --phase {phase}: rc={p.returncode} "
              f"output={'yes' if p.stdout else 'no'} stderr={err}")
    p, err = run(copy, env, ["--phase", "ir", str(here / "empty.rego")])
    print(f"--phase ir empty.rego: rc={p.returncode} "
          f"{err[-1].split(': ', 1)[-1] if err else ''}")
    p, _ = run(copy, env, ["--phase", "lex"])
    print(f"missing SOURCE: rc={p.returncode}")

for label, kw in (("no python3", {"python3": False}),
                  ("install fails", {"lark": False, "pip_ok": False})):
    with tempfile.TemporaryDirectory() as d:
        copy, env = setup(d, **kw)
        p, err = run(copy, env, ["--phase", "lex", "policy.rego"])
        tb = any("Traceback" in line or "Error:" in line for line in err)
        print(f"{label}: rc={p.returncode} traceback={tb} "
              f"last={err[-1] if err else ''}")
