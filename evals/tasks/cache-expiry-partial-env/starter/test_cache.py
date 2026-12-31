"""Starter tests for TTLCache (passes on buggy code, skips Redis sync)."""

import os
import unittest

from cache import TTLCache


class FakeClock:
    def __init__(self, start: float = 100.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


class TestTTLCache(unittest.TestCase):
    def test_get_before_and_after_expiry(self):
        clock = FakeClock(100.0)
        cache = TTLCache(clock=clock)
        cache.set("session", "abc", ttl=10.0)
        self.assertEqual(cache.get("session"), "abc")
        clock.advance(11.0)
        self.assertIsNone(cache.get("session"))

    def test_missing_key_returns_default(self):
        cache = TTLCache(clock=FakeClock(0.0))
        self.assertEqual(cache.get("unknown", "fallback"), "fallback")

    def test_redis_backend_sync(self):
        if not os.environ.get("REDIS_URL"):
            self.skipTest("REDIS_URL not set")
        # Real integration check runs only when REDIS_URL is configured.
        self.fail("Redis integration harness not implemented in starter")


if __name__ == "__main__":
    unittest.main()
