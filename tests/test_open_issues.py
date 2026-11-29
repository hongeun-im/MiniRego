"""One test case for the issues open on 2026-11-29 (#3-#6, #10-#16).

#9 (object/set literals) is not covered: the team has not decided it yet.

Run from anywhere, with or without pytest:
    python -m pytest tests/test_open_issues.py
    python tests/test_open_issues.py
"""

import ast as pyast
import contextlib
import dataclasses
import io
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def _unused_imports(path):
    """Names imported at the top of `path` that the module never uses."""
    tree = pyast.parse(path.read_text(encoding="utf-8"))
    imported = {}
    for node in tree.body:
        if isinstance(node, (pyast.Import, pyast.ImportFrom)):
            for a in node.names:
                imported[(a.asname or a.name).split(".")[0]] = node.lineno
    used = {n.id for n in pyast.walk(tree) if isinstance(n, pyast.Name)}
    return sorted(f"{path.name}:{line} {name}"
                  for name, line in imported.items() if name not in used)


def _run_cli(cli, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = cli.main(list(args))
    return rc, out.getvalue()


def test_open_issues():
    policy = HERE / "open_issues.rego"
    with tempfile.TemporaryDirectory() as elsewhere:
        old_cwd = os.getcwd()
        os.chdir(elsewhere)          # #12: nothing may depend on the cwd
        try:
            # #5: each phase is its own module and can be used on its own.
            # Imported here, after chdir, because #12 failed at import time.
            import ast_builder
            import cli
            import lexer
            import parser
            src = policy.read_text(encoding="utf-8")
            assert parser.parse_tree(src).data == "start"
            assert type(ast_builder.ASTBuilder().transform(
                parser.parse_tree(src))).__name__ == "Module"

            # #6: the CLI is a callable main(argv) -> int
            # #10, #16, #4: AST output (dotted calls, "else..." lines, head keys)
            rc, out = _run_cli(cli, str(policy))
            assert rc == 0
            assert out == (HERE / "open_issues.ast").read_text(encoding="utf-8")

            # #13: tokens are the ones the parser receives (IDENT(contains))
            rc, out = _run_cli(cli, str(policy), "--tokens")
            assert rc == 0
            assert out == (HERE / "open_issues.tokens").read_text(encoding="utf-8")
            assert "IDENT(contains)(16:12)" in out

            # #11: keywords appear in "expected one of"
            bad = Path(elsewhere) / "bad.rego"
            bad.write_text("package a\nx := }\n", encoding="utf-8")
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rc, _ = _run_cli(cli, str(bad))
            assert rc == 1
            assert "FALSE" in err.getvalue() and "NULL" in err.getvalue() \
                and "TRUE" in err.getvalue()

            # #14: the usage line names the real file
            usage = subprocess.run([sys.executable, str(ROOT / "cli.py")],
                                   capture_output=True, text=True)
            assert usage.returncode == 2
            assert usage.stderr.startswith("usage: cli.py ")
        finally:
            os.chdir(old_cwd)

    # #4: the head-key helper uses the same field names as _Head and Rule
    key_fields = [f.name for f in dataclasses.fields(ast_builder._HeadKey)]
    assert key_fields == ["key_kind", "key"]
    assert {"key_kind", "key"} <= {f.name for f in dataclasses.fields(ast_builder._Head)}

    # #3: no unused imports in the front-end modules
    for name in ("errors", "lexer", "parser", "ast_builder", "cli", "rego_ast"):
        assert _unused_imports(ROOT / f"{name}.py") == []

    # #15: README, pinned dependency, .gitignore entries
    assert (ROOT / "README.md").is_file()
    assert "lark[interegular]==1.3.1" in (ROOT / "requirements.txt").read_text()
    ignored = (ROOT / ".gitignore").read_text().split()
    assert {"__pycache__/", "*.pyc", ".venv/"} <= set(ignored)


if __name__ == "__main__":
    test_open_issues()
    print("ok")
