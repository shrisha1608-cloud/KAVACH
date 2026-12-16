"""Phase 4 tests: Redis state backend (rate limit, dedup, OTP, revoked JTI), prod fail-loud /ready, compose stack."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml
from fastapi.testclient import TestClient
from kavach import main as main_mod
from kavach.state.redis_store import KavachStateStore, RedisUnavailableError


class _FakeRedis:
    def __init__(self) -> None:
        self.kv: dict[str, Any] = {}

    def ping(self) -> bool:
        return True

    def incr(self, key: str) -> int:
        val = int(self.kv.get(key, 0)) + 1
        self.kv[key] = val
        return val

    def expire(self, _key: str, _ttl: int) -> bool:
        return True

    def set(self, key: str, value: str, *, nx: bool = False, ex: int = 0) -> bool:
        _ = ex
        if nx and key in self.kv:
            return False
        self.kv[key] = value
        return True

    def setex(self, key: str, _ttl: int, value: str) -> bool:
        self.kv[key] = value
        return True

    def get(self, key: str) -> Any:
        return self.kv.get(key)

    def delete(self, key: str) -> int:
        return 1 if self.kv.pop(key, None) is not None else 0

    def exists(self, key: str) -> int:
        return 1 if key in self.kv else 0


def test_redis_state_backend_handles_rate_limit_dedup_otp_and_revoked_jti() -> None:
    fake = _FakeRedis()
    store = KavachStateStore(redis_client=fake)
    assert store.ping_redis() is True

    # Rate limit via Redis INCR
    assert store.allow_request("10.0.0.1", limit=2, window_seconds=60) is True
    assert store.allow_request("10.0.0.1", limit=2, window_seconds=60) is True
    assert store.allow_request("10.0.0.1", limit=2, window_seconds=60) is False

    # Webhook dedup via Redis SET NX
    assert store.is_duplicate_message("wamid.r1") is False
    assert store.is_duplicate_message("wamid.r1") is True

    # OTP store via Redis SETEX/GET/DELETE
    store.set_otp("phash_1", "654321", "guardian", ttl_seconds=300, attempts=0)
    rec = store.get_otp("phash_1")
    assert rec is not None and rec[0] == "654321" and rec[1] == "guardian"
    store.delete_otp("phash_1")
    assert store.get_otp("phash_1") is None

    # Revoked JTIs via Redis SETEX/EXISTS
    assert store.is_jti_revoked("jti_abc") is False
    store.revoke_jti("jti_abc", ttl_seconds=3600)
    assert store.is_jti_revoked("jti_abc") is True


def test_production_fails_loud_without_redis_and_postgres(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("KAVACH_ENV", "production")
    monkeypatch.setenv("KAVACH_REDIS_URL", "")
    monkeypatch.setenv("KAVACH_DATABASE_URL", "sqlite:///tmp/not_postgres.db")

    prod_store = KavachStateStore()
    with pytest.raises(RedisUnavailableError):
        prod_store.allow_request("10.0.0.2", limit=10, window_seconds=60)
    assert prod_store.ping_redis() is False

    # /ready must fail loud with 503 when Postgres or Redis is missing in production
    monkeypatch.setattr(main_mod.DEFAULT_STATE_STORE, "_client", None)
    client = TestClient(main_mod.app)
    resp = client.get("/ready")
    assert resp.status_code == 503
    body = resp.json()
    assert body["ready"] is False
    assert body["checks"]["postgres_required"] is False
    assert body["checks"]["redis"] is False


def test_docker_compose_defines_full_five_service_stack() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    compose = yaml.safe_load((repo_root / "docker-compose.yml").read_text(encoding="utf-8"))
    services = compose.get("services") or {}
    for svc in ("postgres", "redis", "api", "worker", "web"):
        assert svc in services, f"docker-compose.yml missing service: {svc}"
    assert "healthcheck" in services["api"]
    assert "healthcheck" in services["web"]
    assert "postgresql+psycopg" in services["api"]["environment"]["KAVACH_DATABASE_URL"]
