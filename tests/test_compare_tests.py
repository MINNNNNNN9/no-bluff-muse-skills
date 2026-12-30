"""Exercise the standalone comparison CLI with JUnit reports."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[1] / "skills" / "proof_of_work"
          / "scripts" / "compare_tests.py")


def suite(**outcomes):
    cases = "".join(f'<testcase classname="cart" name="{name}">{outcome}</testcase>'
                    for name, outcome in outcomes.items())
    return f"<testsuite>{cases}</testsuite>"


class TestCompareTests(unittest.TestCase):
    def compare(self, before, after, *args):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "before.xml").write_text(before, encoding="utf-8")
            (root / "after.xml").write_text(after, encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(SCRIPT), "before.xml", "after.xml", *args],
                cwd=root, text=True, capture_output=True)

    def test_same_failure_count_can_hide_a_regression(self):
        result = self.compare(
            suite(total="<failure/>", tax="", old="<error/>"),
            suite(total="", tax="<error/>", old="<failure/>"), "--json")
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["new_failures"], ["cart::tax"])
        self.assertEqual(report["still_failing"], ["cart::old"])
        self.assertEqual(report["now_passing"], ["cart::total"])

    def test_a_lost_or_skipped_case_cannot_count_as_fixed(self):
        result = self.compare(
            suite(a="<failure/>", b="", c=""),
            suite(a="<skipped/>", c="", added=""), "--json")
        self.assertEqual(result.returncode, 2)
        report = json.loads(result.stdout)
        self.assertEqual(report["missing"], ["cart::b"])
        self.assertEqual(report["new_skips"], ["cart::a"])
        self.assertEqual(report["now_passing"], [])

    def test_existing_failure_still_fails_even_with_missing_tests(self):
        result = self.compare(suite(a="<failure/>", b=""), suite(a="<failure/>"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("cart::a", result.stdout)
        self.assertIn("cart::b", result.stdout)

    def test_recovery_and_added_tests_with_nested_suites(self):
        result = self.compare(suite(a="<failure/>"),
                              "<testsuites>" + suite(a="", b="") + "</testsuites>")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("cart::a", result.stdout)

    def test_incomplete_or_ambiguous_evidence(self):
        for bad in ("<invalid", suite(), "<testsuite><testcase/></testsuite>",
                    '<testsuite><testcase name="a" status="unknown"/></testsuite>',
                    "<testsuites>" + suite(a="") * 2 + "</testsuites>"):
            with self.subTest(bad=bad):
                result = self.compare(suite(a=""), bad, "--json")
                self.assertEqual(result.returncode, 2)
                self.assertIn("error", json.loads(result.stdout))

    def test_distinct_classes_and_new_failure(self):
        after = ('<testsuite><testcase classname="cart" name="a"/>'
                 '<testcase classname="tax" name="a"><failure/></testcase></testsuite>')
        result = self.compare(suite(a=""), after, "--json")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["new_failures"], ["tax::a"])

    def test_reusing_the_same_report_is_inconclusive(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.xml"
            path.write_text(suite(a=""))
            result = subprocess.run([sys.executable, str(SCRIPT), str(path), str(path)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("separate", result.stdout)

    def test_all_skipped_in_both_reports_remains_inconclusive(self):
        skipped = suite(a="<skipped/>")
        result = self.compare(skipped, skipped)
        self.assertEqual(result.returncode, 2)
        self.assertIn("INCONCLUSIVE", result.stdout)
