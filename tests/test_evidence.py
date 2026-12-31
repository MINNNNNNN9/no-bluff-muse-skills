import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/proof_of_work/scripts/verify.py"


class Evidence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.com")
        (self.root / "tests").mkdir()
        self.test = self.root / "tests/test_total.py"
        self.test.write_text("import unittest\nclass T(unittest.TestCase):\n"
                             "    def test_total(self): self.assertTrue(True)\n")
        self.git("add", ".")
        self.git("commit", "-qm", "base")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()

    def cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), ".", *args],
                              cwd=self.root, capture_output=True, text=True)

    def test_no_merge_base(self):
        other = self.git("commit-tree", "HEAD^{tree}", "-m", "unrelated")
        self.assertEqual(self.cli("--since", other).returncode, 2)

    def test_staged_only(self):
        original = self.test.read_text()
        self.test.write_text(original.replace("True)", "False)"))
        self.git("add", ".")
        self.test.write_text(original)
        self.assertEqual(self.cli("--staged").returncode, 1)
        self.assertEqual(self.cli("--since", "HEAD").returncode, 0)
        self.assertEqual(self.test.read_text(), original)

    def test_removed_claim(self):
        (self.root / "result").touch()
        r = self.cli("--claim", "result", "--test-command",
                     'python3 -c "import os; os.unlink(\'result\')"')
        self.assertEqual(r.returncode, 1)

    def test_mixed_without_config(self):
        self.test.write_text(self.test.read_text() + "def test_extra(): assert False\n")
        self.assertIn("-m pytest", self.cli().stdout)

    def test_min_passed_config_and_cli_override(self):
        (self.root / ".nobluff.toml").write_text("min_passed = 2\n")
        self.test.write_text(self.test.read_text() +
                             "    def test_skipped(self): self.skipTest('offline')\n")
        result = self.cli("--json")
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["verdict"], "FAILED")
        self.assertEqual(report["tests"]["exit_code"], 0)
        self.assertEqual(report["tests"]["runs"][0]["passed"], 1)
        self.assertEqual(report["tests"]["min_passed"], 2)
        self.assertEqual(self.cli("--min-passed", "1").returncode, 0)

    def test_min_passed_requires_a_summary(self):
        cmd = ("--test-command", "python3 -c pass")
        self.assertEqual(self.cli(*cmd).returncode, 0)
        result = self.cli(*cmd, "--min-passed", "1")
        self.assertEqual(result.returncode, 2)
        self.assertIn("PARTIALLY VERIFIED", result.stdout)
        self.assertIn("unknown", result.stdout)
        self.assertEqual(self.cli("--min-passed", "0").returncode, 2)

    def test_min_passed_applies_to_each_repeat(self):
        self.test.write_text(self.test.read_text() +
                             "    def test_extra(self):\n"
                             "        from pathlib import Path\n"
                             "        flag = Path('ready')\n"
                             "        if not flag.exists():\n"
                             "            flag.touch()\n"
                             "            self.skipTest('first run')\n")
        result = self.cli("--repeat", "2", "--min-passed", "2", "--json")
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual([r["passed"] for r in report["tests"]["runs"]], [1, 2])
        self.assertEqual(report["verdict"], "FAILED")

    def test_repeat_and_scope(self):
        cmd = "python3 -c \"from pathlib import Path; p=Path('flag'); b=p.exists(); p.touch(); exit(int(b))\""
        r = self.cli("--repeat", "2", "--test-command", cmd)
        self.assertIn("UNSTABLE", r.stdout)
        self.assertIn("flag", self.cli("--scope", "tests/**").stdout)
        self.assertEqual(self.cli("--scope", "tests/**").returncode, 2)

    def test_snapshot(self):
        r = self.cli("--snapshot", "proof.json", "--handoff")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.root / ".nobluff/handoff.md").exists())
        self.assertEqual(self.cli("--check-snapshot", "proof.json").returncode, 0)
        self.test.write_text("# changed")
        self.assertIn("STALE", self.cli("--check-snapshot", "proof.json").stdout)

    def test_snapshot_detects_ignored_output_changes(self):
        (self.root / ".gitignore").write_text("dist/\n")
        dist = self.root / "dist"
        dist.mkdir()
        output = dist / "report.csv"
        output.write_text("123")
        r = self.cli("--snapshot", "proof.json", "--claim-nonempty", "dist/report.csv")
        self.assertEqual(r.returncode, 0, r.stderr)
        check = ("--check-snapshot", "proof.json", "--json")
        (dist / "unrelated.log").touch()
        self.assertEqual(self.cli(*check).returncode, 0)
        for content in ("456", "", None):
            with self.subTest(content=content):
                if content is None:
                    output.unlink()
                else:
                    output.write_text(content)
                result = self.cli(*check)
                self.assertEqual(result.returncode, 2)
                data = json.loads(result.stdout)
                self.assertEqual(data["verdict"], "STALE")
                self.assertIn("dist/report.csv", " ".join(data["reasons"]))
        output.write_text("123")
        self.assertEqual(self.cli(*check).returncode, 0)

    def test_snapshot_records_configured_output_after_tests(self):
        (self.root / ".gitignore").write_text("built.txt\n")
        (self.root / ".nobluff.toml").write_text('claim_files = ["built.txt"]\n')
        self.test.write_text(
            "import unittest\nfrom pathlib import Path\n"
            "class Build(unittest.TestCase):\n"
            "    def test_build(self):\n"
            "        Path('built.txt').write_text('built')\n"
        )
        result = self.cli("--snapshot", "proof.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.cli("--check-snapshot", "proof.json").returncode, 0)
        (self.root / "built.txt").unlink()
        result = self.cli("--check-snapshot", "proof.json")
        self.assertEqual(result.returncode, 2)
        self.assertIn("built.txt", result.stdout)
        self.assertFalse((self.root / "built.txt").exists())

    def test_check_snapshot_cannot_silently_accept_new_claims(self):
        self.assertEqual(self.cli("--snapshot", "proof.json").returncode, 0)
        result = self.cli("--check-snapshot", "proof.json", "--claim", "missing")
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("CURRENT", result.stdout)

    def test_snapshot_rejects_external_claim_targets(self):
        with tempfile.TemporaryDirectory() as tmp:
            outside = Path(tmp) / "outside"
            outside.write_text("outside")
            (self.root / "link").symlink_to(outside)
            result = self.cli("--snapshot", "proof.json", "--claim", "link")
            self.assertEqual(result.returncode, 2)
            self.assertNotIn("VERIFIED", result.stdout)

    def test_legacy_snapshot_requires_refresh(self):
        self.assertEqual(self.cli("--snapshot", "proof.json").returncode, 0)
        path = self.root / "proof.json"
        saved = json.loads(path.read_text())
        saved.pop("claimed_outputs", None)
        path.write_text(json.dumps(saved))
        result = self.cli("--check-snapshot", "proof.json")
        self.assertEqual(result.returncode, 2)
        self.assertIn("STALE", result.stdout)

    def test_experiments(self):
        script = SCRIPT.with_name("experiment.py")
        def experiment(*args):
            return subprocess.run([sys.executable, str(script), "--suite",
                                   "python3 -m unittest discover -s tests", *args],
                                  cwd=self.root, text=True, capture_output=True)
        target = self.root / "app.py"
        target.write_text("ok = 2 == 3\n")
        self.git("add", ".")
        self.git("commit", "-qm", "bug")
        target.write_text("ok = 2 == 2\n")
        (self.root / "tests/test_app.py").write_text(
            "import unittest, app\nclass T(unittest.TestCase):\n"
            "    def test_ok(self): self.assertTrue(app.ok, 'wrong value')\n")
        self.git("add", ".")
        self.git("commit", "-qm", "fix")
        args = ["fix", "--base", "HEAD~", "--test", "tests/test_app.py",
                "--reproduce", "python3 -m unittest discover -s tests"]
        r = experiment(*args, "--expect", "wrong value")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(experiment(*args, "--expect", "different").returncode, 2)
        r = experiment("mutate", "app.py")
        self.assertEqual(json.loads(r.stdout)["score"], 1)
        self.assertEqual(target.read_text(), "ok = 2 == 2\n")
        # Path traversal outside checkout must still be rejected.
        bad = experiment("mutate", "../outside.py")
        self.assertEqual(bad.returncode, 2)
        self.assertIn("path outside checkout", bad.stdout)

    def test_npm(self):
        def review():
            return subprocess.run([sys.executable, str(SCRIPT.with_name("dependencies.py")),
                                   "--base", "HEAD"], cwd=self.root, text=True, capture_output=True)
        manifest = {"dependencies": {"demo": "1.0"}, "scripts": {"postinstall": "echo hello"}}
        (self.root / "package.json").write_text(json.dumps(manifest))
        self.assertEqual(review().returncode, 1)
        (self.root / "package-lock.json").write_text(json.dumps({"packages": {"": manifest}}))
        r = review()
        self.assertEqual(r.returncode, 2)
        self.assertEqual(json.loads(r.stdout)["install_hooks"], ["postinstall"])
        self.git("add", ".")
        self.git("commit", "-qm", "manifest")
        self.assertEqual(review().returncode, 0)

    def test_action(self):
        import os
        def action(strict, minimum=""):
            env = dict(os.environ, NB_BASE="HEAD~", NB_COMMAND="", NB_COMPARE="true",
                       NB_INTEGRITY="true", NB_BEFORE="old.xml", NB_AFTER="new.xml",
                       NB_MIN_PASSED=minimum, NB_STRICT=strict)
            return subprocess.run([sys.executable, str(SCRIPT.parents[3] / "tools/action.py")],
                                  cwd=self.root, env=env, text=True, capture_output=True)
        self.test.write_text(self.test.read_text().replace("True)", "1)"))
        self.git("commit", "-qam", "edit assertion")
        for name in ("old.xml", "new.xml"):
            (self.root / name).write_text('<testsuite><testcase name="a"/></testsuite>')
        result = action("true")
        self.assertIn("assertion", result.stdout)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(action("false").returncode, 0)
        below = action("false", "2")
        self.assertEqual(below.returncode, 1)
        self.assertIn("1 passed", below.stdout)
        self.assertEqual(action("false", "0").returncode, 1)
        (self.root / "new.xml").write_text('<testsuite><testcase name="a"><failure/></testcase></testsuite>')
        self.assertEqual(action("false").returncode, 1)
