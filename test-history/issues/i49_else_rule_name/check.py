"""#49: each Rego keyword that the contextual lexer reads as IDENT in the
rule-name position, used as a rule name `<kw> := 1`, must be rejected
(exit 2), as OPA does."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1])
keywords = ["as", "contains", "else", "every", "false", "if", "in", "not",
            "null", "some", "true", "with"]
ok = True
with tempfile.TemporaryDirectory() as d:
    for kw in keywords:
        f = Path(d) / f"{kw}.rego"
        f.write_text(f"package a\n\n{kw} := 1\n", encoding="utf-8")
        p = subprocess.run([sys.executable, str(tree / "cli.py"), str(f),
                            "--emit", "ast"], capture_output=True, text=True)
        code = re.findall(r"error\[(\w+)\]: (.*)", p.stderr)
        print(f"{kw}: rc={p.returncode} {code[0][0] + ' ' + code[0][1] if code else ''}")
        ok &= p.returncode == 2
sys.exit(0 if ok else 1)
