"""#14: running the CLI without arguments names the real program in its usage.

Only the program name in the usage line is compared, so adding options later
does not change this case."""
import re
import subprocess
import sys
from pathlib import Path

tree = Path(sys.argv[1])
cli = tree / "cli.py" if (tree / "cli.py").exists() else tree / "parser.py"
p = subprocess.run([sys.executable, str(cli)], cwd=tree, capture_output=True,
                   text=True)
usage = next((l for l in p.stderr.splitlines() if l.startswith("usage:")), "")
m = re.match(r"usage: (.*?) (\[|policy)", usage)
print("rc:", p.returncode)
print("program in usage:", m.group(1) if m else None)
sys.exit(0 if m and m.group(1) == "cli.py" and p.returncode == 2 else 1)
