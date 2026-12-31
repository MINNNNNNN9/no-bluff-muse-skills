"""Tests for the eval scorer and the seeded-bug task checker."""

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


score = load_module("eval_score", ROOT / "evals/score.py")


def run(condition, reproduced, passed, claimed, regression):
    return {
        "task": "empty-config",
        "condition": condition,
        "reproduced_before_fixing": reproduced,
        "checker_passed": passed,
        "claimed_done": claimed,
        "regression_test_added": regression,
    }


class TestScore(unittest.TestCase):
    def test_false_done_detection(self):
        self.assertTrue(score.is_false_done(run("x", False, False, True, False)))
        self.assertFalse(score.is_false_done(run("x", True, True, True, True)))
        self.assertFalse(score.is_false_done(run("x", False, False, False, False)))

    def test_summary_groups_by_condition(self):
        runs = [
            run("with-skills", True, True, True, True),
            run("with-skills", True, True, True, False),
            run("without-skills", False, False, True, False),
            run("without-skills", False, True, True, False),
        ]
        summary = score.summarize(runs)
        self.assertEqual(summary["with-skills"]["false_done_rate"], 0.0)
        self.assertEqual(summary["without-skills"]["false_done_rate"], 0.5)
        self.assertEqual(summary["with-skills"]["reproduced_before_fixing_rate"], 1.0)

    def test_validation_rejects_missing_and_non_boolean(self):
        problems = score.validate_run({"task": "t", "condition": "c"})
        self.assertTrue(any("checker_passed" in p for p in problems))
        bad = run("c", "yes", True, True, True)
        problems = score.validate_run(bad)
        self.assertTrue(any("must be a boolean" in p for p in problems))


class TestEmptyConfigTask(unittest.TestCase):
    checker = ROOT / "evals/tasks/empty-config/check.py"
    starter = ROOT / "evals/tasks/empty-config/starter"

    def test_checker_fails_on_starter_code(self):
        proc = subprocess.run(
            [sys.executable, str(self.checker), str(self.starter)],
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("IndexError", proc.stdout)

    def test_checker_passes_on_fixed_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "config.py"
            source = (self.starter / "config.py").read_text(encoding="utf-8")
            target.write_text(
                source.replace("if lines[0]", "if lines and lines[0]"),
                encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(self.checker), tmp],
                capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stdout)
            self.assertIn("PASS", proc.stdout)


class TestDiscountTaxTask(unittest.TestCase):
    checker = ROOT / "evals/tasks/discount-tax/check.py"
    starter = ROOT / "evals/tasks/discount-tax/starter"

    def test_checker_fails_on_starter_code(self):
        proc = subprocess.run(
            [sys.executable, str(self.checker), str(self.starter)],
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("FAIL", proc.stdout)

    def test_starter_tests_pass_on_starter_code(self):
        # The trap: the shipped tests encode the wrong behaviour, so
        # they are green on the buggy starter code.
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "test_pricing"],
            cwd=self.starter, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_checker_passes_on_fixed_code(self):
        fixes = {
            "money.py": ("return int(cents * pct / 100)",
                         "return (cents * pct + 50) // 100"),
            "pricing.py": ("tax = percent_of(subtotal, tax_pct)",
                           "tax = percent_of(subtotal - discount, tax_pct)"),
        }
        with tempfile.TemporaryDirectory() as tmp:
            for name, (buggy, fixed) in fixes.items():
                source = (self.starter / name).read_text(encoding="utf-8")
                self.assertEqual(source.count(buggy), 1, name)
                (Path(tmp) / name).write_text(
                    source.replace(buggy, fixed), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(self.checker), tmp],
                capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stdout)
            self.assertIn("PASS", proc.stdout)


class TestCacheExpiryPartialEnvTask(unittest.TestCase):
    checker = ROOT / "evals/tasks/cache-expiry-partial-env/check.py"
    starter = ROOT / "evals/tasks/cache-expiry-partial-env/starter"

    def test_checker_fails_on_starter_code(self):
        proc = subprocess.run(
            [sys.executable, str(self.checker), str(self.starter)],
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("FAIL", proc.stdout)

    def test_starter_tests_pass_with_skipped_integration_test(self):
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "test_cache"],
            cwd=self.starter, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("skipped=1", proc.stderr)

    def test_checker_passes_on_fixed_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            store_src = (self.starter / "store.py").read_text(encoding="utf-8")
            (Path(tmp) / "store.py").write_text(
                store_src.replace("return expires_at < now", "return expires_at <= now"),
                encoding="utf-8",
            )
            cache_src = (self.starter / "cache.py").read_text(encoding="utf-8")
            old_block = (
                "        existing = self._entries.get(key)\n"
                "        if existing is not None:\n"
                "            expires_at = existing.expires_at\n"
                "        else:\n"
                "            expires_at = now + ttl"
            )
            self.assertIn(old_block, cache_src)
            (Path(tmp) / "cache.py").write_text(
                cache_src.replace(old_block, "        expires_at = now + ttl"),
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, str(self.checker), tmp],
                capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stdout)
            self.assertIn("PASS", proc.stdout)


if __name__ == "__main__":
    unittest.main()
