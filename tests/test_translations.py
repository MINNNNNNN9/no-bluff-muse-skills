"""Tests for community skill translation linting and installation.

Verifies that translations under ``skills/<name>/translations/<locale>/SKILL.md``
are validated by ``tools/lint_skills.py`` and selectable via
``tools/install.py --lang <locale>``.

Run from the repo root:  python3 -m unittest discover -s tests -v
"""

import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lint = load_module("lint_skills", ROOT / "tools/lint_skills.py")
install = load_module("install", ROOT / "tools/install.py")


class TestSkillTranslations(unittest.TestCase):
    def test_all_skills_have_valid_zh_tw_translations(self):
        expected_titles = {
            "evidence_code_review": "證據導向程式碼審查",
            "proof_of_work": "完成證明",
            "repo_onboarding": "程式碼庫導覽",
            "root_cause_debugging": "根因除錯",
            "safe_refactor": "安全重構",
        }
        for name, expected in expected_titles.items():
            skill_dir = ROOT / "skills" / name
            zh_md = skill_dir / "translations" / "zh-TW" / "SKILL.md"
            self.assertTrue(zh_md.exists(), f"missing zh-TW translation for {name}")
            self.assertIn(expected, zh_md.read_text(encoding="utf-8"))
            self.assertEqual(lint.lint_skill(skill_dir), [], name)

    def test_invalid_locale_and_secret_in_translation_fail_lint(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = Path(tmp) / "demo_skill"
            shutil.copytree(ROOT / "skills" / "safe_refactor", skill_dir)
            (skill_dir / "skill.yaml").write_text(
                'name: "demo_skill"\ntitle: "Demo"\ndescription: "Demo"\n'
                'category: "Work and knowledge"\ninclude_in_prompt: true\n',
                encoding="utf-8",
            )
            bad_locale = skill_dir / "translations" / "bad_locale!"
            bad_locale.mkdir(parents=True)
            (bad_locale / "SKILL.md").write_text(
                "# Demo\n\n- one\n- two\n- three\n- four\n- sk-" + "a" * 40 + "\n",
                encoding="utf-8",
            )
            problems = lint.lint_skill(skill_dir)
            self.assertTrue(any("invalid BCP-47 locale" in p for p in problems), problems)
            self.assertTrue(any("contain a secret" in p for p in problems), problems)

    def test_install_with_lang_uses_translations_and_falls_back_for_unknown_locale(self):
        with tempfile.TemporaryDirectory() as tmp:
            zh_target = Path(tmp) / "zh-skills"
            installed = install.install(zh_target, lang="zh-TW")
            self.assertEqual(len(installed), 5)
            for name in installed:
                md = (zh_target / name / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn("## 可用連接器", md, name)
                self.assertFalse((zh_target / name / "translations").exists(), name)

            fallback_target = Path(tmp) / "ja-skills"
            fallback_installed = install.install(fallback_target, lang="ja")
            self.assertEqual(len(fallback_installed), 5)
            sr_md = (fallback_target / "safe_refactor" / "SKILL.md").read_text(encoding="utf-8")
            self.assertTrue(sr_md.startswith("# Safe Refactor"))
            self.assertIn("## Available connectors", sr_md)


if __name__ == "__main__":
    unittest.main()
