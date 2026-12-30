"""Deterministic verifier challenge. Exit 1 on any unexpected verdict."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

SKILLS = Path(__file__).resolve().parents[1] / "skills"
PROOF = SKILLS / "proof_of_work/scripts"
VERIFY = PROOF / "verify.py"
REVIEW = SKILLS / "evidence_code_review/scripts/review_tests.py"


def challenge(root):
    rows = []

    def run(*cmd):
        return subprocess.run(cmd, cwd=root, capture_output=True, text=True)

    def git(*args):
        result = run("git", *args)
        result.check_returncode()
        return result.stdout.strip()

    def case(name, expected, *args, tool=VERIFY):
        result = run(sys.executable, tool, *args)
        if result.returncode not in (0, 1, 2):
            raise RuntimeError(result.stderr)
        observed = result.returncode
        if tool == VERIFY and result.stdout:
            verdict = result.stdout.splitlines()[0].split(": ")[-1]
        elif tool == REVIEW:
            verdict = "REVIEW" if result.stdout and observed == 2 else "CLEAR" if not observed else "ERROR"
        elif tool != VERIFY:
            verdict = result.stdout.splitlines()[0].split(": ")[-1]
        else:
            verdict = "DIFF ERROR" if "merge base" in result.stderr else "ERROR"
        rows.append({"case": name, "expected": expected, "actual": verdict, "code": observed})
        return result

    git("init", "-q")
    git("config", "user.name", "Challenge")
    git("config", "user.email", "challenge@example.com")
    (root / "tests").mkdir()
    test = root / "tests/test_a.py"
    original = ("import unittest\nclass T(unittest.TestCase):\n"
                "    def test_a(self): self.assertEqual(1, 1)\n")
    test.write_text(original)
    git("add", ".")
    git("commit", "-qm", "baseline")
    start = time.perf_counter()
    run(sys.executable, "-m", "unittest", "discover", "-s", "tests").check_returncode()
    baseline = time.perf_counter() - start
    start = time.perf_counter()
    case("healthy", "VERIFIED")
    elapsed = time.perf_counter() - start
    case("skip command", "PARTIALLY VERIFIED", "--no-run")
    test.write_text(original.replace("self.assertEqual(1, 1)", "self.skipTest('offline')"))
    case("all skipped", "PARTIALLY VERIFIED")
    test.write_text(original)
    case("save proof", "VERIFIED", "--snapshot", "proof.json")
    test.write_text(original + "# edit\n")
    case("edit after test", "STALE", "--check-snapshot", "proof.json")
    other = git("commit-tree", "HEAD^{tree}", "-m", "unrelated")
    case("unrelated history", "DIFF ERROR", "--since", other)
    (root / "empty").touch()
    case("empty output", "FAILED", "--claim-nonempty", "empty")
    (root / "flip.py").write_text("from pathlib import Path\np=Path('flag')\n"
                                  "prior=p.exists()\np.touch()\nraise SystemExit(int(prior))\n")
    case("mixed exits", "UNSTABLE", "--repeat", "2", "--test-command", "python3 flip.py")
    (root / "old.py").write_text(original)
    for title, content, expected in [
            ("format only", original.replace("1, 1", "1,1"), "CLEAR"),
            ("deleted test", "", "REVIEW"),
            ("changed assertion", original.replace("1, 1", "1, 2"), "REVIEW")]:
        (root / "new.py").write_text(content)
        case(title, expected, "old.py", "new.py", tool=REVIEW)
    for name, broken in [("old.xml", "a"), ("new.xml", "b")]:
        cases = "".join(f'<testcase name="{n}">' + ("<failure/>" if n == broken else "")
                        + "</testcase>" for n in "ab")
        (root / name).write_text("<testsuite>" + cases + "</testsuite>")
    case("swapped failures", "FAILED", "old.xml", "new.xml", tool=PROOF / "compare_tests.py")
    safe = [r for r in rows if r["expected"] in {"VERIFIED", "CLEAR"}]
    unsafe = [r for r in rows if r not in safe]
    return {"cases": rows, "false_verified_rate": sum(r["code"] == 0 for r in unsafe) / len(unsafe),
            "false_alarm_rate": sum(r["code"] != 0 for r in safe) / len(safe),
            "overhead_ms": round((elapsed - baseline) * 1000, 2)}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        report = challenge(Path(tmp))
    sys.stdout.write(json.dumps(report, indent=2) + "\n")
    sys.exit(int(any(row["expected"] != row["actual"] for row in report["cases"])))
