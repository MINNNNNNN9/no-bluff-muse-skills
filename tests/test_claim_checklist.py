"""Tests for the proof_of_work claim checklist template.

The template is only useful if the skill points at it and it keeps
the sections the report rules depend on (claim first, evidence,
unverified). These tests pin that contract.

Run from the repo root:  python3 -m unittest discover -s tests -v
"""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "proof_of_work"
TEMPLATE = SKILL_DIR / "references" / "claim-checklist.md"


class TestClaimChecklist(unittest.TestCase):
    def test_template_exists_with_required_sections(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        for section in ("## Claim", "## Scope", "## Evidence",
                        "## Unverified", "## Report wording"):
            self.assertIn(section, text)

    def test_template_keeps_verdict_and_unverified_rules(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        self.assertIn("INCONCLUSIVE", text)
        self.assertIn("not a pass", text)

    def test_skill_references_template(self):
        skill = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/claim-checklist.md", skill)


if __name__ == "__main__":
    unittest.main()
