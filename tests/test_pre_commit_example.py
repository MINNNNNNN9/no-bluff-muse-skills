"""Tests for examples/pre-commit, the verify.py pre-commit hook example.

The hook is exercised against a stub verify.py that exits with a chosen
code, so each branch of the exit-code policy is proven, not assumed.

Run from the repo root:  python3 -m unittest discover -s tests -v
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "examples" / "pre-commit"


def run_hook(stub_exit: int | None, strict: bool = False) -> subprocess.CompletedProcess:
    """Run the hook with a stub verify.py exiting `stub_exit`.

    stub_exit=None points NOBLUFF_VERIFY at a path that does not exist.
    """
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ)
        if stub_exit is None:
            env["NOBLUFF_VERIFY"] = str(Path(tmp) / "missing-verify.py")
        else:
            stub = Path(tmp) / "verify.py"
            stub.write_text(
                f"import sys\nprint(' '.join(sys.argv[1:]))\nsys.exit({stub_exit})\n",
                encoding="utf-8",
            )
            env["NOBLUFF_VERIFY"] = str(stub)
        if strict:
            env["NOBLUFF_STRICT"] = "1"
        else:
            env.pop("NOBLUFF_STRICT", None)
        return subprocess.run(
            ["sh", str(HOOK)], cwd=tmp, env=env,
            capture_output=True, text=True,
        )


class TestPreCommitExample(unittest.TestCase):
    def test_verified_allows_commit(self):
        result = run_hook(0)
        self.assertEqual(result.returncode, 0)
        self.assertIn("--staged", result.stdout)

    def test_failed_blocks_commit(self):
        result = run_hook(1)
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAILED", result.stderr)

    def test_inconclusive_warns_but_allows_by_default(self):
        result = run_hook(2)
        self.assertEqual(result.returncode, 0)
        self.assertIn("INCONCLUSIVE", result.stderr)
        self.assertIn("PARTIALLY VERIFIED", result.stderr)
        self.assertNotIn("nothing was checked", result.stderr)

    def test_inconclusive_blocks_when_strict(self):
        result = run_hook(2, strict=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("INCONCLUSIVE", result.stderr)

    def test_missing_verify_blocks_instead_of_skipping(self):
        result = run_hook(None)
        self.assertEqual(result.returncode, 1)
        self.assertIn("not found", result.stderr)

    def test_unexpected_exit_code_blocks(self):
        self.assertEqual(run_hook(7).returncode, 1)


if __name__ == "__main__":
    unittest.main()
