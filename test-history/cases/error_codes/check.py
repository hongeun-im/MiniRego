"""docs/errors.md, errors.MESSAGES and the programs in this folder list the
same codes, and each program makes the compiler report its own code."""
import re
import subprocess
import sys
from pathlib import Path

tree = Path(sys.argv[1])
here = Path(__file__).resolve().parent
sys.path.insert(0, str(tree))
from errors import MESSAGES  # noqa: E402

doc = tree / "docs" / "errors.md"
in_doc = (re.findall(r"^\| ((?:IO|LEX|SYN|SEM|IR)\d{3}) \|", doc.read_text("utf-8"),
                     re.M) if doc.exists() else [])
programs = sorted(p.stem for p in here.glob("*.rego"))
print("docs/errors.md:", "ok" if sorted(in_doc) == sorted(MESSAGES)
      else f"differs from MESSAGES: {sorted(set(in_doc) ^ set(MESSAGES))}")
# only the codes of this tree: programs for codes added later are skipped, so
# older commits still give their recorded output
missing = sorted(set(MESSAGES) - set(programs))
print("programs:", "ok" if not missing else f"missing for {missing}")
for code in sorted(MESSAGES):
    if code in missing:
        continue
    p = subprocess.run([sys.executable, str(tree / "cli.py"),
                        str(here / f"{code}.rego"), "--emit",
                        "ir" if code.startswith("IR") else "types"],
                       capture_output=True, text=True)
    got = re.findall(r"error\[(\w+)\]", p.stderr)
    print(f"{code}: rc={p.returncode} codes={got}")
