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
    def test_bundled_zh_tw_translation_lints_clean(self):
        skill_dir = ROOT / "skills" / "proof_of_work"
        zh_md = skill_dir / "translations" / "zh-TW" / "SKILL.md"
        self.assertTrue(zh_md.exists())
        self.assertEqual(lint.lint_skill(skill_dir), [])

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

    def test_install_with_lang_uses_translation_and_falls_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "custom-skills"
            installed = install.install(target, lang="zh-TW")
            self.assertIn("proof_of_work", installed)
            self.assertIn("safe_refactor", installed)

            pow_md = (target / "proof_of_work" / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("完成證明", pow_md)
            self.assertFalse((target / "proof_of_work" / "translations").exists())

            sr_md = (target / "safe_refactor" / "SKILL.md").read_text(encoding="utf-8")
            self.assertTrue(sr_md.startswith("# Safe Refactor"))


if __name__ == "__main__":
    unittest.main()
