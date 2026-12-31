"""Tests for the repo_onboarding skill and its onboarding map template.

Pins the contract that the skill passes the linter, ships the
evidence-backed onboarding map template, and enforces file/line
citations and explicit uninspected bounds.

Run from the repo root:  python3 -m unittest discover -s tests -v
"""

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "repo_onboarding"
TEMPLATE = SKILL_DIR / "references" / "onboarding-map.md"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lint = load_module("lint_skills", ROOT / "tools/lint_skills.py")


class TestRepoOnboarding(unittest.TestCase):
    def test_skill_lints_clean(self):
        self.assertEqual(lint.lint_skill(SKILL_DIR), [])

    def test_template_exists_with_required_sections(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        for section in (
            "## Repository snapshot",
            "## Entry points",
            "## Architecture and data flow",
            "## Build and test verification",
            "## Risk areas",
            "## Open questions",
            "## Uninspected",
        ):
            self.assertIn(section, text)

    def test_template_keeps_evidence_and_uninspected_rules(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        self.assertIn("path:line", text)
        self.assertIn("Never summarize files you did not open", text)
        self.assertIn("never claim knowledge", text)

    def test_skill_references_template_and_file_level_evidence(self):
        skill = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/onboarding-map.md", skill)
        self.assertIn("path:line", skill)
        self.assertIn("Uninspected", skill)


if __name__ == "__main__":
    unittest.main()
