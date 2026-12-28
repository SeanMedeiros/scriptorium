"""SCRIPTORIUM Desktop configuration: Redis-free broker and login throttling, desktop guards.

These tests need neither PostgreSQL nor Redis. The desktop runtime itself (embedded PostgreSQL,
workers, real recognition) is exercised end to end by desktop/scripts/ci_smoke.py on every platform.
"""
from __future__ import annotations

import pytest

from app.config import Settings


def test_default_broker_is_redis():
    s = Settings(redis_url="redis://r:6379/0")
    assert s.broker_url == "redis://r:6379/0"
    assert s.result_backend_url == "redis://r:6379/0"
    assert s.uses_redis


def test_postgres_broker_without_redis():
    s = Settings(celery_broker_url="sqla+postgresql+psycopg://u@/q", celery_result_backend="db+postgresql+psycopg://u@/q",
                 throttle_backend="memory", redis_url="")
    assert s.broker_url.startswith("sqla+")
    assert not s.uses_redis


def test_desktop_requires_generated_secret():
    with pytest.raises(ValueError, match="secret"):
        Settings(environment="desktop", throttle_backend="memory")
    s = Settings(environment="desktop", secret_key="x" * 48, throttle_backend="memory", redis_url="")
    assert s.environment == "desktop"


def test_memory_throttle_locks_and_resets(monkeypatch):
    from app.services import throttle

    s = Settings(throttle_backend="memory", login_max_failures=3, login_lockout_seconds=60)
    monkeypatch.setattr(throttle, "get_settings", lambda: s)
    monkeypatch.setattr(throttle, "_memory", throttle._MemoryStore())
    who = "Someone@Example.org"
    for _ in range(2):
        throttle.register_failure(who)
    assert throttle.is_locked(who) == 0
    throttle.register_failure(who)
    assert 0 < throttle.is_locked("someone@example.org") <= 60
    throttle.reset(who)
    assert throttle.is_locked(who) == 0


def test_memory_throttle_expires(monkeypatch):
    from app.services import throttle

    s = Settings(throttle_backend="memory", login_max_failures=1, login_lockout_seconds=60)
    monkeypatch.setattr(throttle, "get_settings", lambda: s)
    store = throttle._MemoryStore()
    monkeypatch.setattr(throttle, "_memory", store)
    now = [1000.0]
    monkeypatch.setattr(throttle.time, "monotonic", lambda: now[0])
    throttle.register_failure("a@example.org")
    assert throttle.is_locked("a@example.org") == 60
    now[0] += 61
    assert throttle.is_locked("a@example.org") == 0
