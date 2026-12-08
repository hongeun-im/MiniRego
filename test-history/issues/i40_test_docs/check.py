"""#40: tests/README.md is about test cases and past issues, docs/errors.md
about error codes (test-history/ from the rename on). Every case in
tests/cases.py is listed in tests/README.md,
issue cases (i<number>_..., and cases that combine several issues) under
"과거 issue" and the others under "test case"; docs/errors.md lists codes and does not describe test history
(fixed_in, before.txt)."""
import re
import sys
from pathlib import Path

tree = Path(sys.argv[1])
tdir = tree / "test-history" if (tree / "test-history").is_dir() else tree / "tests"
sys.path.insert(0, str(tdir))
from cases import CASES  # noqa: E402  (the case list of the tree checked)

readme = (tdir / "README.md").read_text(encoding="utf-8")
issues_part = re.search(r"^## 과거 issue.*?(?=^## )", readme, re.S | re.M)
cases_part = re.search(r"^## test case.*?(?=^## )", readme, re.S | re.M)
print("tests/README.md sections:", bool(issues_part), bool(cases_part))
wrong = []
for c in CASES:
    name = c["name"]
    is_issue = re.match(r"i\d", name) or len(c["issues"]) > 1
    part = issues_part if is_issue else cases_part
    if not part or f"| `{name}` |" not in part.group(0):
        wrong.append(name)
print("cases missing from their section:", len(wrong))
errors = (tree / "docs" / "errors.md").read_text(encoding="utf-8")
print("docs/errors.md mentions fixed_in/before.txt:",
      bool(re.search(r"fixed_in|before\.txt", errors)))
print("docs/errors.md points to tests/README.md:", "tests/README.md" in errors
      or "test-history/README.md" in errors)
