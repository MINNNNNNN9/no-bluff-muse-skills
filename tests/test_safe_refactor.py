"""Tests for the safe_refactor skill and its checklist template.

Pins the contract that the skill passes the linter, ships the
before/after behaviour-preservation checklist, and points at the
shared verification scripts.

Run from the repo root:  python3 -m unittest discover -s tests -v
"""

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "safe_refactor"
TEMPLATE = SKILL_DIR / "references" / "refactor-checklist.md"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lint = load_module("lint_skills", ROOT / "tools/lint_skills.py")


class TestSafeRefactor(unittest.TestCase):
    def test_skill_lints_clean(self):
        self.assertEqual(lint.lint_skill(SKILL_DIR), [])

    def test_template_exists_with_required_sections(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        for section in (
            "## Refactor goal",
            "## Invariants",
            "## Baseline evidence",
            "## Characterization tests",
            "## Post-refactor verification",
            "## Unverified",
        ):
            self.assertIn(section, text)

    def test_template_keeps_parity_and_unverified_rules(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        self.assertIn("unmodified code", text)
        self.assertIn("disappeared or newly skipped", text)
        self.assertIn("never claim", text)

    def test_skill_references_template_and_verifiers(self):
        skill = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/refactor-checklist.md", skill)
        self.assertIn("compare_tests.py", skill)
        self.assertIn("verify.py", skill)


if __name__ == "__main__":
    unittest.main()
