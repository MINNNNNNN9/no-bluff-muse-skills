"""Tests for proof_of_work/scripts/verify.py and the skill linter.

Run from the repo root:  python3 -m unittest discover -s tests -v
"""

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


verify = load_module("verify", ROOT / "skills/proof_of_work/scripts/verify.py")
lint = load_module("lint_skills", ROOT / "tools/lint_skills.py")
install = load_module("install", ROOT / "tools/install.py")


def make_project(tmp: Path, test_body: str = "assert True") -> Path:
    (tmp / "tests").mkdir()
    (tmp / "tests" / "test_sample.py").write_text(
        f"import unittest\n\n\nclass T(unittest.TestCase):\n"
        f"    def test_it(self):\n        {test_body}\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)
    subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=tmp, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=tmp, check=True)
    subprocess.run(["git", "add", "-A"], cwd=tmp, check=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=tmp, check=True)
    return tmp


class TestVerify(unittest.TestCase):
    def test_verified_when_tests_pass_and_claim_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            (root / "feature.py").write_text("VALUE = 1\n", encoding="utf-8")
            report = verify.verify(root, None, ["feature.py"])
            self.assertEqual(report["verdict"], "VERIFIED")
            self.assertEqual(report["exit_code"], 0)

    def test_failed_when_tests_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp), test_body="assert False")
            report = verify.verify(root, None, [])
            self.assertEqual(report["verdict"], "FAILED")
            self.assertEqual(report["exit_code"], 1)

    def test_failed_when_claimed_file_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            report = verify.verify(root, None, ["does_not_exist.py"])
            self.assertEqual(report["verdict"], "FAILED")

    def test_claim_rejects_directory_but_allows_empty_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            (root / "__init__.py").touch()
            report = verify.verify(root, None, ["__init__.py", "tests"])
            self.assertEqual(report["checks"][0]["status"], "pass")
            self.assertEqual(report["checks"][1]["status"], "fail")
            self.assertIn("regular file", report["checks"][1]["detail"])
            self.assertEqual(report["verdict"], "FAILED")

    def test_nonempty_claim_strengthens_a_configured_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            (root / ".nobluff.toml").write_text('claim_files = ["report.txt"]\n')
            target = root / "report.txt"
            target.touch()
            cmd = [sys.executable, verify.__file__, str(root),
                   "--claim-nonempty", "report.txt", "--claim-nonempty", "tests/test_sample.py"]
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("file is empty", result.stdout)
            self.assertEqual(result.stdout.count("report.txt"), 1)
            target.write_text("result\n")
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0)
            self.assertIn("nonempty file: tests/test_sample.py", result.stdout)

    def test_secret_in_new_file_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            (root / "config.py").write_text(
                'API_KEY = "sk-' + "a" * 40 + '"\n', encoding="utf-8")
            report = verify.verify(root, None, [])
            self.assertEqual(report["verdict"], "FAILED")
            self.assertTrue(report["scan"]["secrets"])

    def test_debug_leftover_warns_but_does_not_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            (root / "app.js").write_text("console.log('hi');\n", encoding="utf-8")
            report = verify.verify(root, None, [])
            self.assertEqual(report["verdict"], "VERIFIED")
            self.assertTrue(report["scan"]["debug_leftovers"])

    def test_no_run_reports_missing_test_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp), test_body="self.fail()")
            result = subprocess.run(
                [sys.executable, verify.__file__, str(root), "--no-run"],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("PARTIALLY VERIFIED", result.stdout)
            self.assertIn("skipped by --no-run", result.stdout)
            report = verify.verify(root, None, [], run_tests=False)
            self.assertIsNone(report["tests"])
            self.assertIn({"name": "test suite", "status": "inconclusive",
                           "detail": "skipped by --no-run"}, report["checks"])

    def test_all_skipped_is_partial_but_a_real_pass_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp), test_body="self.skipTest('offline')")
            report = verify.verify(root, None, [])
            self.assertEqual(report["tests"]["exit_code"], 0)
            self.assertEqual(report["verdict"], "PARTIALLY VERIFIED")
            self.assertEqual(report["exit_code"], 2)
            self.assertIn("skipped", report["checks"][-1]["detail"])
            with (root / "tests/test_sample.py").open("a") as tests:
                tests.write("\n    def test_real(self):\n        self.assertEqual(2 + 2, 4)\n")
            report = verify.verify(root, None, [])
            self.assertEqual(report["verdict"], "VERIFIED")

    def test_inconclusive_without_test_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            report = verify.verify(root, None, [])
            self.assertIn(report["verdict"], ("INCONCLUSIVE", "PARTIALLY VERIFIED"))
            self.assertEqual(report["exit_code"], 2)

    def test_detects_unittest_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            command = verify.detect_test_command(root)
            self.assertIn("unittest", command)


class TestPythonSummaries(unittest.TestCase):
    def test_unittest_zero_and_skipped(self):
        for summary in ("Ran 0 tests in 0.000s\n\nOK",
                        "Ran 2 tests in 0.001s\n\nOK (skipped=2)"):
            self.assertTrue(verify._empty_suite_reason(summary))
        self.assertIsNone(verify._empty_suite_reason(
            "Ran 2 tests in 0.001s\n\nOK (skipped=1)"))

    def test_pytest_skips_with_warnings_and_colour(self):
        for summary in ("1 skipped in 0.02s",
                        "=== \033[33m2 skipped\033[0m, 1 warning in 0.34s ===",
                        "1 deselected, 2 skipped in 1.21s",
                        "no tests ran in 0.01s"):
            with self.subTest(summary=summary):
                self.assertTrue(verify._empty_suite_reason(summary))

    def test_mixed_or_unrelated_output_does_not_trigger(self):
        for summary in ("1 passed, 1 skipped in 0.01s",
                        "1 skipped in 0.02s\n1 passed in 0.02s",
                        "a diagnostic about 1 skipped in 1.23s", ""):
            self.assertIsNone(verify._empty_suite_reason(summary))


class TestPassingCounts(unittest.TestCase):
    def test_node_spec_and_tap_require_actual_passes(self):
        for prefix in ("ℹ", "#"):
            for passed, skipped, todo in ((0, 0, 0), (0, 1, 0), (0, 0, 1), (2, 1, 1)):
                summary = "\n".join(f"{prefix} {line}" for line in (
                    f"tests {passed + skipped + todo}", "suites 0", f"pass {passed}",
                    "fail 0", "cancelled 0", f"skipped {skipped}", f"todo {todo}",
                    "duration_ms 38.51"))
                with self.subTest(summary=summary):
                    self.assertEqual(bool(verify._empty_suite_reason(summary)), passed == 0)
                    self.assertEqual(verify._passing_count(summary), passed)
        self.assertIsNone(verify._passing_count("# pass 0\n# skipped 1"))

    def test_python_counts_exclude_non_passing_results(self):
        for summary, expected in (
            ("Ran 4 tests in 0.01s\n\nOK (skipped=1, expected failures=1)", 2),
            ("Ran 1 test in 0.01s\n\nOK (expected failures=1)", 0),
            ("=== \033[32m3 passed\033[0m, 1 skipped, 4 xfailed, 1 warning in 0.02s ===", 3),
            ("1 skipped, 1 deselected, 1 xfailed in 0.03s", 0),
            ("2 passed, 3 subtests passed in 0.50s", 2),
            ("log: 99 passed in 0.01s", None),
            ("unrecognised output", None),
        ):
            with self.subTest(summary=summary):
                self.assertEqual(verify._passing_count(summary), expected)

    def test_only_positive_integer_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for value in ("true", "0", "-1", "2.5", '"3"'):
                (root / ".nobluff.toml").write_text(f"min_passed = {value}\n")
                with self.subTest(value=value), self.assertRaises(verify.ConfigError):
                    verify.load_config(root)


class TestDetectTestCommand(unittest.TestCase):
    def detect(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, body in files.items():
                path = root / name
                if body is None:
                    path.mkdir(parents=True, exist_ok=True)
                else:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(body, encoding="utf-8")
            return verify.detect_test_command(root)

    def test_pytest_markers_win_over_unittest_discovery(self):
        for name, body in (
            ("pytest.ini", "[pytest]\n"),
            (".pytest.ini", ""),
            ("pytest.toml", ""),
            (".pytest.toml", ""),
            ("pyproject.toml", "[tool.pytest.ini_options] # pytest\n"),
            ("pyproject.toml", "[tool.pytest]\n"),
            ("tox.ini", "[tox]\n[pytest]\n"),
            ("setup.cfg", "[tool:pytest]\n"),
            ("tests/conftest.py", ""),
            ("conftest.py", ""),
        ):
            with self.subTest(name=name, body=body):
                self.assertEqual(self.detect({"tests": None, name: body}),
                                 [sys.executable, "-m", "pytest", "-q"])

    def test_unrelated_config_keeps_unittest_discovery(self):
        command = self.detect({"tests": None, "pyproject.toml": "[tool.black]\n",
                               "tox.ini": "[tox]\n", "setup.cfg": "[metadata]\n"})
        self.assertEqual(command, [sys.executable, "-m", "unittest",
                                   "discover", "-s", "tests"])

    def test_maven_and_gradle(self):
        self.assertEqual(self.detect({"pom.xml": "<project/>"}),
                         ["mvn", "-q", "test"])
        self.assertEqual(self.detect({"build.gradle.kts": ""}),
                         ["gradle", "test"])
        self.assertEqual(
            self.detect({"build.gradle": "", "gradlew": "#!/bin/sh\n"}),
            ["./gradlew", "test"])

    def test_ruby_rspec_vs_rake(self):
        self.assertEqual(
            self.detect({"Gemfile": "", "spec": None}),
            ["bundle", "exec", "rspec"])
        self.assertEqual(
            self.detect({"Gemfile": "", "Rakefile": "task :test\n"}),
            ["bundle", "exec", "rake", "test"])
        # A bare Gemfile does not prove how tests run: no guess.
        self.assertIsNone(self.detect({"Gemfile": ""}))

    def test_php_phpunit_vs_composer(self):
        self.assertEqual(self.detect({"phpunit.xml.dist": "<phpunit/>"}),
                         ["phpunit"])
        self.assertEqual(
            self.detect({"phpunit.xml": "<phpunit/>",
                         "vendor/bin/phpunit": "#!/usr/bin/env php\n"}),
            ["vendor/bin/phpunit"])
        self.assertEqual(
            self.detect({"composer.json": '{"scripts": {"test": "phpunit"}}'}),
            ["composer", "test"])

    def test_malformed_manifests_do_not_crash(self):
        # Deep-review finding: these used to raise AttributeError /
        # TypeError / IsADirectoryError instead of "no command found".
        self.assertIsNone(self.detect(
            {"package.json": '{"scripts": "npm test"}'}))
        self.assertIsNone(self.detect(
            {"package.json": '{"scripts": {"test": 42}}'}))
        self.assertIsNone(self.detect({"Makefile": None}))
        self.assertIsNone(self.detect(
            {"composer.json": '{"scripts": {"test": ["phpunit"]}}'}))


class TestDiffModes(unittest.TestCase):
    def git(self, root, *args):
        subprocess.run(["git", *args], cwd=root, check=True,
                       capture_output=True)

    def test_staged_flags_staged_secret_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            (root / "config.py").write_text(
                'API_KEY = "sk-' + "a" * 40 + '"\n', encoding="utf-8")
            # Unstaged/untracked: staged mode must not flag it...
            report = verify.verify(root, None, [], run_tests=False,
                                   staged=True)
            self.assertEqual(report["diff"]["mode"], "staged")
            self.assertFalse(report["scan"]["secrets"])
            # ...but the default worktree mode does.
            report = verify.verify(root, None, [], run_tests=False)
            self.assertTrue(report["scan"]["secrets"])
            # Once staged, staged mode flags it.
            self.git(root, "add", "config.py")
            report = verify.verify(root, None, [], run_tests=False,
                                   staged=True)
            self.assertTrue(report["scan"]["secrets"])
            self.assertIn("config.py", report["diff"]["changed_files"])

    def test_since_scans_committed_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                                  capture_output=True, text=True,
                                  check=True).stdout.strip()
            (root / "config.py").write_text(
                'API_KEY = "sk-' + "b" * 40 + '"\n', encoding="utf-8")
            self.git(root, "add", "-A")
            self.git(root, "commit", "-qm", "add config")
            report = verify.verify(root, None, [], run_tests=False,
                                   since=base)
            self.assertEqual(report["diff"]["mode"], f"since {base}")
            self.assertTrue(report["scan"]["secrets"])
            self.assertIn("config.py", report["diff"]["changed_files"])
            # Nothing committed since HEAD itself: clean scan.
            report = verify.verify(root, None, [], run_tests=False,
                                   since="HEAD")
            self.assertFalse(report["scan"]["secrets"])

    def test_since_invalid_ref_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            with self.assertRaises(verify.DiffError):
                verify.verify(root, None, [], run_tests=False,
                              since="no-such-ref-xyz")
            code = verify.main([str(root), "--no-run",
                                "--since", "no-such-ref-xyz"])
            self.assertEqual(code, 2)

    def test_staged_outside_git_repo_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(verify.DiffError):
                verify.verify(Path(tmp), None, [], run_tests=False,
                              staged=True)
            code = verify.main([tmp, "--no-run", "--staged"])
            self.assertEqual(code, 2)


class TestSecretScanCoverage(unittest.TestCase):
    """Regression tests for the 2026-12-17 deep-review blocker: five
    ways a secret used to slip past the default scan as VERIFIED."""

    SECRET = 'API_KEY = "sk-' + "a" * 40 + '"\n'

    def test_secret_in_untracked_directory_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            (root / "newdir").mkdir()
            (root / "newdir" / "config.py").write_text(
                self.SECRET, encoding="utf-8")
            report = verify.verify(root, None, [], run_tests=False)
            self.assertEqual(report["verdict"], "FAILED")
            self.assertIn("newdir/config.py",
                          [s["file"] for s in report["scan"]["secrets"]])

    def test_secret_in_non_ascii_filename_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            (root / "設定.py").write_text(self.SECRET, encoding="utf-8")
            report = verify.verify(root, None, [], run_tests=False)
            self.assertEqual(report["verdict"], "FAILED")
            self.assertIn("設定.py",
                          [s["file"] for s in report["scan"]["secrets"]])

    def test_staged_only_secret_fails_in_default_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            (root / "config.py").write_text(self.SECRET, encoding="utf-8")
            subprocess.run(["git", "add", "config.py"], cwd=root,
                           check=True, capture_output=True)
            report = verify.verify(root, None, [], run_tests=False)
            self.assertEqual(report["verdict"], "FAILED")
            self.assertTrue(report["scan"]["secrets"])

    def test_secret_in_large_untracked_file_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            (root / "big.py").write_text(
                "#" + "x" * 600_000 + "\n" + self.SECRET, encoding="utf-8")
            report = verify.verify(root, None, [], run_tests=False)
            self.assertEqual(report["verdict"], "FAILED")
            self.assertTrue(report["scan"]["secrets"])

    def test_non_git_repo_is_inconclusive_not_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config.py").write_text(self.SECRET, encoding="utf-8")
            report = verify.verify(root, None, [], run_tests=False)
            self.assertEqual(report["verdict"], "INCONCLUSIVE")
            self.assertEqual(report["exit_code"], 2)
            self.assertTrue(report["diff"]["scan_incomplete"])
            secret_check = next(
                c for c in report["checks"]
                if c["name"] == "no secrets in added lines")
            self.assertEqual(secret_check["status"], "inconclusive")

    def test_secret_in_tracked_non_ascii_file_is_attributed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            target = root / "設定.py"
            target.write_text("VALUE = 1\n", encoding="utf-8")
            subprocess.run(["git", "add", "-A"], cwd=root, check=True,
                           capture_output=True)
            subprocess.run(["git", "commit", "-qm", "add"], cwd=root,
                           check=True, capture_output=True)
            target.write_text(self.SECRET, encoding="utf-8")
            report = verify.verify(root, None, [], run_tests=False)
            self.assertEqual(report["verdict"], "FAILED")
            self.assertIn("設定.py",
                          [s["file"] for s in report["scan"]["secrets"]])


class TestConfig(unittest.TestCase):
    def write_config(self, root, body):
        (root / ".nobluff.toml").write_text(body, encoding="utf-8")

    def test_config_supplies_test_command_and_claim_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            (root / "feature.py").write_text("VALUE = 1\n", encoding="utf-8")
            self.write_config(
                root,
                f'test_command = "{sys.executable} -m unittest '
                f'discover -s tests"\nclaim_files = ["feature.py"]\n')
            report = verify.verify(root, None, [])
            self.assertEqual(report["verdict"], "VERIFIED")
            self.assertIn("unittest", report["tests"]["command"])
            self.assertTrue(report["config"]["path"].endswith(".nobluff.toml"))

    def test_explicit_test_command_overrides_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            self.write_config(
                root, f'test_command = "{sys.executable} -c '
                      f'\\"raise SystemExit(1)\\""\n')
            report = verify.verify(
                root, [sys.executable, "-c", "pass"], [])
            self.assertEqual(report["verdict"], "VERIFIED")

    def test_config_claim_files_merge_with_cli_claims(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            (root / "a.py").write_text("A = 1\n", encoding="utf-8")
            self.write_config(root, 'claim_files = ["a.py", "missing.py"]\n')
            report = verify.verify(root, None, ["a.py"], run_tests=False)
            names = [check["name"] for check in report["checks"]]
            self.assertEqual(names.count("claimed file exists: a.py"), 1)
            self.assertEqual(report["verdict"], "FAILED")  # missing.py

    def test_exclude_skips_scan_only_for_matching_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            self.write_config(root, 'exclude = ["fixtures/**"]\n')
            (root / "fixtures").mkdir()
            (root / "fixtures" / "config.py").write_text(
                'API_KEY = "sk-' + "a" * 40 + '"\n', encoding="utf-8")
            report = verify.verify(root, None, [], run_tests=False)
            self.assertFalse(report["scan"]["secrets"])
            (root / "config.py").write_text(
                'API_KEY = "sk-' + "b" * 40 + '"\n', encoding="utf-8")
            report = verify.verify(root, None, [], run_tests=False)
            self.assertTrue(report["scan"]["secrets"])

    def test_invalid_config_errors_instead_of_being_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp))
            self.write_config(root, 'test_comand = "make test"\n')  # typo
            with self.assertRaises(verify.ConfigError):
                verify.verify(root, None, [], run_tests=False)
            self.assertEqual(verify.main([str(root), "--no-run"]), 2)
            self.write_config(root, 'claim_files = "README.md"\n')
            with self.assertRaises(verify.ConfigError):
                verify.load_config(root)
            self.write_config(root, "this is not toml =\n")
            with self.assertRaises(verify.ConfigError):
                verify.load_config(root)

    def test_absent_config_and_simple_parser_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = verify.load_config(Path(tmp))
            self.assertIsNone(config["path"])
            self.assertEqual(config["claim_files"], [])
        parsed = verify._parse_simple_toml(
            '# comment\ntest_command = "make test"\n'
            "exclude = [\n  'fixtures/**',\n  \"*.snap\",\n]\n")
        self.assertEqual(parsed["test_command"], "make test")
        self.assertEqual(parsed["exclude"], ["fixtures/**", "*.snap"])
        with self.assertRaises(verify.ConfigError):
            verify._parse_simple_toml("[tool.nobluff]\n")


class TestRepoItself(unittest.TestCase):
    def test_all_skills_lint_clean(self):
        for folder in sorted((ROOT / "skills").iterdir()):
            if folder.is_dir():
                self.assertEqual(lint.lint_skill(folder), [], folder.name)

    def test_installer_discovers_all_skills(self):
        names = [path.name for path in install.discover_skills()]
        self.assertEqual(
            names,
            [
                "evidence_code_review",
                "proof_of_work",
                "repo_onboarding",
                "root_cause_debugging",
                "safe_refactor",
            ],
        )

    def test_installer_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "custom-skills"
            installed = install.install(target, dry_run=True)
            self.assertEqual(len(installed), 5)
            self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
