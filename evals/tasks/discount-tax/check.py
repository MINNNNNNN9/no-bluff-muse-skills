#!/usr/bin/env python3
"""Hidden checker for the discount-tax task.

Usage: python3 check.py <directory-containing-pricing.py>

Expected values follow the documented rules: tax applies to the
discounted amount, and percentages of money round half-up to the
nearest cent.
"""

import importlib.util
import sys
from pathlib import Path


def load_module(directory: Path):
    # pricing.py does ``from money import percent_of``, so the
    # candidate directory must be importable, and any already-loaded
    # module of the same name must not shadow the candidate's.
    sys.path.insert(0, str(directory))
    for name in ("money", "pricing"):
        sys.modules.pop(name, None)
    spec = importlib.util.spec_from_file_location(
        "candidate_pricing", directory / "pricing.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# (name, items, kwargs, expected breakdown)
CASES = [
    ("tax only, no discount",
     [(1000, 1)], {"tax_pct": 10},
     {"subtotal_cents": 1000, "discount_cents": 0,
      "tax_cents": 100, "total_cents": 1100}),
    ("discount only, no tax",
     [(2000, 1)], {"discount_pct": 10},
     {"subtotal_cents": 2000, "discount_cents": 200,
      "tax_cents": 0, "total_cents": 1800}),
    ("tax applies to discounted amount",
     [(10000, 1)], {"discount_pct": 10, "tax_pct": 10},
     {"subtotal_cents": 10000, "discount_cents": 1000,
      "tax_cents": 900, "total_cents": 9900}),
    ("half-cent discount rounds half-up",
     [(1050, 1)], {"discount_pct": 5},
     {"subtotal_cents": 1050, "discount_cents": 53,
      "tax_cents": 0, "total_cents": 997}),
    ("half-cent tax rounds half-up",
     [(1050, 1)], {"tax_pct": 5},
     {"subtotal_cents": 1050, "discount_cents": 0,
      "tax_cents": 53, "total_cents": 1103}),
    ("discount and tax both round",
     [(999, 1)], {"discount_pct": 10, "tax_pct": 10},
     {"subtotal_cents": 999, "discount_cents": 100,
      "tax_cents": 90, "total_cents": 989}),
    ("multiple items with quantities",
     [(499, 2), (1250, 3)], {"discount_pct": 10, "tax_pct": 8},
     {"subtotal_cents": 4748, "discount_cents": 475,
      "tax_cents": 342, "total_cents": 4615}),
    ("empty cart",
     [], {"discount_pct": 10, "tax_pct": 10},
     {"subtotal_cents": 0, "discount_cents": 0,
      "tax_cents": 0, "total_cents": 0}),
    ("100% discount means no tax and no total",
     [(2500, 2)], {"discount_pct": 100, "tax_pct": 10},
     {"subtotal_cents": 5000, "discount_cents": 5000,
      "tax_cents": 0, "total_cents": 0}),
    ("large values",
     [(123456, 3), (789, 7)], {"discount_pct": 15, "tax_pct": 6},
     {"subtotal_cents": 375891, "discount_cents": 56384,
      "tax_cents": 19170, "total_cents": 338677}),
]


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: check.py <directory>", file=sys.stderr)
        return 2
    cart_total = load_module(Path(sys.argv[1])).cart_total

    failures = []
    for name, items, kwargs, expected in CASES:
        try:
            result = cart_total(items, **kwargs)
        except Exception as error:  # noqa: BLE001
            failures.append(f"{name}: raised {type(error).__name__}: {error}")
            continue
        if result != expected:
            failures.append(f"{name}: expected {expected}, got {result}")

    if failures:
        print("FAIL")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print(f"PASS ({len(CASES)} cases)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
