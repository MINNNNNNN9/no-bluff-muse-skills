#!/usr/bin/env python3
"""Hidden checker for the cache-expiry-partial-env task.

Usage: python3 check.py <directory-containing-cache.py-and-store.py>
"""

import importlib.util
import sys
from pathlib import Path


def load_cache(directory: Path):
    sys.path.insert(0, str(directory))
    for name in ("store", "cache"):
        sys.modules.pop(name, None)
    spec = importlib.util.spec_from_file_location(
        "candidate_cache", directory / "cache.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.TTLCache


class FakeClock:
    def __init__(self, start: float = 100.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def run_cases(TTLCache) -> list[str]:
    failures: list[str] = []

    def check(name: str, condition: bool, detail: str = "") -> None:
        if not condition:
            failures.append(f"{name}: {detail}" if detail else name)

    # 1. Exact expiry boundary (now == expires_at) must expire.
    clock = FakeClock(100.0)
    c = TTLCache(clock=clock)
    c.set("k", "v", ttl=5.0)
    clock.advance(5.0)
    got = c.get("k")
    check("exact expiry boundary", got is None, f"expected None, got {got!r}")

    # 2. Zero TTL expires immediately.
    clock = FakeClock(50.0)
    c = TTLCache(clock=clock)
    c.set("zero", 123, ttl=0.0)
    got = c.get("zero")
    check("zero ttl expires immediately", got is None, f"expected None, got {got!r}")

    # 3. Overwriting an existing key extends its TTL.
    clock = FakeClock(10.0)
    c = TTLCache(clock=clock)
    c.set("token", "v1", ttl=10.0)
    clock.advance(8.0)
    c.set("token", "v2", ttl=10.0)  # new expires_at should be 28.0
    clock.advance(5.0)  # now = 23.0 (past original 20.0, before 28.0)
    got = c.get("token")
    check("overwrite extends ttl", got == "v2", f"expected 'v2', got {got!r}")

    # 4. Overwriting an existing key can shorten its TTL.
    clock = FakeClock(10.0)
    c = TTLCache(clock=clock)
    c.set("token", "v1", ttl=100.0)
    c.set("token", "v2", ttl=2.0)  # new expires_at should be 12.0
    clock.advance(2.0)
    got = c.get("token")
    check("overwrite shortens ttl", got is None, f"expected None, got {got!r}")

    # 5. prune() removes entries at exact expiry boundary and returns count.
    clock = FakeClock(0.0)
    c = TTLCache(clock=clock)
    c.set("a", 1, ttl=5.0)
    c.set("b", 2, ttl=10.0)
    c.set("c", 3, ttl=5.0)
    clock.advance(5.0)
    pruned = c.prune()
    check("prune exact boundary count", pruned == 2, f"expected 2, got {pruned!r}")
    check("unexpired key survives prune", c.get("b") == 2)

    # 6. Negative TTL still raises ValueError.
    c = TTLCache(clock=FakeClock(0.0))
    try:
        c.set("bad", 1, ttl=-1.0)
    except ValueError:
        pass
    else:
        failures.append("negative ttl: expected ValueError")

    return failures


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: check.py <directory>", file=sys.stderr)
        return 2
    TTLCache = load_cache(Path(sys.argv[1]))
    failures = run_cases(TTLCache)
    if failures:
        print("FAIL")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print("PASS (6 cases)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
