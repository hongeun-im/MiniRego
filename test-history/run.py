"""Run the test cases in test-history/cases.py.

    python test-history/run.py                 resolve cases on the working tree
                                        (fail case only for unresolved ones)
    python test-history/run.py --history       every case at fixed_in (must pass) and
                                        at fixed_in^ (must fail as recorded)
    python test-history/run.py --at SHA        every case on commit SHA, reports
                                        which ones pass
    python test-history/run.py --record ...    rewrite expected.txt / before.txt
                                        from the trees used (review the diff!)
    -k NAME                             only cases whose name contains NAME

A case whose output was changed on purpose after fixed_in (e.g. a new error
format) lists those commits in "changes"; expected.<sha>.txt is its output
from <sha> on (list them oldest first). --history then also checks each
change: the new output at <sha>, and at each parent of <sha> (both parents of
a merge) the newest expected output that is already in that parent.

Exit code 0 when every checked case is as expected. Needs git for --history
and --at (old trees are taken with `git archive`, the working tree is not
touched).
"""

import argparse
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from cases import CASES  # noqa: E402


def case_dir(case):
    """test-history/issues/<name> for a case named after an issue (i<number>_...),
    test-history/cases/<name> for the others."""
    sub = "issues" if re.match(r"i\d", case["name"]) else "cases"
    return HERE / sub / case["name"]


def export_tree(sha, dest):
    """Commit `sha` as plain files in `dest` (no .git)."""
    arch = subprocess.run(["git", "-C", str(ROOT), "archive", "--format=tar", sha],
                          check=True, capture_output=True).stdout
    tar = Path(dest) / "tree.tar"
    tar.write_bytes(arch)
    with tarfile.open(tar) as t:
        t.extractall(dest, filter="data")
    tar.unlink()
    return Path(dest)


def _normalize(text, case_dir, repo, cwd):
    text = (text.replace(str(case_dir), "{case}").replace(str(repo), "<repo>")
            .replace(str(cwd), "<cwd>"))
    # argparse quotes the choices from Python 3.13 down, not in 3.14 (#25)
    text = re.sub(r"\(choose from ([^)]*)\)",
                  lambda m: "(choose from " + m.group(1).replace("'", "") + ")",
                  text)
    if "Traceback (most recent call last)" in text:
        # line numbers inside tracebacks depend on the Python/lark version
        text = text.rstrip("\n").splitlines()[-1] + "\n"
    return text


def run_case(case, tree):
    """Output of all runs of `case` against source tree `tree`."""
    cli = tree / "cli.py" if (tree / "cli.py").exists() else tree / "parser.py"
    cdir = case_dir(case)
    out = []
    for kind, arg in case["runs"]:
        with tempfile.TemporaryDirectory() as outside:
            if kind == "check":
                cmd, cwd = [sys.executable, str(cdir / arg), str(tree)], tree
            else:
                args = [a.replace("{case}", str(cdir)).replace("{repo}", str(tree))
                        for a in arg]
                cmd = [sys.executable, str(cli)] + args
                cwd = Path(outside) if kind == "cli_outside" else tree
            p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
            shown = " ".join(["$", kind] + ([arg] if kind == "check" else arg))
            norm = lambda t: _normalize(t, cdir, tree, cwd)  # noqa: E731
            out.append(f"{norm(shown)}\nrc={p.returncode}\n"
                       f"--- stdout\n{norm(p.stdout)}--- stderr\n{norm(p.stderr)}")
    return "\n".join(out)


def expected_files(case):
    """[(sha, file)]: the expected output from each commit on, oldest first."""
    return [(case["fixed_in"], "expected.txt")] + [
        (sha, f"expected.{sha}.txt") for sha in case.get("changes", [])]


def is_ancestor(a, b):
    return subprocess.run(["git", "-C", str(ROOT), "merge-base",
                           "--is-ancestor", a, b]).returncode == 0


def parents(sha):
    out = subprocess.run(["git", "-C", str(ROOT), "rev-list", "--parents",
                          "-n", "1", sha], check=True, capture_output=True,
                         text=True).stdout.split()
    return out[1:]


def check(case, tree, which, record):
    """Compare with expected.txt / before.txt. Returns True when equal."""
    path = case_dir(case) / which
    got = run_case(case, tree)
    if record:
        path.write_text(got, encoding="utf-8")
        return True
    want = path.read_text(encoding="utf-8") if path.exists() else None
    if got == want:
        return True
    print(f"    --- {which} (expected)\n{want}    --- got\n{got}", end="")
    return False


def main(argv=None):
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--history", action="store_true")
    mode.add_argument("--at", metavar="SHA")
    ap.add_argument("--record", action="store_true")
    ap.add_argument("-k", default="")
    a = ap.parse_args(argv)
    cases = [c for c in CASES if a.k in c["name"]]
    bad = 0

    if a.at:
        with tempfile.TemporaryDirectory() as d:
            tree = export_tree(a.at, d)
            for c in cases:
                files = [f for sha, f in expected_files(c)
                         if is_ancestor(sha, a.at)] if c["fixed_in"] else []
                ok = bool(files) and run_case(c, tree) == (
                    case_dir(c) / files[-1]).read_text(
                        encoding="utf-8")
                print(f"{'pass' if ok else 'FAIL'}  {c['name']}")
        return 0

    for c in cases:
        issues = ", ".join(f"#{n}" for n in c["issues"])
        if c["fixed_in"] is None:
            ok = check(c, ROOT, "before.txt", a.record)
            print(f"{'ok  ' if ok else 'BAD '} {c['name']} ({issues}): "
                  f"unresolved, fails as recorded on the working tree")
            bad += not ok
            continue
        if not a.history:
            ok = check(c, ROOT, expected_files(c)[-1][1], a.record)
            print(f"{'ok  ' if ok else 'BAD '} {c['name']} ({issues}): "
                  f"resolve case on the working tree")
            bad += not ok
            continue
        steps = [(c["fixed_in"], "expected.txt", "passes"),
                 (c["fixed_in"] + "^", "before.txt", "fails")]
        files = expected_files(c)
        for sha, new in files[1:]:
            steps.append((sha, new, "new output"))
            for parent in parents(sha):
                old = [f for s, f in files if s != sha and is_ancestor(s, parent)]
                if old:
                    steps.append((parent[:7], old[-1], "old output"))
        for sha, which, label in steps:
            with tempfile.TemporaryDirectory() as d:
                ok = check(c, export_tree(sha, d), which, a.record)
            print(f"{'ok  ' if ok else 'BAD '} {c['name']} ({issues}): "
                  f"{label} at {sha}")
            bad += not ok
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
