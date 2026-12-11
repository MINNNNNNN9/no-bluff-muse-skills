#!/usr/bin/env python3
"""Hidden checker for the pagination-gap task.

Usage: python3 check.py <directory-containing-pagination.py>
"""

import importlib.util
import sys
from pathlib import Path


def load_module(directory: Path):
    spec = importlib.util.spec_from_file_location(
        "candidate_pagination", directory / "pagination.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: check.py <directory>", file=sys.stderr)
        return 2
    paginate = load_module(Path(sys.argv[1])).paginate
    items = list(range(25))

    def all_pages(per_page):
        seen = []
        page = 1
        while True:
            result = paginate(items, page=page, per_page=per_page)
            if not result["items"]:
                break
            seen.extend(result["items"])
            page += 1
            if page > 100:
                break
        return seen

    cases = [
        ("every item appears exactly once (per_page=10)",
         lambda: all_pages(10) == items),
        ("every item appears exactly once (per_page=7)",
         lambda: all_pages(7) == items),
        ("first page is full", lambda: paginate(items, 1, 10)["items"] == list(range(10))),
        ("last page holds the remainder",
         lambda: paginate(items, 3, 10)["items"] == [20, 21, 22, 23, 24]),
        ("metadata is correct",
         lambda: paginate(items, 2, 10)["total_pages"] == 3
         and paginate(items, 2, 10)["total_items"] == 25),
        ("page beyond last is empty",
         lambda: paginate(items, 99, 10)["items"] == []),
        ("empty input paginates cleanly",
         lambda: paginate([], 1, 10)["items"] == []
         and paginate([], 1, 10)["total_pages"] == 0),
        ("single item per page", lambda: all_pages(1) == items),
    ]
    failures = []
    for name, check in cases:
        try:
            ok = bool(check())
        except Exception as error:  # noqa: BLE001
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
