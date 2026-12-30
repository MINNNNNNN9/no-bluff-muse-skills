#!/usr/bin/env python3
"""Ask review questions about changes between two versions of a Python test file."""

from __future__ import annotations

import argparse
import ast
import sys
from collections import Counter
from pathlib import Path

SKIPS = {"skip", "skipif", "skipIf", "skipUnless", "skipTest", "xfail", "expectedFailure"}


def read_tests(path: Path) -> dict:
    """Parse, never import, the files under review."""
    tree = ast.parse(path.read_bytes(), filename=str(path))
    tests = {}
    scopes = [("", tree.body)]
    scopes.extend((node.name + ".", node.body) for node in tree.body
                  if isinstance(node, ast.ClassDef))
    for prefix, body in scopes:
        for node in body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if not node.name.startswith("test"):
                continue
            name = prefix + node.name
            if name in tests:
                raise ValueError(f"{path}:{node.lineno}: duplicate {name}")
            tests[name] = node
    return tests


def signals(test):
    """Collect bare assertions, unittest checks and common skip markers."""
    assertions, skips = [], []
    if test is None:
        return assertions, skips
    for node in ast.walk(test):
        if isinstance(node, ast.Assert):
            assertions.append(node)
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Attribute) and func.attr.startswith("assert"):
                assertions.append(node)
            elif isinstance(func, ast.Attribute) and func.attr in SKIPS:
                skips.append(node)
            elif isinstance(func, ast.Name) and func.id in SKIPS:
                skips.append(node)
    for marker in test.decorator_list:
        if isinstance(marker, ast.Attribute) and marker.attr in SKIPS:
            skips.append(marker)
        elif isinstance(marker, ast.Name) and marker.id in SKIPS:
            skips.append(marker)
    return assertions, skips


def unmatched(nodes, other):
    # Ignore locations and formatting, but preserve repeated checks.
    remaining = Counter(ast.dump(node) for node in other)
    for node in nodes:
        key = ast.dump(node)
        if remaining[key]:
            remaining[key] -= 1
        else:
            yield node.lineno


def questions(before: Path, after: Path):
    old, new = read_tests(before), read_tests(after)
    if not old and not new:
        raise ValueError("no Python test functions found")
    for name in sorted(old.keys() | new.keys()):
        if name not in new:
            yield f"{before}:{old[name].lineno} {name}: where did this test move?"
            continue
        previous, old_skips = signals(old.get(name))
        current, new_skips = signals(new[name])
        for line in unmatched(previous, current):
            yield f"{before}:{line} {name}: what justifies changing or removing this assertion?"
        for line in unmatched(new_skips, old_skips):
            yield f"{after}:{line} {name}: why add or change this skip or expected failure?"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        items = list(questions(args.before, args.after))
    except (OSError, SyntaxError, ValueError, RecursionError) as error:
        sys.stderr.write(f"INCONCLUSIVE: {error}\n")
        return 2
    if items:
        sys.stdout.write("\n".join(items) + "\n")
        return 2
    sys.stdout.write("No matching test changes to review.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
