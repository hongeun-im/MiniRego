"""#61: expressions inside function argument patterns are checked in sema
(the same diagnostics as in ir), valid argument patterns pass both phases,
`_` in an argument is local(arg), and the IR emits the conflict check only
when a rule has two definitions."""
import re
import subprocess
import sys
from pathlib import Path

tree = Path(sys.argv[1])
here = Path(__file__).resolve().parent


def cli(name, emit):
    p = subprocess.run([sys.executable, str(tree / "cli.py"),
                        str(here / name), "--emit", emit], cwd=tree,
                       capture_output=True, text=True)
    return p.returncode, p.stdout, [re.sub(r"^\S+\.rego:", "", line)
                                    for line in p.stderr.splitlines()]


for name in ("head_errors.rego", "head_ok.rego"):
    for emit in ("types", "ir"):
        rc, _, err = cli(name, emit)
        print(f"{name} --emit {emit}: rc={rc}")
        for line in err:
            print("  " + line)
rc, out, _ = cli("head_ok.rego", "names")
print("head_ok.rego --emit names, `_`:",
      sorted(set(re.findall(r"_ -> (\S+)", out))))
for name in ("single.rego", "conflict.rego"):
    rc, out, _ = cli(name, "ir")
    print(f"{name} --emit ir: rc={rc} conflict check: "
          f"{'goto conflict' in out}")
