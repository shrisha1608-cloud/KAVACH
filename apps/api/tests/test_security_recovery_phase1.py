"""Phase 1 security recovery tests: production secrets, bounded uploads/OCR, DNS-rebinding SSRF, webhook bounds."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from kavach import config as cfg
from kavach import main as main_mod
from kavach.checks import network as net_mod
from kavach.state.redis_store import KavachStateStore


# ---------------------------------------------------------------------------
# 1. Docker Compose & production secret fail-closed checks
# ---------------------------------------------------------------------------
def test_validate_production_secret_rejects_missing_short_and_known_defaults() -> None:
    forbidden = [
        "",
        "short-15-chars!",
        "dev-secret",
        "kavach_dev_password",
        "compose-smoke-jwt-secret-change-in-prod",
        "dev-compose-salt-change-in-prod",
        "anything-with-change-in-prod-suffix",
    ]
    for bad in forbidden:
        with pytest.raises(RuntimeError):
            cfg.validate_production_secret("KAVACH_JWT_SECRET", bad, env="production")

    # Strong external production secret passes
    strong = "c9f8b7a6e5d4c3b2a1908f7e6d5c4b3a"
    assert cfg.validate_production_secret("KAVACH_JWT_SECRET", strong, env="production") == strong

    # Development mode allows convenient local secrets
    assert cfg.validate_production_secret("KAVACH_JWT_SECRET", "dev-secret", env="development") == "dev-secret"


def test_docker_compose_has_no_fallback_production_secrets() -> None:
    compose_path = Path(cfg.REPO_ROOT) / "docker-compose.yml"
    text = compose_path.read_text(encoding="utf-8")
    assert "kavach_dev_password" not in text
    assert "change-in-prod" not in text
    assert "${POSTGRES_PASSWORD:?" in text
    assert "${KAVACH_JWT_SECRET:?" in text
    assert "${KAVACH_HASH_SALT:?" in text

    dev_compose_path = Path(cfg.REPO_ROOT) / "docker-compose.dev.yml"
    assert dev_compose_path.exists()
    assert "KAVACH_ENV: development" in dev_compose_path.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# 2. Bounded screenshot upload, Content-Length guard, malformed files & OCR concurrency
# ---------------------------------------------------------------------------
def test_screenshot_upload_rejects_oversized_and_malformed_uploads(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(main_mod, "MAX_UPLOAD_BYTES", 1024)
    client = TestClient(main_mod.app)

    # Oversized upload rejected with 413 via bounded streaming reader
    oversized = b"\x89PNG\r\n\x1a\n" + (b"A" * 2048)
    resp = client.post(
        "/check/screenshot",
        files={"file": ("big.png", oversized, "image/png")},
        data={"locale": "en"},
    )
    assert resp.status_code == 413

    # Disallowed MIME type / APK rejected with 400
    resp_apk = client.post(
        "/check/screenshot",
        files={"file": ("malware.apk", b"PK\x03\x04", "application/vnd.android.package-archive")},
        data={"locale": "en"},
    )
    assert resp_apk.status_code == 400

    # Empty upload rejected with 400
    resp_empty = client.post(
        "/check/screenshot",
        files={"file": ("empty.png", b"", "image/png")},
        data={"locale": "en"},
    )
    assert resp_empty.status_code == 400


def test_screenshot_upload_enforces_ocr_concurrency_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Saturate semaphore with capacity 0 (already acquired)
    sem = asyncio.Semaphore(1)
    asyncio.run(sem.acquire())
    monkeypatch.setattr(main_mod, "_OCR_SEMAPHORE", sem)
    monkeypatch.setattr(main_mod, "OCR_ACQUIRE_TIMEOUT_SECONDS", 0.05)

    client = TestClient(main_mod.app)
    resp = client.post(
        "/check/screenshot",
        files={"file": ("tiny.png", b"\x89PNG\r\n\x1a\n\x00\x00", "image/png")},
        data={"locale": "en"},
    )
    assert resp.status_code == 503
    assert "saturated" in resp.json()["detail"].lower()


# ---------------------------------------------------------------------------
# 3. SSRF DNS-rebinding & IPv4-mapped IPv6 protection
# ---------------------------------------------------------------------------
def test_ssrf_blocks_ipv4_mapped_ipv6_and_pins_single_dns_resolution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # IPv4-mapped IPv6 loopback and cloud metadata must be blocked
    assert net_mod.is_safe_public_url("http://[::ffff:127.0.0.1]/admin") is False
    assert net_mod.is_safe_public_url("http://[::ffff:169.254.169.254]/latest/meta-data/") is False

    # Simulate a DNS-rebinding attacker: 1st resolution returns public IP, 2nd would return 127.0.0.1
    calls = {"count": 0}

    def _rebinding_resolver(host: str, port: int | None) -> list[Any]:
        calls["count"] += 1
        if calls["count"] == 1:
            return [(2, 1, 6, "", ("93.184.216.34", port or 443))]
        return [(2, 1, 6, "", ("127.0.0.1", port or 443))]

    captured: dict[str, Any] = {}

    def _fake_head(url: str, **kwargs: Any) -> httpx.Response:
        captured["url"] = url
        captured["headers"] = kwargs.get("headers")
        captured["extensions"] = kwargs.get("extensions")
        return httpx.Response(301, headers={"Location": "https://93.184.216.34/safe-landing"})

    monkeypatch.setattr(httpx, "head", _fake_head)
    result = net_mod.unshorten_url_http("https://rebind.example/hop", resolve_fn=_rebinding_resolver)

    assert result == "https://93.184.216.34/safe-landing"
    # DNS was resolved ONCE for the origin host; connection pinned to verified IP with Host + SNI
    assert calls["count"] == 1
    assert captured["url"] == "https://93.184.216.34/hop"
    assert captured["headers"] == {"Host": "rebind.example"}
    assert captured["extensions"] == {"sni_hostname": b"rebind.example"}


def test_ssrf_blocks_host_with_mixed_public_and_private_dns_records() -> None:
    def _mixed_resolver(host: str, port: int | None) -> list[Any]:
        return [
            (2, 1, 6, "", ("93.184.216.34", port or 80)),
            (2, 1, 6, "", ("10.0.0.5", port or 80)),
        ]

    assert net_mod.resolve_safe_public_ip("http://dual.example/a", resolve_fn=_mixed_resolver) is None
    assert net_mod.unshorten_url_http("http://dual.example/a", resolve_fn=_mixed_resolver) is None


# ---------------------------------------------------------------------------
# 4. WhatsApp webhook bounded rate limiting and payload size cap
# ---------------------------------------------------------------------------
def test_whatsapp_webhook_enforces_payload_cap_and_bounded_rate_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import kavach.channels.whatsapp as wa_mod

    monkeypatch.setattr(wa_mod, "WHATSAPP_APP_SECRET", "webhook-phase1-secret")
    monkeypatch.setattr(main_mod, "MAX_WEBHOOK_BODY_BYTES", 512)
    monkeypatch.setattr(main_mod, "WEBHOOK_RATE_LIMIT_REQUESTS", 2)
    monkeypatch.setattr(main_mod, "send_whatsapp_text", lambda *_a, **_kw: True)
    monkeypatch.setattr(main_mod, "DEFAULT_STATE_STORE", KavachStateStore())

    client = TestClient(main_mod.app)

    # 1. Oversized webhook payload rejected with 413
    oversized_raw = b"{" + (b" " * 600) + b"}"
    sig_big = "sha256=" + hmac.new(b"webhook-phase1-secret", oversized_raw, hashlib.sha256).hexdigest()
    resp_big = client.post(
        "/webhooks/whatsapp",
        content=oversized_raw,
        headers={"X-Hub-Signature-256": sig_big},
    )
    assert resp_big.status_code == 413

    # 2. Signed webhook succeeds up to bounded limit, then returns 429
    small_payload = json.dumps({"entry": []}).encode("utf-8")
    sig_ok = "sha256=" + hmac.new(b"webhook-phase1-secret", small_payload, hashlib.sha256).hexdigest()
    r1 = client.post("/webhooks/whatsapp", content=small_payload, headers={"X-Hub-Signature-256": sig_ok})
    r2 = client.post("/webhooks/whatsapp", content=small_payload, headers={"X-Hub-Signature-256": sig_ok})
    r3 = client.post("/webhooks/whatsapp", content=small_payload, headers={"X-Hub-Signature-256": sig_ok})
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r3.status_code == 429
