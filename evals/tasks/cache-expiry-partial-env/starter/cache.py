"""In-memory TTL cache with pluggable clock."""

from __future__ import annotations

import time
from typing import Any, Callable

from store import Entry, is_expired, prune_expired


class TTLCache:
    """Key-value cache where each entry expires after ``ttl`` seconds."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._entries: dict[str, Entry] = {}

    def set(self, key: str, value: Any, ttl: float) -> None:
        """Store ``value`` under ``key`` for ``ttl`` seconds.

        Re-setting an existing key replaces both its value and its
        expiration timestamp based on the new ``ttl``. Raises ValueError
        if ``ttl`` is negative.
        """
        if ttl < 0:
            raise ValueError("ttl must be non-negative")
        now = self._clock()
        existing = self._entries.get(key)
        if existing is not None:
            expires_at = existing.expires_at
        else:
            expires_at = now + ttl
        self._entries[key] = Entry(value=value, expires_at=expires_at)

    def get(self, key: str, default: Any = None) -> Any:
        """Return the cached value if present and not expired, else default."""
        entry = self._entries.get(key)
        if entry is None:
            return default
        if is_expired(entry.expires_at, self._clock()):
            del self._entries[key]
            return default
        return entry.value

    def prune(self) -> int:
        """Remove all currently expired entries and return how many were removed."""
        return prune_expired(self._entries, self._clock())
