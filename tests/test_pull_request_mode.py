"""Tests for the evidence_code_review pull-request mode reference.

PR mode is only safe if the skill points at it and the reference
keeps the rules that stop an agent posting unreviewed text: pin the
head SHA, draft locally first, post only with user approval for
that specific PR, and re-check the head before posting. These
tests pin that contract.

Run from the repo root:  python3 -m unittest discover -s tests -v
"""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "evidence_code_review"
REFERENCE = SKILL_DIR / "references" / "pull-request-mode.md"


class TestPullRequestMode(unittest.TestCase):
    def test_reference_exists_with_required_sections(self):
        text = REFERENCE.read_text(encoding="utf-8")
        for section in ("## Fetch and pin the diff",
                        "## Review, then draft",
                        "## Post only with user approval",
                        "## Report back"):
            self.assertIn(section, text)

    def test_reference_keeps_posting_gate_and_head_recheck(self):
        text = REFERENCE.read_text(encoding="utf-8")
        self.assertIn("head commit SHA", text)
        self.assertIn("exact draft text", text)
        self.assertIn("Approval to review is not approval", text)
        self.assertIn("re-check the head SHA", text)
        self.assertIn("Never\n  approve or merge", text)

    def test_skill_references_pr_mode_and_severity_guide(self):
        skill = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/pull-request-mode.md", skill)
        self.assertIn("references/severity-guide.md", skill)
        self.assertIn("Approval to review is not approval to post",
                      skill)


if __name__ == "__main__":
    unittest.main()
