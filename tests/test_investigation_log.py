"""Tests for the root_cause_debugging investigation log template.

The template is only useful if the skill points at it and it keeps
the sections the debugging rules depend on (reproduction first, at
least two hypotheses, falsification checks, unverified scope).
These tests pin that contract.

Run from the repo root:  python3 -m unittest discover -s tests -v
"""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "root_cause_debugging"
TEMPLATE = SKILL_DIR / "references" / "investigation-log.md"


class TestInvestigationLog(unittest.TestCase):
    def test_template_exists_with_required_sections(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        for section in ("## Symptom", "## Reproduction",
                        "## Hypotheses", "## Checks run",
                        "## Root cause", "## Fix and proof",
                        "## Unverified"):
            self.assertIn(section, text)

    def test_template_keeps_falsification_and_workaround_rules(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        self.assertIn("at least two", text)
        self.assertIn("proven wrong", text)
        self.assertIn("label any", text)
        self.assertIn("workaround as a workaround", text)

    def test_skill_references_template_and_playbook(self):
        skill = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/investigation-log.md", skill)
        self.assertIn("references/bisection-playbook.md", skill)


if __name__ == "__main__":
    unittest.main()
