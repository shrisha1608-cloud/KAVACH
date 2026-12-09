"""Tests for Phase 7 & 8: security controls, rate limiting, upload magic-byte checks, OTP cap, and consent audit."""

from __future__ import annotations

import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from kavach import main as main_mod
from kavach.auth import hash_identifier, issue_jwt, request_otp, verify_otp
from kavach.channels.whatsapp import is_fresh_timestamp, verify_meta_signature
from kavach.guardian.store import DEFAULT_GUARDIAN_STORE
from kavach.intake.media import save_temp_media


def test_whatsapp_signature_fails_closed_in_production() -> None:
    assert verify_meta_signature(b"{}", None, app_secret="", environment="development") is True
    assert verify_meta_signature(b"{}", None, app_secret="", environment="production") is False


def test_webhook_timestamp_replay_protection() -> None:
    now = time.time()
    assert is_fresh_timestamp(str(int(now)), now_ts=now) is True
    assert is_fresh_timestamp(str(int(now - 600)), now_ts=now) is False
    assert is_fresh_timestamp("not-a-timestamp", now_ts=now) is False


def test_upload_rejects_disguised_apk_and_path_traversal(tmp_path: Path) -> None:
    fake_apk_as_pdf = b"PK\x03\x04\x14\x00dummyAndroidManifest.xmlclasses.dex"
    with pytest.raises(ValueError, match="APK"):
        save_temp_media(fake_apk_as_pdf, extension=".pdf", base_dir=tmp_path)

    with pytest.raises(ValueError, match="Invalid media extension"):
        save_temp_media(b"hello", extension="../evil.png", base_dir=tmp_path)

    with pytest.raises(ValueError, match="Unsupported media extension"):
        save_temp_media(b"hello", extension=".exe", base_dir=tmp_path)


def test_otp_bruteforce_locks_out_after_five_failed_attempts() -> None:
    phone = "+919888877777"
    request_otp(phone, role="guardian")
    for _ in range(4):
        with pytest.raises(Exception) as exc:
            verify_otp(phone, "000000")
        assert getattr(exc.value, "status_code", None) == 401
    with pytest.raises(Exception) as exc5:
        verify_otp(phone, "000000")
    assert getattr(exc5.value, "status_code", None) == 429


def test_security_headers_and_rate_limiting(monkeypatch: pytest.MonkeyPatch) -> None:
    main_mod.reset_rate_limiter()
    monkeypatch.setattr(main_mod, "RATE_LIMIT_REQUESTS", 3)
    client = TestClient(main_mod.app)

    r1 = client.get("/public/stats")
    assert r1.status_code == 200
    assert r1.headers.get("X-Content-Type-Options") == "nosniff"
    assert r1.headers.get("X-Frame-Options") == "DENY"
    assert r1.headers.get("Referrer-Policy") == "no-referrer"

    assert client.get("/public/stats").status_code == 200
    assert client.get("/public/stats").status_code == 200
    r4 = client.get("/public/stats")
    assert r4.status_code == 429
    assert "Retry-After" in r4.headers
    main_mod.reset_rate_limiter()


def test_simulator_endpoint_blocked_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    main_mod.reset_rate_limiter()
    monkeypatch.setattr(main_mod, "ENVIRONMENT", "production")
    monkeypatch.delenv("KAVACH_ALLOW_SIMULATOR_IN_PROD", raising=False)
    client = TestClient(main_mod.app)
    res = client.post("/sim/message", json={"text": "hello"})
    assert res.status_code == 403
    main_mod.reset_rate_limiter()


def test_guardian_consent_history_and_alert_acknowledgement() -> None:
    main_mod.reset_rate_limiter()
    DEFAULT_GUARDIAN_STORE.clear()
    client = TestClient(main_mod.app)
    protected = "+919777711111"
    guardian = "+919777722222"

    client.post("/sim/message", json={"text": f"GUARDIAN ADD {guardian}", "sender_phone": protected})
    stop_res = client.post(
        "/sim/message",
        json={
            "text": "SEBI registered advisor 5% daily guaranteed profit send to fast@okaxis",
            "sender_phone": protected,
            "reply_lang": "en",
        },
    ).json()
    alert_id = stop_res["guardian_alert_id"]
    assert alert_id is not None

    token = issue_jwt(hash_identifier(guardian), role="guardian")
    headers = {"Authorization": f"Bearer {token}"}

    ack_res = client.post(f"/guardian/alerts/{alert_id}/action", json={"action": "called"}, headers=headers)
    assert ack_res.status_code == 200
    assert ack_res.json()["acknowledged_at"] is not None

    hist = client.get("/guardian/consent-history", headers=headers)
    assert hist.status_code == 200
    assert any(e["action"] == "GUARDIAN_ADD" for e in hist.json()["events"])
    main_mod.reset_rate_limiter()
