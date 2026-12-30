"""Review npm dependency changes against a Git revision at the project root."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def review(base, audit):
    revision = subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", base + "^{commit}"],
        text=True).strip()
    files = subprocess.check_output(["git", "ls-tree", "--name-only", revision], text=True)
    old = json.loads(subprocess.check_output(["git", "show", revision + ":package.json"])) \
        if "package.json" in files.splitlines() else {}
    new = json.loads(Path("package.json").read_bytes())
    changes, problems = [], []
    lock = Path("package-lock.json")
    packages = json.loads(lock.read_bytes()).get("packages", {}) if lock.exists() else {}
    for group in ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies"):
        a, b = old.get(group, {}), new.get(group, {})
        for name in sorted(a.keys() | b.keys()):
            if a.get(name) != b.get(name):
                changes.append({"group": group, "name": name,
                                "before": a.get(name), "after": b.get(name)})
        if b != packages.get("", {}).get(group, {}):
            problems.append(f"lock mismatch in {group}")
    if changes and "" not in packages:
        problems.append("missing npm lock v2/v3 root")
    hooks = [key for key in ("preinstall", "install", "postinstall", "prepare")
             if key in new.get("scripts", {}) and
             new["scripts"][key] != old.get("scripts", {}).get(key)]
    vulnerabilities = None
    if audit:
        proc = subprocess.run(["npm", "audit", "--json", "--ignore-scripts"],
                              capture_output=True, text=True, timeout=120)
        vulnerabilities = json.loads(proc.stdout)["metadata"]["vulnerabilities"]
        if vulnerabilities["total"]:
            problems.append("npm audit findings")
        elif proc.returncode:
            raise ValueError("npm audit failed")
    return {"changes": changes, "install_hooks": hooks, "problems": problems,
            "audit": vulnerabilities, "exit_code": 1 if problems else 2 if changes or hooks else 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--audit", action="store_true", help="send dependency query to npm registry")
    args = parser.parse_args()
    try:
        report = review(args.base, args.audit)
    except (OSError, ValueError, KeyError, AttributeError, TypeError, subprocess.SubprocessError) as error:
        report = {"error": str(error), "exit_code": 2}
    sys.stdout.write(json.dumps(report, indent=2) + "\n")
    sys.exit(report["exit_code"])
