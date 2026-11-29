"""#6: the CLI is a function main(argv) -> int that tests can call."""
import contextlib
import io
import sys
from pathlib import Path

tree = Path(sys.argv[1])
sys.path.insert(0, str(tree))
import cli  # noqa: E402

for argv in (["policy.rego"], ["no_such_file.rego"]):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = cli.main(argv)
    print(f"main({argv}) -> {rc!r}")
