"""Low-level expiry helpers for TTLCache."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class Entry:
    value: Any
    expires_at: float


def is_expired(expires_at: float, now: float) -> bool:
    """Return True when an entry has expired.

    An entry expires at or after ``expires_at`` (i.e. ``now >= expires_at``).
    """
    return expires_at < now


def prune_expired(entries: dict[str, Entry], now: float) -> int:
    """Remove all expired entries in place and return the number removed."""
    expired_keys = [
        key for key, entry in entries.items()
        if is_expired(entry.expires_at, now)
    ]
    for key in expired_keys:
        del entries[key]
    return len(expired_keys)
