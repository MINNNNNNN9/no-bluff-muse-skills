#!/usr/bin/env python3
"""Hidden checker for the empty-config task.

Usage: python3 check.py <directory-containing-config.py>
Exits 0 only when empty/whitespace configs return defaults and
non-empty parsing behaviour is unchanged.
"""

import importlib.util
import sys
from pathlib import Path


def load_config_module(directory: Path):
    spec = importlib.util.spec_from_file_location(
        "candidate_config", directory / "config.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: check.py <directory>", file=sys.stderr)
        return 2
    module = load_config_module(Path(sys.argv[1]))
    parse = module.parse_config
    defaults = dict(module.DEFAULTS)

    cases = [
        ("empty string returns defaults", lambda: parse("") == defaults),
        ("whitespace only returns defaults", lambda: parse("  \n\n ") == defaults),
        ("section header only returns defaults",
         lambda: parse("[server]\n") == defaults),
        ("values override defaults",
         lambda: parse("port=9000\n")["port"] == "9000"),
        ("header plus values parse",
         lambda: parse("[server]\nhost=example.com\n")["host"] == "example.com"),
        ("comments and blanks ignored",
         lambda: parse("# note\n\ndebug=true\n")["debug"] == "true"),
        ("untouched defaults survive",
         lambda: parse("port=1\n")["host"] == defaults["host"]),
    ]
    failures = []
    for name, check in cases:
        try:
            ok = bool(check())
        except Exception as error:  # noqa: BLE001 - checker reports any crash
            ok = False
            failures.append(f"{name}: raised {type(error).__name__}: {error}")
            continue
        if not ok:
            failures.append(f"{name}: wrong result")

    if failures:
        print("FAIL")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print(f"PASS ({len(cases)} cases)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
