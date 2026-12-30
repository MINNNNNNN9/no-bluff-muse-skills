#!/usr/bin/env python3
"""Compare two JUnit XML reports by test identity, without rerunning any code."""

from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def read_cases(path: Path) -> dict[tuple[str, str], str]:
    root = ET.parse(path).getroot()
    if root.tag not in {"testsuites", "testsuite"}:
        raise ValueError(f"{path}: expected JUnit testsuites or testsuite")
    cases = {}
    for case in root.iter("testcase"):
        name = case.get("name", "")
        if not name.strip():
            raise ValueError(f"{path}: testcase without a name")
        key = (case.get("classname", ""), name)
        if key in cases:
            raise ValueError(f"{path}: duplicate testcase {key!r}")
        tags = {child.tag for child in case}
        if tags & {"failure", "error"}:
            cases[key] = "failed"
        elif "skipped" in tags or case.get("status") in {"notrun", "disabled", "skipped"}:
            cases[key] = "skipped"
        elif (tags - {"properties", "system-out", "system-err"}
              or case.get("status") not in {None, "run", "passed"}):
            raise ValueError(f"{path}: unsupported testcase result for {key!r}")
        else:
            cases[key] = "passed"
    if not cases:
        raise ValueError(f"{path}: no test cases found")
    return cases


def compare(before: Path, after: Path) -> dict:
    if before.samefile(after):
        raise ValueError("save separate before and after reports")
    old, new = read_cases(before), read_cases(after)
    changes = {"new_failures": [], "still_failing": [], "now_passing": [],
               "missing": [], "new_skips": []}
    for key in sorted(old.keys() | new.keys()):
        previous, current = old.get(key), new.get(key)
        label = "::".join(part for part in key if part)
        if current is None:
            changes["missing"].append(label)
        elif current == "failed":
            group = "still_failing" if previous == "failed" else "new_failures"
            changes[group].append(label)
        elif current == "skipped" and previous != "skipped":
            changes["new_skips"].append(label)
        elif current == "passed" and previous == "failed":
            changes["now_passing"].append(label)

    if "failed" in new.values():
        verdict, code = "FAILED", 1
    elif changes["missing"] or changes["new_skips"] or "passed" not in new.values():
        verdict, code = "INCONCLUSIVE", 2
    else:
        verdict, code = "PASSED", 0
    return {"verdict": verdict, "exit_code": code, "before": len(old),
            "after": len(new), "skipped": list(new.values()).count("skipped"),
            **changes}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        report = compare(args.before, args.after)
    except (OSError, ET.ParseError, ValueError, LookupError) as error:
        report = {"verdict": "INCONCLUSIVE", "exit_code": 2, "error": str(error)}

    if args.json:
        output = json.dumps(report, indent=2, ensure_ascii=False)
    else:
        lines = [f"Test comparison: {report['verdict']}"]
        if "error" in report:
            lines.append(report["error"])
        else:
            lines.append(f"Cases: {report['before']} before, {report['after']} after"
                         f" ({report['skipped']} skipped after)")
            for group, names in report.items():
                if isinstance(names, list) and names:
                    lines.append(group.replace("_", " ").capitalize() + ":")
                    lines.extend(f"  {name}" for name in names)
        output = "\n".join(lines)
    sys.stdout.write(output + "\n")
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
