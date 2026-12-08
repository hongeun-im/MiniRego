"""#25: the s3/s7 fail cases are argparse errors whose wording differs by
Python version. the run.py of the tree (tests/ or test-history/) must normalize both to the same text.

Python 3.13 quotes the choices, 3.14 does not; both lines are fixed here, so
this case gives the same result on any Python version."""
import importlib.util
import sys
from pathlib import Path

tree = Path(sys.argv[1])
tdir = tree / "test-history" if (tree / "test-history").is_dir() else tree / "tests"
spec = importlib.util.spec_from_file_location("tree_run", tdir / "run.py")
run = importlib.util.module_from_spec(spec)
sys.path.insert(0, str(tdir))
spec.loader.exec_module(run)

msg = "cli.py: error: argument --emit: invalid choice: 'names' (choose from {})\n"
py313 = msg.format("'tokens', 'ast', 'symbols'")
py314 = msg.format("tokens, ast, symbols")
a, b = (run._normalize(t, "/case", "/repo", "/cwd") for t in (py313, py314))
# (the outer run.py normalizes this script's output too, so print facts,
# not the normalized lines themselves)
print("3.13 line keeps quotes after normalizing:", "'tokens'" in a)
print("3.14 line keeps quotes after normalizing:", "'tokens'" in b)
print("same" if a == b else "differ")
sys.exit(0 if a == b else 1)
