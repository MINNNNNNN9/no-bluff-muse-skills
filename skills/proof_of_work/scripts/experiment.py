"""Run a reproduction on two Git revisions or mutate Python comparisons in copies."""
import argparse
import ast
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def checkout(root, ref):
    sha = subprocess.check_output(["git", "rev-parse", "--verify", "--end-of-options",
                                   ref + "^{commit}"], text=True).strip()
    root.mkdir()
    env = dict(os.environ, GIT_INDEX_FILE=str(root.parent / (root.name + ".index")))
    subprocess.run(["git", "read-tree", sha], env=env, check=True)
    subprocess.run(["git", "checkout-index", "-a", "--prefix=" + str(root) + "/"],
                   env=env, check=True)
    return sha


def execute(root, cmd):
    return subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=600)


def verify(root, command):
    # Use the same suite evidence rules without requiring a Git repository in the copy.
    import verify as verifier
    result = execute(root, command)
    if result.returncode == 0 and (verifier._empty_suite_reason(result.stdout)
                                   or verifier._empty_suite_reason(result.stderr)):
        raise ValueError("empty suite")
    return result


def local(root, name):
    resolved_root = root.resolve()
    path = (resolved_root / name).resolve()
    if not path.is_relative_to(resolved_root):
        raise ValueError("path outside checkout")
    return path


def proof(tmp, args):
    before, after = tmp / "before", tmp / "after"
    base = checkout(before, args.base)
    head = checkout(after, "HEAD")
    review = []
    for name in args.test:
        src, dst = local(after, name), local(before, name)
        if dst.exists():
            result = execute(tmp, [sys.executable, str(args.reviewer), str(dst), str(src)])
            if result.returncode:
                review.append(result.stdout or result.stderr)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    command = shlex.split(args.reproduce)
    old = verify(before, command)
    new = verify(after, command)
    full = verify(after, shlex.split(args.suite))
    reproduced = old.returncode == 1 and args.expect in (old.stdout + old.stderr)
    status = 1 if new.returncode or full.returncode else 2 if review or not reproduced else 0
    return {"base": base, "head": head, "reproduced": reproduced,
            "before": old.returncode, "after": new.returncode, "suite": full.returncode,
            "review": review, "exit_code": status}


def mutations(tmp, args):
    source = tmp / "source"
    head = checkout(source, "HEAD")
    target = local(source, args.file)
    tree = ast.parse(target.read_bytes())
    cmd = shlex.split(args.suite)
    if verify(source, cmd).returncode:
        raise ValueError("baseline suite failed")
    flips = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.GtE, ast.GtE: ast.Lt,
             ast.Gt: ast.LtE, ast.LtE: ast.Gt}
    results = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Compare) or len(node.ops) != 1:
            continue
        original = node.ops[0]
        if type(original) not in flips:
            continue
        with tempfile.TemporaryDirectory(dir=tmp) as folder:
            copy = Path(folder) / "mutant"
            checkout(copy, head)
            node.ops[0] = flips[type(original)]()
            local(copy, args.file).write_text(ast.unparse(tree), encoding="utf-8")
            node.ops[0] = original
            code = verify(copy, cmd).returncode
            if code not in (0, 1):
                raise ValueError(f"runner error {code}")
            results.append({"line": node.lineno, "detected": code == 1})
        if len(results) >= args.limit:
            break
    killed = sum(r["detected"] for r in results)
    return {"head": head, "mutations": results, "detected": killed,
            "score": killed / len(results) if results else None,
            "exit_code": 2 if not results else int(killed < len(results))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", required=True)
    modes = parser.add_subparsers(dest="mode", required=True)
    fix = modes.add_parser("fix")
    fix.add_argument("--base", required=True)
    fix.add_argument("--reproduce", required=True)
    fix.add_argument("--expect", required=True)
    fix.add_argument("--test", action="append", required=True)
    fix.add_argument("--reviewer", type=Path, default=HERE.parents[1] /
                     "evidence_code_review/scripts/review_tests.py")
    mutate = modes.add_parser("mutate")
    mutate.add_argument("file")
    mutate.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()
    try:
        with tempfile.TemporaryDirectory() as folder:
            if args.mode == "fix":
                args.reviewer = args.reviewer.resolve()
                if not args.expect.strip():
                    raise ValueError("expected failure text required")
                report = proof(Path(folder), args)
            else:
                if args.limit < 1:
                    raise ValueError("positive limit required")
                report = mutations(Path(folder), args)
    except (ValueError, subprocess.SubprocessError, OSError, SyntaxError, IndexError) as error:
        report = {"error": str(error), "exit_code": 2}
    sys.stdout.write(json.dumps(report, indent=2) + "\n")
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
