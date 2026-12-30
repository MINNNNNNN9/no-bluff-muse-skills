"""Regression tests for the Python test review helper."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[1] / "skills" / "evidence_code_review"
          / "scripts" / "review_tests.py")


class TestReviewTests(unittest.TestCase):
    def review(self, before, after):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "old.py").write_text(before, encoding="utf-8")
            (root / "new.py").write_text(after, encoding="utf-8")
            return subprocess.run([sys.executable, str(SCRIPT), "old.py", "new.py"],
                                  cwd=root, capture_output=True, text=True)

    def test_changed_expectation_references_original_line(self):
        old = "def test_total():\n    assert total() == 90\n"
        result = self.review(old, old.replace("90", "100"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("old.py:2", result.stdout)
        self.assertIn("test_total", result.stdout)
        self.assertIn("assertion", result.stdout)

    def test_deleted_method_and_new_skip_have_distinct_locations(self):
        old = ("class A:\n    def test_x(self): self.assertTrue(check())\n"
               "class B:\n    def test_x(self): self.assertEqual(x, 2)\n")
        new = ("class B:\n    @unittest.skip('disabled')\n"
               "    def test_x(self): pass\n")
        result = self.review(old, new)
        self.assertEqual(result.returncode, 2)
        for marker in ("old.py:2", "A.test_x", "old.py:4", "B.test_x", "new.py:2", "skip"):
            self.assertIn(marker, result.stdout)

    def test_new_skip_markers_and_calls(self):
        old = "async def test_x(): await work()\n"
        for new in ("@pytest.mark.xfail\n" + old,
                    "@pytest.mark.skipif(flag, reason='offline')\n" + old,
                    "async def test_x(): pytest.skip('offline')\n"):
            with self.subTest(new=new):
                result = self.review(old, new)
                self.assertEqual(result.returncode, 2)
                self.assertIn("new.py:1", result.stdout)

    def test_formatting_and_additional_assertions_need_no_review(self):
        old = "raise RuntimeError()\ndef test_ok(): assert x==2\n"
        new = "def test_ok():\n    assert x == 2  # same\n    assert y == 3\n"
        result = self.review(old, new)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_ambiguous_or_invalid_sources_are_inconclusive(self):
        old = "def test_a(): pass\n"
        for new in (old + old, "def test_a("):
            result = self.review(old, new)
            self.assertEqual(result.returncode, 2)
            self.assertIn("INCONCLUSIVE", result.stderr)
