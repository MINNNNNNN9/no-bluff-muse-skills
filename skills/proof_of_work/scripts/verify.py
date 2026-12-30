#!/usr/bin/env python3
"""Proof-of-work verification for agent-completed coding tasks.

An agent saying "done" is a claim, not evidence. This script checks the
claim against the working tree:

* detects and runs the project's test command (or one you pass),
* summarises the git diff (files, insertions, deletions, untracked),
* scans added lines for secrets, debug leftovers, and new TODO/FIXME,
* verifies that files the agent claimed to create actually exist,
* emits a Markdown or JSON report and a meaningful exit code.

Exit codes: 0 = verified, 1 = failed checks, 2 = partially verified
or inconclusive (including skipped tests via --no-run).

Usage:
    python3 verify.py [path] [--test-command "..."] [--claim FILE ...]
                      [--claim-nonempty FILE ...] [--min-passed N]
                      [--no-run] [--json] [--timeout SECONDS]
                      [--staged | --since REF] [--config FILE]

Diff modes (what the secret/debug/TODO scan and git summary cover):
    default     staged and unstaged changes plus untracked files
                (working tree); outside a git repository the scan
                cannot run and the verdict is inconclusive, never
                verified
    --staged    only staged changes (git diff --cached); use before commit
    --since REF committed changes on this branch since REF, i.e.
                `git diff REF...HEAD` (merge-base semantics, like a PR
                diff against origin/main); uncommitted changes excluded

Config: if `<path>/.nobluff.toml` exists (or `--config` names a file),
it supplies defaults that command-line flags override:

    test_command = "python3 -m unittest discover -s tests"
    claim_files = ["README.md"]
    exclude = ["fixtures/**", "*.snap"]  # paths skipped by the scan

Unknown keys and wrong types are errors, not silently ignored: a
typo'd key must not turn into a check that never ran.
"""

from __future__ import annotations

import argparse
import ast
import fnmatch
import json
import hashlib
import platform
from datetime import datetime, timezone
import os
import tempfile
import re
import shlex
import stat
import subprocess
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10: flat-format fallback below
    tomllib = None

CONFIG_NAME = ".nobluff.toml"
CONFIG_KEYS = {"test_command", "claim_files", "exclude", "min_passed"}

SECRET_PATTERNS = [
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS access key id"),
    (re.compile(r"gh[pousr]_[A-Za-z0-9_]{30,}"), "GitHub token"),
    (re.compile(r"sk-[A-Za-z0-9]{32,}"), "API secret key"),
    (re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"), "private key"),
    (re.compile(r"(?i)(password|passwd|secret|api[_-]?key)\s*[:=]\s*['\"][^'\"]{8,}['\"]"),
     "hard-coded credential"),
]

DEBUG_PATTERNS = [
    (re.compile(r"\bconsole\.(log|debug)\s*\("), "console.log left in code"),
    (re.compile(r"\bdebugger\s*;"), "debugger statement"),
    (re.compile(r"\bimport\s+pdb\b|\bpdb\.set_trace\s*\("), "pdb breakpoint"),
    (re.compile(r"\bbreakpoint\s*\(\s*\)"), "breakpoint() call"),
    (re.compile(r"\bprint\s*\("), "print() call (check it is intentional)"),
]

TODO_PATTERN = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b")


def run(cmd: list[str], cwd: Path, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, check=False
    )


def git(root: Path, *args: str) -> str:
    try:
        # quotepath=false keeps non-ASCII paths readable (and matchable
        # to files on disk) instead of C-style octal escapes.
        result = run(["git", "-c", "core.quotepath=false", *args],
                     root, timeout=30)
    except (OSError, subprocess.TimeoutExpired, UnicodeError) as error:
        raise DiffError(str(error)) from error
    if result.returncode:
        raise DiffError(result.stderr.strip() or f"git {args[0]} failed")
    return result.stdout


def _json_scripts(path: Path) -> dict:
    """The `scripts` mapping of a JSON manifest, or {} if unusable.

    A malformed manifest (scripts as a string, test as a number, ...)
    means "no detectable command", never a crash: detection failing
    must stay distinguishable from tests failing.
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return {}
    scripts = data.get("scripts", {}) if isinstance(data, dict) else {}
    return scripts if isinstance(scripts, dict) else {}


def _uses_pytest(root: Path) -> bool:
    """Look for pytest-specific files or sections, even in mixed suites."""
    if any((root / name).is_file() for name in (
        "pytest.ini", ".pytest.ini", "pytest.toml", ".pytest.toml",
        "conftest.py", "tests/conftest.py",
    )):
        return True
    for name, section in (
        ("pyproject.toml", r"tool\.pytest(?:\.ini_options)?"),
        ("tox.ini", "pytest"),
        ("setup.cfg", "tool:pytest"),
    ):
        try:
            text = (root / name).read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        if re.search(rf"^\s*\[{section}\]\s*(?:[#;].*)?$", text, re.M):
            return True
    for path in (root / "tests").rglob("*.py"):
        if not (path.name.startswith("test") or path.name.endswith("_test.py")):
            continue
        try:
            tree = ast.parse(path.read_bytes())
        except (SyntaxError, OSError):
            continue
        if any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
               and n.name.startswith(("test", "Test")) and
               (not isinstance(n, ast.ClassDef) or not n.bases) for n in tree.body):
            return True
    return False


def detect_test_command(root: Path) -> list[str] | None:
    """Best-effort detection, in the order a human would try."""
    package_json = root / "package.json"
    if package_json.exists():
        test_script = _json_scripts(package_json).get("test")
        if isinstance(test_script, str) and test_script \
                and "no test specified" not in test_script:
            return ["npm", "test", "--silent"]
    if (root / "Cargo.toml").exists():
        return ["cargo", "test", "--quiet"]
    if (root / "go.mod").exists():
        return ["go", "test", "./..."]
    # unittest discovery silently omits pytest's module-level test functions.
    if _uses_pytest(root):
        return [sys.executable, "-m", "pytest", "-q"]
    if (root / "tests").is_dir():
        return [sys.executable, "-m", "unittest", "discover", "-s", "tests"]
    if (root / "pyproject.toml").is_file():
        return [sys.executable, "-m", "pytest", "-q"]
    # Java / Kotlin: Maven, then Gradle (wrapper preferred when present,
    # since it pins the version the project actually builds with).
    if (root / "pom.xml").exists():
        return ["mvn", "-q", "test"]
    if (root / "build.gradle").exists() or (root / "build.gradle.kts").exists():
        gradle = "./gradlew" if (root / "gradlew").is_file() else "gradle"
        return [gradle, "test"]
    # Ruby: RSpec when the project shows it, else the Rakefile test task.
    # A bare Gemfile proves nothing about how tests run, so no guess.
    if (root / "Gemfile").exists():
        if (root / ".rspec").exists() or (root / "spec").is_dir():
            return ["bundle", "exec", "rspec"]
        if (root / "Rakefile").exists():
            return ["bundle", "exec", "rake", "test"]
    # PHP: PHPUnit config wins; a composer `test` script is the fallback.
    if (root / "phpunit.xml").exists() or (root / "phpunit.xml.dist").exists():
        phpunit = "vendor/bin/phpunit" \
            if (root / "vendor/bin/phpunit").exists() else "phpunit"
        return [phpunit]
    composer_json = root / "composer.json"
    if composer_json.exists():
        test_script = _json_scripts(composer_json).get("test")
        if isinstance(test_script, str) and test_script:
            return ["composer", "test"]
    makefile = root / "Makefile"
    if makefile.is_file():
        try:
            make_text = makefile.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            make_text = ""
        if re.search(r"^test\s*:", make_text, re.M):
            return ["make", "test"]
    return None


class DiffError(Exception):
    """Raised when a requested diff mode cannot be computed."""


class ConfigError(Exception):
    """Raised when .nobluff.toml exists but cannot be trusted."""


def _parse_simple_toml(text: str) -> dict:
    """Parse the documented flat config format without tomllib (3.10).

    Supports positive integers, strings and lists of strings.
    Unsupported values raise ConfigError.
    """
    data: dict = {}
    pending = ""
    for raw in text.splitlines():
        line = raw.strip()
        if pending:
            pending += " " + line
            if "]" not in line:
                continue
            line, pending = pending, ""
        elif not line or line.startswith("#"):
            continue
        elif "=" in line and line.split("=", 1)[1].strip().startswith("[") \
                and "]" not in line:
            pending = line
            continue
        key, sep, value = line.partition("=")
        if not sep or not re.fullmatch(r"[A-Za-z0-9_-]+", key.strip()):
            raise ConfigError(
                f"unsupported config line (flat key = value only): {raw!r}")
        try:
            parsed = ast.literal_eval(value.strip())
        except (ValueError, SyntaxError):
            raise ConfigError(
                f"unsupported config value for {key.strip()!r}: "
                f"{value.strip()!r}") from None
        data[key.strip()] = parsed
    if pending:
        raise ConfigError(f"unterminated list in config: {pending!r}")
    return data


def load_config(root: Path, config_path: str | Path | None = None) -> dict:
    """Load .nobluff.toml defaults; absent file means empty defaults.

    Returns {"path": str | None, "test_command": list[str] | None,
    "claim_files": list[str], "exclude": list[str], "min_passed": int | None}. Raises
    ConfigError on unreadable/invalid config, unknown keys, or
    wrong types — never silently ignores a config the user wrote.
    """
    path = Path(config_path) if config_path else root / CONFIG_NAME
    if config_path and not path.is_file():
        raise ConfigError(f"config file not found: {path}")
    if not path.is_file():
        return {"path": None, "test_command": None,
                "claim_files": [], "exclude": [], "min_passed": None}
    try:
        if tomllib is not None:
            with path.open("rb") as handle:
                data = tomllib.load(handle)
        else:
            data = _parse_simple_toml(path.read_text(encoding="utf-8"))
    except ConfigError:
        raise
    except Exception as error:  # TOMLDecodeError, OSError, UnicodeDecodeError
        raise ConfigError(f"cannot parse {path}: {error}") from None
    unknown = sorted(set(data) - CONFIG_KEYS)
    if unknown:
        raise ConfigError(
            f"unknown key(s) in {path}: {', '.join(unknown)} "
            f"(known: {', '.join(sorted(CONFIG_KEYS))})")
    minimum = data.get("min_passed")
    if "min_passed" in data and (type(minimum) is not int or minimum < 1):
        raise ConfigError("min_passed must be a positive integer")
    test_command = data.get("test_command")
    if test_command is not None:
        if not isinstance(test_command, str) or not test_command.strip():
            raise ConfigError("test_command must be a non-empty string")
        try:
            test_command = shlex.split(test_command)
        except ValueError as error:
            raise ConfigError(f"test_command does not parse: {error}") from None
    lists: dict[str, list[str]] = {}
    for key in ("claim_files", "exclude"):
        value = data.get(key, [])
        if not isinstance(value, list) or not all(
                isinstance(item, str) and item.strip() for item in value):
            raise ConfigError(f"{key} must be a list of non-empty strings")
        lists[key] = value
    return {"path": str(path), "test_command": test_command, "min_passed": minimum,
            "claim_files": lists["claim_files"], "exclude": lists["exclude"]}


def _is_excluded(path: str, patterns: list[str]) -> bool:
    for pattern in patterns:
        if fnmatch.fnmatch(path, pattern):
            return True
        prefix = pattern.rstrip("/")
        if "*" not in prefix and "?" not in prefix and (
                path == prefix or path.startswith(prefix + "/")):
            return True
    return False


def _is_git_repo(root: Path) -> bool:
    try:
        result = run(["git", "rev-parse", "--git-dir"], root, timeout=30)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def _require_git_repo(root: Path) -> None:
    if not _is_git_repo(root):
        raise DiffError(f"not a git repository: {root}")


def _git_names(root: Path, *args: str) -> list[str]:
    """Filenames from a git command, NUL-separated so spaces and
    non-ASCII names survive verbatim."""
    return [name for name in git(root, *args, "-z").split("\0") if name]


def _added_lines(diff_text: str) -> list[tuple[str, str]]:
    added: list[tuple[str, str]] = []
    current_file = ""
    in_hunk = False
    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            current_file, in_hunk = "", False
        elif line.startswith("@@"):
            in_hunk = True
        elif not in_hunk and line.startswith("+++ b/"):
            # git appends a tab after paths containing spaces.
            current_file = line[6:].rstrip("\t")
        elif in_hunk and line.startswith("+"):
            # Inside a hunk every '+' line is content, even "+++...".
            added.append((current_file, line[1:]))
    return added


def diff_summary(root: Path, staged: bool = False,
                 since: str | None = None) -> dict:
    """Summarise the selected diff.

    Default: staged + unstaged changes + untracked files. ``staged``:
    index only (``git diff --cached``). ``since``: committed branch
    changes, ``git diff <ref>...HEAD``. Raises DiffError for a non-repo
    (staged / since modes) or an unresolvable ref. In default mode a
    non-repo is reported via ``scan_incomplete`` instead, so the
    verdict degrades to inconclusive rather than verified.
    """
    if staged or since:
        _require_git_repo(root)
    if since:
        probe = run(["git", "rev-parse", "--verify", "--quiet",
                     f"{since}^{{commit}}"], root, timeout=30)
        if probe.returncode != 0:
            raise DiffError(f"invalid git ref for --since: {since!r}")
        range_spec = f"{since}...HEAD"
        return {
            "mode": f"since {since}",
            "changed_files": _git_names(
                root, "diff", "--name-only", range_spec),
            "untracked_files": [],
            "shortstat": git(root, "diff", "--shortstat", range_spec).strip(),
            "added_lines": _added_lines(
                git(root, "diff", "--unified=0", range_spec)),
            "scan_incomplete": [],
        }
    if staged:
        return {
            "mode": "staged",
            "changed_files": _git_names(
                root, "diff", "--cached", "--name-only"),
            "untracked_files": [],
            "shortstat": git(root, "diff", "--cached", "--shortstat").strip(),
            "added_lines": _added_lines(
                git(root, "diff", "--cached", "--unified=0")),
            "scan_incomplete": [],
        }
    if not _is_git_repo(root):
        return {
            "mode": "worktree",
            "changed_files": [],
            "untracked_files": [],
            "shortstat": "",
            "added_lines": [],
            "scan_incomplete": [
                f"not a git repository: {root}; "
                "secret/debug/TODO scan did not run"],
        }
    # -uall lists untracked files individually instead of collapsing
    # a new directory to "newdir/"; -z keeps non-ASCII and spaced
    # names verbatim instead of quoted octal escapes.
    status = git(root, "status", "--porcelain", "-uall", "-z")
    changed, untracked = [], []
    fields = status.split("\0")
    index = 0
    while index < len(fields):
        entry = fields[index]
        index += 1
        if len(entry) < 4:
            continue
        code, path = entry[:2], entry[3:]
        if "R" in code or "C" in code:
            index += 1  # next NUL field is the original path
        (untracked if code == "??" else changed).append(path)
    # Default mode covers the index too: a staged secret must not
    # become invisible just because it was `git add`ed.
    added_lines = _added_lines(git(root, "diff", "--unified=0"))
    added_lines += _added_lines(
        git(root, "diff", "--cached", "--unified=0"))
    scan_incomplete: list[str] = []
    # Untracked files are invisible to git diff; scan them whole so a
    # brand-new file cannot smuggle in a secret or a debug print.
    # No size cap: a cap is a silent blind spot, so stream line by
    # line and report anything unreadable as incomplete coverage.
    for path in untracked:
        target = root / path
        if not target.is_file():
            scan_incomplete.append(
                f"untracked path is not a readable file: {path}")
            continue
        try:
            with target.open(encoding="utf-8", errors="ignore") as handle:
                for line in handle:
                    added_lines.append((path, line.rstrip("\n")))
        except OSError as error:
            scan_incomplete.append(
                f"could not read untracked file {path}: {error}")
    return {
        "mode": "worktree",
        "changed_files": changed,
        "untracked_files": untracked,
        "shortstat": git(root, "diff", "--shortstat").strip(),
        "added_lines": added_lines,
        "scan_incomplete": scan_incomplete,
    }


def scan_added_lines(added_lines: list[tuple[str, str]],
                     exclude_patterns: list[str] | None = None) -> dict:
    secrets, debug, todos = [], [], []
    for path, line in added_lines:
        if exclude_patterns and _is_excluded(path, exclude_patterns):
            continue
        for pattern, label in SECRET_PATTERNS:
            if pattern.search(line):
                secrets.append({"file": path, "finding": label})
        for pattern, label in DEBUG_PATTERNS:
            if pattern.search(line):
                # print() in a CLI entry point or test is usually fine.
                if "print()" in label and any(
                        part in path for part in ("cli", "test", "__main__", "example")):
                    continue
                debug.append({"file": path, "finding": label, "line": line.strip()[:120]})
        if TODO_PATTERN.search(line):
            todos.append({"file": path, "line": line.strip()[:120]})
    # De-duplicate identical findings (same file + label).
    def dedupe(items: list[dict]) -> list[dict]:
        seen, out = set(), []
        for item in items:
            key = (item["file"], item.get("finding", ""), item.get("line", ""))
            if key not in seen:
                seen.add(key)
                out.append(item)
        return out

    return {"secrets": dedupe(secrets), "debug_leftovers": dedupe(debug),
            "new_todos": dedupe(todos)}


def _passing_count(output: str) -> int | None:
    """Read the terminal summary only. Unknown counts stay distinct from zero."""
    text = re.sub(r"\x1b\[[0-9;]*m", "", output).strip()
    # unittest counts skips and expected failures in its total.
    match = re.search(
        r"^Ran (\d+) tests? in [\d.]+s\s+OK(?: \(([^)\n]+)\))?\Z", text, re.M)
    if match:
        passed = int(match[1])
        if match[2]:
            for item in match[2].split(", "):
                other = re.fullmatch(r"(?:skipped|expected failures)=(\d+)", item)
                if not other:
                    return None
                passed -= int(other[1])
        return max(0, passed)

    # Node's built-in spec and TAP reporters use the same final counters.
    # Anchor the full block so a lone "# pass 0" log cannot change a verdict.
    node = re.search(
        r"^([ℹ#]) tests \d+\n\1 suites \d+\n\1 pass (\d+)\n\1 fail \d+\n"
        r"\1 cancelled \d+\n\1 skipped \d+\n\1 todo \d+\n\1 duration_ms [\d.]+\Z",
        text, re.M)
    if node:
        return int(node[2])

    # pytest prints one final line. Count only top-level passes, never subtests.
    last = text.rpartition("\n")[2].strip("= ")
    match = re.fullmatch(r"(.+) in [\d.]+s(?: \([\d:]+\))?", last)
    if not match:
        return None
    if match[1] == "no tests ran":
        return 0
    passed = None
    for item in match[1].split(", "):
        count = re.fullmatch(r"(\d+) (passed|skipped|xfailed|xpassed|failed|errors?)", item)
        if count:
            if count[2] == "passed":
                passed = int(count[1])
            elif passed is None:
                passed = 0
        elif not re.fullmatch(r"\d+ (?:warnings?|deselected|subtests? passed)", item):
            return None
    return passed


NO_PASSES = "no passing tests (empty, skipped or expected failures)"


def _empty_suite_reason(output: str) -> str | None:
    return NO_PASSES if _passing_count(output) == 0 else None


def _test_run(proc: subprocess.CompletedProcess, minimum: int | None) -> dict:
    # Never sum counts across streams or repetitions.
    counts = [_passing_count(stream) for stream in (proc.stdout, proc.stderr)]
    passed = min((n for n in counts if n is not None), default=None)
    status, reason = "pass", None
    if proc.returncode:
        status = "fail"
    elif passed is None:
        if minimum is not None:
            status, reason = "inconclusive", "passing count unknown"
    elif minimum is not None and passed < minimum:
        status, reason = "fail", f"{passed} passed, need at least {minimum}"
    elif passed == 0:
        status, reason = "inconclusive", NO_PASSES
    return {"exit_code": proc.returncode, "passed": passed, "status": status, "reason": reason}


def _file_check(path: Path, nonempty: bool) -> str:
    """An empty string means the file meets the requested claim."""
    try:
        info = path.stat()
    except FileNotFoundError:
        return "claimed file does not exist"
    except (OSError, ValueError) as error:
        return f"cannot inspect claimed file: {error}"
    if not stat.S_ISREG(info.st_mode):
        return "expected a regular file"
    if nonempty and info.st_size == 0:
        return "file is empty"
    return ""


def verify(root: Path, test_command: list[str] | None, claims: list[str],
           run_tests: bool = True, timeout: int = 600,
           staged: bool = False, since: str | None = None,
           config_path: str | Path | None = None,
           nonempty_claims: list[str] | None = None,
           repeat: int = 1, scope: list[str] | None = None,
           min_passed: int | None = None) -> dict:
    diff = diff_summary(root, staged=staged, since=since)
    with tempfile.TemporaryDirectory() as tmp:
        target = root
        if run_tests and (staged or since):
            target = Path(tmp) / "source"
            target.mkdir()
            env = os.environ.copy()
            if since:
                env["GIT_INDEX_FILE"] = str(Path(tmp) / "index")
                subprocess.run(["git", "read-tree", "HEAD"], cwd=root, env=env, check=True)
            subprocess.run(["git", "checkout-index", "--all", f"--prefix={target}/"],
                           cwd=root, check=True, env=env)
        report = _verify(target, test_command, claims, run_tests, timeout,
                         config_path, nonempty_claims, diff, repeat, scope, min_passed)
        report["root"] = str(root)
        return report


def _verify(root, test_command, claims, run_tests, timeout, config_path,
            nonempty_claims, diff, repeat, scope, min_passed):
    config = load_config(root, config_path)
    if min_passed is None:
        min_passed = config["min_passed"]
    # Config supplies defaults; explicit arguments win. Claims merge
    # (config first, de-duplicated) so --claim adds to, not replaces.
    nonempty_claims = nonempty_claims or []
    claims = list(dict.fromkeys([*config["claim_files"], *claims, *nonempty_claims]))
    checks: list[dict] = []

    scan = scan_added_lines(diff["added_lines"], config["exclude"])
    if scan["secrets"]:
        checks.append({"name": "no secrets in added lines", "status": "fail",
                       "detail": "; ".join(f"{s['file']}: {s['finding']}"
                                           for s in scan["secrets"])})
    elif diff["scan_incomplete"]:
        # "No secrets found" means nothing if part of the tree was
        # never scanned; say so instead of passing.
        checks.append({"name": "no secrets in added lines",
                       "status": "inconclusive",
                       "detail": "scan incomplete: "
                                 + "; ".join(diff["scan_incomplete"])})
    else:
        checks.append({"name": "no secrets in added lines", "status": "pass", "detail": ""})
    if scan["debug_leftovers"]:
        checks.append({"name": "no debug leftovers", "status": "warn",
                       "detail": "; ".join(f"{d['file']}: {d['finding']}"
                                           for d in scan["debug_leftovers"][:8])})
    if scan["new_todos"]:
        checks.append({"name": "no new TODO/FIXME", "status": "warn",
                       "detail": f"{len(scan['new_todos'])} added"})

    if scope:
        paths = set(diff["changed_files"] + diff["untracked_files"])
        outside = sorted(path for path in paths if not _is_excluded(path, scope))
        checks.append({"name": "change scope", "status": "inconclusive" if outside else "pass",
                       "detail": ", ".join(outside)})
    test_result = None
    unstable = False
    if not run_tests:
        checks.append({"name": "test suite", "status": "inconclusive",
                       "detail": "skipped by --no-run"})
    else:
        command = test_command or config["test_command"] \
            or detect_test_command(root)
        if command is None:
            checks.append({"name": "test suite", "status": "inconclusive",
                           "detail": "no test command detected; pass --test-command"})
        else:
            try:
                runs = []
                for _ in range(repeat):
                    proc = run(command, root, timeout=timeout)
                    runs.append(_test_run(proc, min_passed))
                codes = [r["exit_code"] for r in runs]
                unstable = 0 in codes and any(codes)
                output = (proc.stdout + "\n" + proc.stderr).strip().splitlines()
                test_result = {"command": shlex.join(command), "runs": runs,
                               "min_passed": min_passed, "exit_code": proc.returncode,
                               "output_tail": output[-15:]}
                status = max((r["status"] for r in runs),
                             key=("pass", "inconclusive", "fail").index)
                detail = f"exit code {codes[0]}" if repeat == 1 else f"exit codes {codes}"
                if min_passed is not None:
                    detail += f", minimum {min_passed} per run"
                for i, result in enumerate(runs, 1):
                    reason = result["reason"]
                    if reason is None and min_passed is not None and result["passed"] is not None:
                        reason = f"{result['passed']} passed"
                    if reason:
                        detail += f" (run {i}: {reason})"
                checks.append({"name": f"test suite: {test_result['command']}",
                               "status": status, "detail": detail})
            except subprocess.TimeoutExpired:
                checks.append({"name": "test suite", "status": "fail",
                               "detail": f"timed out after {timeout}s"})
            except FileNotFoundError as error:
                checks.append({"name": "test suite", "status": "inconclusive",
                               "detail": f"command not available: {error.filename}"})

    file_checks = []
    for claim in claims:
        nonempty = claim in nonempty_claims
        label = "claimed nonempty file" if nonempty else "claimed file exists"
        error = _file_check(root / claim, nonempty)
        file_checks.append({
            "name": f"{label}: {claim}",
            "status": "fail" if error else "pass",
            "detail": error,
        })

    checks = file_checks + checks
    statuses = {check["status"] for check in checks}
    if "fail" in statuses:
        verdict, exit_code = ("UNSTABLE" if unstable else "FAILED"), 1
    elif statuses <= {"inconclusive"} or (
            "inconclusive" in statuses and "pass" not in statuses):
        verdict, exit_code = "INCONCLUSIVE", 2
    elif "inconclusive" in statuses:
        verdict, exit_code = "PARTIALLY VERIFIED", 2
    else:
        verdict, exit_code = "VERIFIED", 0

    return {
        "verdict": verdict,
        "exit_code": exit_code,
        "root": str(root),
        "checks": checks,
        "claimed_files": claims,
        "diff": {
            "mode": diff["mode"],
            "changed_files": diff["changed_files"],
            "untracked_files": diff["untracked_files"],
            "shortstat": diff["shortstat"],
            "scan_incomplete": diff["scan_incomplete"],
        },
        "scan": scan,
        "tests": test_result,
        "config": {"path": config["path"], "exclude": config["exclude"]},
    }


def render_markdown(report: dict) -> str:
    icon = {"pass": "✅", "fail": "❌", "warn": "⚠️", "inconclusive": "❔"}
    lines = [f"## Proof of work: {report['verdict']}", ""]
    for check in report["checks"]:
        detail = f" — {check['detail']}" if check["detail"] else ""
        lines.append(f"- {icon[check['status']]} {check['name']}{detail}")
    diff = report["diff"]
    lines += ["", f"Diff mode: {diff.get('mode', 'worktree')}"]
    config = report.get("config") or {}
    if config.get("path"):
        lines.append(f"Config: {config['path']}"
                     + (f" (scan excludes: {', '.join(config['exclude'])})"
                        if config.get("exclude") else ""))
    lines += ["",
              f"Changed: {len(diff['changed_files'])} file(s), "
                  f"untracked: {len(diff['untracked_files'])} file(s)"
                  + (f" ({diff['shortstat']})" if diff["shortstat"] else "")]
    if report["tests"]:
        lines += ["", f"Test command: `{report['tests']['command']}` "
                      f"(exit {report['tests']['exit_code']})", "", "```",
                  *report["tests"]["output_tail"], "```"]
    lines += ["", "_Generated by proof_of_work/scripts/verify.py. "
                  "A claim without this evidence is not done._"]
    return "\n".join(lines)


def fingerprint(root, output):
    """Hash visible project inputs, including path names, modes and index."""
    digest = hashlib.sha256()
    tracked = set(_git_names(root, "ls-files", "--cached"))
    untracked = set(_git_names(root, "ls-files", "--others", "--exclude-standard"))
    digest.update(git(root, "ls-files", "--stage", "-z").encode())
    for name in sorted(tracked | untracked):
        path = root / name
        if name not in tracked and (path == output or name == ".nobluff/handoff.md"
                                    or "__pycache__" in path.parts):
            continue
        digest.update(os.fsencode(name) + b"\0")
        if path.is_symlink():
            data = os.fsencode(os.readlink(path))
        elif not path.exists():
            digest.update(b"missing\0")
            continue
        elif path.is_file():
            data = path.read_bytes()
        else:
            raise DiffError(f"unsupported snapshot input: {name}")
        digest.update(str(path.lstat().st_mode).encode() + b"\0")
        digest.update(hashlib.sha256(data).digest())
    return {"head": git(root, "rev-parse", "HEAD").strip(),
            "sha256": digest.hexdigest(), "python": sys.version,
            "platform": platform.platform()}


def output_digest(root: Path, name: str) -> str:
    """Read only regular files inside the project, even for paths from saved JSON."""
    path = (root / name).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f"expected a regular file inside the project: {name}")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def stale_reasons(root: Path, saved: dict, inputs: dict) -> list[str]:
    if not isinstance(saved, dict) or saved.get("verdict") != "VERIFIED":
        return ["snapshot has no verified result"]
    reasons = []
    if saved.get("inputs") != inputs:
        reasons.append("project inputs or environment changed")
    outputs = saved.get("claimed_outputs")
    names = saved.get("claimed_files")
    if (not isinstance(outputs, dict) or not isinstance(names, list)
            or not all(isinstance(name, str) for name in names)
            or outputs.keys() != set(names)):
        return reasons + ["missing output evidence, regenerate the snapshot"]
    for name, expected in outputs.items():
        try:
            current = output_digest(root, name)
        except (OSError, ValueError, RuntimeError):
            reasons.append(f"missing or unreadable output: {name}")
        else:
            if current != expected:
                reasons.append(f"changed output: {name}")
    return reasons


def handoff(root, report):
    target = root / ".nobluff/handoff.md"
    if target.parent.is_symlink() or target.is_symlink():
        raise DiffError("refusing symlinked handoff path")
    target.parent.mkdir(exist_ok=True)
    lines = ["# " + report["verdict"]]
    for title, statuses in (("Verified checks", {"pass"}), ("Unverified", {"inconclusive", "warn"}),
                            ("Known failures", {"fail"})):
        lines.append("\n## " + title)
        for c in report["checks"]:
            if c["status"] in statuses:
                lines.append(f"- {c['name']} {c['detail']}")
    lines.extend(["\n## Next action", "Review the diff." if not report["exit_code"]
                  else "Resolve missing evidence and failures, then rerun verification."])
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", default=".", help="project root")
    parser.add_argument("--test-command", help="override detected test command")
    parser.add_argument("--claim", action="append", default=[],
                        help="file the agent claimed to create (repeatable)")
    parser.add_argument("--claim-nonempty", action="append", default=[], metavar="FILE",
                        help="require a regular file with at least one byte (repeatable)")
    parser.add_argument("--no-run", action="store_true",
                        help="skip tests (exit 2 unless another check fails)")
    parser.add_argument("--json", action="store_true", help="emit JSON")
    parser.add_argument("--timeout", type=int, default=600)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--staged", action="store_true",
                      help="scan only staged changes (git diff --cached)")
    mode.add_argument("--since", metavar="REF",
                      help="scan committed changes since REF (git diff REF...HEAD)")
    parser.add_argument("--config", metavar="FILE",
                        help="config file (default: <path>/.nobluff.toml if present)")
    parser.add_argument("--min-passed", type=int, metavar="N",
                        help="require at least N passing tests in every run")
    parser.add_argument("--repeat", type=int, default=1, help="number of test runs")
    parser.add_argument("--scope", action="append", help="allowed change glob, repeatable")
    evidence = parser.add_mutually_exclusive_group()
    evidence.add_argument("--snapshot", type=Path, help="save new worktree evidence JSON")
    evidence.add_argument("--check-snapshot", type=Path, help="check saved evidence freshness")
    parser.add_argument("--handoff", action="store_true", help="write .nobluff/handoff.md")
    args = parser.parse_args(argv)
    if (args.snapshot or args.check_snapshot) and (args.staged or args.since):
        parser.error("snapshots require worktree mode")
    if args.min_passed is not None and args.min_passed < 1:
        parser.error("--min-passed must be positive")
    if args.check_snapshot and (
            args.min_passed is not None or args.claim or args.claim_nonempty
            or args.test_command or args.config or args.scope or args.no_run
            or args.handoff or args.repeat != 1 or args.timeout != 600):
        parser.error("--check-snapshot only checks saved evidence. Run verification for new options.")
    if args.repeat < 1:
        parser.error("--repeat must be positive")

    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2
    try:
        command = shlex.split(args.test_command) if args.test_command else None
    except ValueError as error:
        print(f"error: --test-command does not parse: {error}", file=sys.stderr)
        return 2
    try:
        output = args.snapshot or args.check_snapshot
        if output:
            output = output.absolute()
            before = fingerprint(root, output)
            if args.check_snapshot:
                saved = json.loads(output.read_text(encoding="utf-8"))
                reasons = stale_reasons(root, saved, before)
                result = {"verdict": "STALE" if reasons else "CURRENT",
                          "exit_code": 2 if reasons else 0, "reasons": reasons}
                text = json.dumps(result) if args.json else "\n".join([result["verdict"], *reasons])
                sys.stdout.write(text + "\n")
                return result["exit_code"]
        report = verify(root, command, args.claim,
                        run_tests=not args.no_run, timeout=args.timeout,
                        staged=args.staged, since=args.since,
                        config_path=args.config, nonempty_claims=args.claim_nonempty,
                        repeat=args.repeat, scope=args.scope, min_passed=args.min_passed)
        if args.snapshot:
            report["inputs"] = before
            report["timestamp"] = datetime.now(timezone.utc).isoformat()
            if before != fingerprint(root, output):
                report["checks"].append({"name": "stable inputs", "status": "inconclusive",
                                         "detail": "inputs changed during verification"})
                if report["exit_code"] != 1:
                    report.update(verdict="STALE", exit_code=2)
            if report["verdict"] == "VERIFIED":
                # Build outputs may be generated during the run and ignored by Git.
                report["claimed_outputs"] = {
                    name: output_digest(root, name) for name in report["claimed_files"]
                }
            with output.open("x", encoding="utf-8") as f:
                json.dump(report, f, indent=2)
        if args.handoff:
            handoff(root, report)
    except (DiffError, ConfigError, OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=False) if args.json
          else render_markdown(report))
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
