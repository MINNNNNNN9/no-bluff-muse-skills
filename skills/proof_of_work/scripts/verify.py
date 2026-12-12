#!/usr/bin/env python3
"""Proof-of-work verification for agent-completed coding tasks.

An agent saying "done" is a claim, not evidence. This script checks the
claim against the working tree:

* detects and runs the project's test command (or one you pass),
* summarises the git diff (files, insertions, deletions, untracked),
* scans added lines for secrets, debug leftovers, and new TODO/FIXME,
* verifies that files the agent claimed to create actually exist,
* emits a Markdown or JSON report and a meaningful exit code.

Exit codes: 0 = verified, 1 = failed checks, 2 = inconclusive
(no test command found and nothing else could be checked).

Usage:
    python3 verify.py [path] [--test-command "..."] [--claim FILE ...]
                      [--no-run] [--json] [--timeout SECONDS]
                      [--staged | --since REF]

Diff modes (what the secret/debug/TODO scan and git summary cover):
    default     unstaged changes plus untracked files (working tree)
    --staged    only staged changes (git diff --cached); use before commit
    --since REF committed changes on this branch since REF, i.e.
                `git diff REF...HEAD` (merge-base semantics, like a PR
                diff against origin/main); uncommitted changes excluded
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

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
        result = run(["git", *args], root, timeout=30)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return ""
    return result.stdout if result.returncode == 0 else ""


def detect_test_command(root: Path) -> list[str] | None:
    """Best-effort detection, in the order a human would try."""
    package_json = root / "package.json"
    if package_json.exists():
        try:
            scripts = json.loads(package_json.read_text(encoding="utf-8")).get("scripts", {})
        except (ValueError, OSError):
            scripts = {}
        if scripts.get("test") and "no test specified" not in scripts["test"]:
            return ["npm", "test", "--silent"]
    if (root / "Cargo.toml").exists():
        return ["cargo", "test", "--quiet"]
    if (root / "go.mod").exists():
        return ["go", "test", "./..."]
    if (root / "pyproject.toml").exists() or (root / "pytest.ini").exists() \
            or (root / "tests").is_dir():
        # Prefer unittest: it needs no third-party install to be truthful.
        if (root / "tests").is_dir():
            return [sys.executable, "-m", "unittest", "discover", "-s", "tests"]
        return [sys.executable, "-m", "pytest", "-q"]
    makefile = root / "Makefile"
    if makefile.exists() and re.search(r"^test\s*:", makefile.read_text(
            encoding="utf-8", errors="ignore"), re.M):
        return ["make", "test"]
    return None


class DiffError(Exception):
    """Raised when a requested diff mode cannot be computed."""


def _require_git_repo(root: Path) -> None:
    result = run(["git", "rev-parse", "--git-dir"], root, timeout=30)
    if result.returncode != 0:
        raise DiffError(f"not a git repository: {root}")


def _added_lines(diff_text: str) -> list[tuple[str, str]]:
    added: list[tuple[str, str]] = []
    current_file = ""
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:]
        elif line.startswith("+") and not line.startswith("+++"):
            added.append((current_file, line[1:]))
    return added


def diff_summary(root: Path, staged: bool = False,
                 since: str | None = None) -> dict:
    """Summarise the selected diff.

    Default: unstaged changes + untracked files. ``staged``: index only
    (``git diff --cached``). ``since``: committed branch changes,
    ``git diff <ref>...HEAD``. Raises DiffError for a non-repo (staged /
    since modes) or an unresolvable ref.
    """
    if staged or since:
        _require_git_repo(root)
    if since:
        probe = run(["git", "rev-parse", "--verify", "--quiet",
                     f"{since}^{{commit}}"], root, timeout=30)
        if probe.returncode != 0:
            raise DiffError(f"invalid git ref for --since: {since!r}")
        range_spec = f"{since}...HEAD"
        changed = [line for line in
                   git(root, "diff", "--name-only", range_spec).splitlines()
                   if line.strip()]
        return {
            "mode": f"since {since}",
            "changed_files": changed,
            "untracked_files": [],
            "shortstat": git(root, "diff", "--shortstat", range_spec).strip(),
            "added_lines": _added_lines(
                git(root, "diff", "--unified=0", range_spec)),
        }
    if staged:
        changed = [line for line in
                   git(root, "diff", "--cached", "--name-only").splitlines()
                   if line.strip()]
        return {
            "mode": "staged",
            "changed_files": changed,
            "untracked_files": [],
            "shortstat": git(root, "diff", "--cached", "--shortstat").strip(),
            "added_lines": _added_lines(
                git(root, "diff", "--cached", "--unified=0")),
        }
    status = git(root, "status", "--porcelain")
    changed, untracked = [], []
    for line in status.splitlines():
        if not line.strip():
            continue
        code, path = line[:2], line[3:].strip()
        (untracked if code == "??" else changed).append(path)
    stat = git(root, "diff", "--shortstat").strip()
    added_lines = _added_lines(git(root, "diff", "--unified=0"))
    # Untracked files are invisible to git diff; scan them whole so a
    # brand-new file cannot smuggle in a secret or a debug print.
    for path in untracked:
        target = root / path
        if target.is_file() and target.stat().st_size < 512_000:
            try:
                for line in target.read_text(encoding="utf-8", errors="ignore").splitlines():
                    added_lines.append((path, line))
            except OSError:
                pass
    return {
        "mode": "worktree",
        "changed_files": changed,
        "untracked_files": untracked,
        "shortstat": stat,
        "added_lines": added_lines,
    }


def scan_added_lines(added_lines: list[tuple[str, str]]) -> dict:
    secrets, debug, todos = [], [], []
    for path, line in added_lines:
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


def verify(root: Path, test_command: list[str] | None, claims: list[str],
           run_tests: bool = True, timeout: int = 600,
           staged: bool = False, since: str | None = None) -> dict:
    checks: list[dict] = []

    for claim in claims:
        exists = (root / claim).exists()
        checks.append({
            "name": f"claimed file exists: {claim}",
            "status": "pass" if exists else "fail",
            "detail": "" if exists else "agent claimed this file but it is not on disk",
        })

    diff = diff_summary(root, staged=staged, since=since)
    scan = scan_added_lines(diff["added_lines"])
    if scan["secrets"]:
        checks.append({"name": "no secrets in added lines", "status": "fail",
                       "detail": "; ".join(f"{s['file']}: {s['finding']}"
                                           for s in scan["secrets"])})
    else:
        checks.append({"name": "no secrets in added lines", "status": "pass", "detail": ""})
    if scan["debug_leftovers"]:
        checks.append({"name": "no debug leftovers", "status": "warn",
                       "detail": "; ".join(f"{d['file']}: {d['finding']}"
                                           for d in scan["debug_leftovers"][:8])})
    if scan["new_todos"]:
        checks.append({"name": "no new TODO/FIXME", "status": "warn",
                       "detail": f"{len(scan['new_todos'])} added"})

    test_result = None
    if run_tests:
        command = test_command or detect_test_command(root)
        if command is None:
            checks.append({"name": "test suite", "status": "inconclusive",
                           "detail": "no test command detected; pass --test-command"})
        else:
            try:
                proc = run(command, root, timeout=timeout)
                output = (proc.stdout + proc.stderr).strip().splitlines()
                test_result = {
                    "command": " ".join(command),
                    "exit_code": proc.returncode,
                    "output_tail": output[-15:],
                }
                checks.append({
                    "name": f"test suite: {' '.join(command)}",
                    "status": "pass" if proc.returncode == 0 else "fail",
                    "detail": f"exit code {proc.returncode}",
                })
            except subprocess.TimeoutExpired:
                checks.append({"name": "test suite", "status": "fail",
                               "detail": f"timed out after {timeout}s"})
            except FileNotFoundError as error:
                checks.append({"name": "test suite", "status": "inconclusive",
                               "detail": f"command not available: {error.filename}"})

    statuses = {check["status"] for check in checks}
    if "fail" in statuses:
        verdict, exit_code = "FAILED", 1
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
        "diff": {
            "mode": diff["mode"],
            "changed_files": diff["changed_files"],
            "untracked_files": diff["untracked_files"],
            "shortstat": diff["shortstat"],
        },
        "scan": scan,
        "tests": test_result,
    }


def render_markdown(report: dict) -> str:
    icon = {"pass": "✅", "fail": "❌", "warn": "⚠️", "inconclusive": "❔"}
    lines = [f"## Proof of work: {report['verdict']}", ""]
    for check in report["checks"]:
        detail = f" — {check['detail']}" if check["detail"] else ""
        lines.append(f"- {icon[check['status']]} {check['name']}{detail}")
    diff = report["diff"]
    lines += ["", f"Diff mode: {diff.get('mode', 'worktree')}", "",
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", default=".", help="project root")
    parser.add_argument("--test-command", help="override detected test command")
    parser.add_argument("--claim", action="append", default=[],
                        help="file the agent claimed to create (repeatable)")
    parser.add_argument("--no-run", action="store_true", help="skip running tests")
    parser.add_argument("--json", action="store_true", help="emit JSON")
    parser.add_argument("--timeout", type=int, default=600)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--staged", action="store_true",
                      help="scan only staged changes (git diff --cached)")
    mode.add_argument("--since", metavar="REF",
                      help="scan committed changes since REF (git diff REF...HEAD)")
    args = parser.parse_args(argv)

    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2
    command = args.test_command.split() if args.test_command else None
    try:
        report = verify(root, command, args.claim,
                        run_tests=not args.no_run, timeout=args.timeout,
                        staged=args.staged, since=args.since)
    except DiffError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=False) if args.json
          else render_markdown(report))
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
