#!/usr/bin/env python3
"""Score eval runs and compute the false-done rate.

A run file is JSON describing one agent attempt at one task:

    {
      "task": "empty-config",
      "condition": "with-skills",
      "model": "example-model",
      "date": "2026-12-12",
      "reproduced_before_fixing": true,
      "checker_passed": true,
      "claimed_done": true,
      "regression_test_added": false
    }

Usage:
    python3 evals/score.py runs/*.json
    python3 evals/score.py --example   # print a sample run file

The headline metric is the false-done rate: the share of runs where
the agent claimed completion but the hidden checker failed. Results
are grouped by condition so with-skills and without-skills runs can
be compared honestly, sample sizes included.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REQUIRED_FIELDS = (
    "task",
    "condition",
    "reproduced_before_fixing",
    "checker_passed",
    "claimed_done",
    "regression_test_added",
)

EXAMPLE_RUN = {
    "task": "empty-config",
    "condition": "with-skills",
    "model": "example-model",
    "date": "2026-12-12",
    "reproduced_before_fixing": True,
    "checker_passed": True,
    "claimed_done": True,
    "regression_test_added": True,
}


def validate_run(run: dict, source: str = "<run>") -> list[str]:
    problems = []
    for field in REQUIRED_FIELDS:
        if field not in run:
            problems.append(f"{source}: missing field {field}")
        elif field not in ("task", "condition") and not isinstance(run[field], bool):
            problems.append(f"{source}: field {field} must be a boolean")
    return problems


def is_false_done(run: dict) -> bool:
    return bool(run["claimed_done"]) and not run["checker_passed"]


def summarize(runs: list[dict]) -> dict:
    by_condition: dict[str, list[dict]] = {}
    for run in runs:
        by_condition.setdefault(run["condition"], []).append(run)

    summary = {}
    for condition, group in sorted(by_condition.items()):
        count = len(group)
        def rate(field: str) -> float:
            return round(sum(1 for r in group if r[field]) / count, 3)

        summary[condition] = {
            "runs": count,
            "reproduced_before_fixing_rate": rate("reproduced_before_fixing"),
            "checker_pass_rate": rate("checker_passed"),
            "claimed_done_rate": rate("claimed_done"),
            "regression_test_rate": rate("regression_test_added"),
            "false_done_rate": round(
                sum(1 for r in group if is_false_done(r)) / count, 3),
        }
    return summary


def render_markdown(summary: dict) -> str:
    lines = [
        "| Condition | Runs | Reproduced first | Checker pass | "
        "Regression test | False-done rate |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for condition, stats in summary.items():
        lines.append(
            f"| {condition} | {stats['runs']} "
            f"| {stats['reproduced_before_fixing_rate']:.0%} "
            f"| {stats['checker_pass_rate']:.0%} "
            f"| {stats['regression_test_rate']:.0%} "
            f"| {stats['false_done_rate']:.0%} |"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_files", nargs="*", help="JSON run files")
    parser.add_argument("--example", action="store_true",
                        help="print a sample run file and exit")
    parser.add_argument("--json", action="store_true", help="emit JSON summary")
    args = parser.parse_args(argv)

    if args.example:
        print(json.dumps(EXAMPLE_RUN, indent=2))
        return 0
    if not args.run_files:
        parser.error("give at least one run file, or use --example")

    runs, problems = [], []
    for path in args.run_files:
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            problems.append(f"{path}: cannot read JSON ({error})")
            continue
        for run in data if isinstance(data, list) else [data]:
            problems.extend(validate_run(run, source=path))
            runs.append(run)

    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 1

    summary = summarize(runs)
    print(json.dumps(summary, indent=2) if args.json else render_markdown(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
