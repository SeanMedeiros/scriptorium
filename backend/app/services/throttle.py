"""Login throttling.

Backed by Redis (shared across API replicas) or, for single-process installations such as
SCRIPTORIUM Desktop, by an in-process store (``SCRIPTORIUM_THROTTLE_BACKEND=memory``).
"""
from __future__ import annotations

import threading
import time
from functools import lru_cache

import redis

from app.config import get_settings


@lru_cache
def get_redis() -> redis.Redis:
    return redis.Redis.from_url(get_settings().redis_url, decode_responses=True)


def _key(identity: str) -> str:
    return f"scriptorium:login_fail:{identity.lower()}"


class _MemoryStore:
    """Failure counters with expiry, for a single API process."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._data: dict[str, tuple[int, float]] = {}

    def _get(self, key: str) -> tuple[int, float] | None:
        item = self._data.get(key)
        if item and item[1] <= time.monotonic():
            del self._data[key]
            return None
        return item

    def fails(self, key: str) -> tuple[int, int]:
        with self._lock:
            item = self._get(key)
            if not item:
                return 0, 0
            return item[0], max(int(item[1] - time.monotonic()), 1)

    def incr(self, key: str, ttl: int) -> None:
        with self._lock:
            item = self._get(key)
            self._data[key] = ((item[0] if item else 0) + 1, time.monotonic() + ttl)

    def delete(self, key: str) -> None:
        with self._lock:
            self._data.pop(key, None)


_memory = _MemoryStore()


def _use_memory() -> bool:
    return get_settings().throttle_backend == "memory"


def is_locked(identity: str) -> int:
    """Return remaining lockout seconds (0 if not locked)."""
    s = get_settings()
    if _use_memory():
        fails, ttl = _memory.fails(_key(identity))
        return ttl if fails >= s.login_max_failures else 0
    r = get_redis()
    fails = int(r.get(_key(identity)) or 0)
    if fails >= s.login_max_failures:
        return max(int(r.ttl(_key(identity))), 1)
    return 0


def register_failure(identity: str) -> None:
    s = get_settings()
    if _use_memory():
        _memory.incr(_key(identity), s.login_lockout_seconds)
        return
    r = get_redis()
    pipe = r.pipeline()
    pipe.incr(_key(identity))
    pipe.expire(_key(identity), s.login_lockout_seconds)
    pipe.execute()


def reset(identity: str) -> None:
    if _use_memory():
        _memory.delete(_key(identity))
        return
    get_redis().delete(_key(identity))
