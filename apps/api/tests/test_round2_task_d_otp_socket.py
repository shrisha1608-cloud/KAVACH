"""Round 2 Task D TDD tests: real local TCP socket OTP gateway + per-phone/per-IP rate limits + verify lockout."""

from __future__ import annotations

import logging

import pytest
from fastapi import HTTPException
from kavach import auth as auth_mod
from kavach.state.redis_store import KavachStateStore

from tools.mock_otp_sender.server import MockOtpGatewayServer


def test_task_d_real_http_socket_otp_success_5xx_timeout_and_no_log_leak(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    store = KavachStateStore()
    with MockOtpGatewayServer() as srv:
        monkeypatch.setattr(auth_mod, "ENVIRONMENT", "production")
        monkeypatch.setattr(auth_mod, "OTP_SENDER_URL", srv.url)
        monkeypatch.setattr(auth_mod, "OTP_SENDER_CONFIGURED", True)
        monkeypatch.setattr(auth_mod, "DEFAULT_STATE_STORE", store)
        monkeypatch.setattr(auth_mod, "_OTP_HTTP_TRANSPORT", None)
        monkeypatch.setattr(auth_mod, "OTP_HTTP_TIMEOUT_SECONDS", 0.25)

        # 1. Real TCP socket 200 OK
        srv.mode = "ok"
        with caplog.at_level(logging.INFO, logger="kavach.auth"):
            res = auth_mod.request_otp("9876543220", client_ip="203.0.113.10")
        assert res["status"] == "sent"
        assert len(srv.received) == 1
        sent_otp = str(srv.received[0]["body"]["otp"])
        assert len(sent_otp) == 6 and sent_otp.isdigit()
        assert sent_otp not in caplog.text
        verified = auth_mod.verify_otp("9876543220", sent_otp)
        assert verified["token_type"] == "bearer"

        # 2. Real TCP socket 503 failure -> raises 502, no usable OTP stored
        srv.mode = "error_503"
        with pytest.raises(HTTPException) as exc_5xx:
            auth_mod.request_otp("9876543221", client_ip="203.0.113.11")
        assert exc_5xx.value.status_code == 502
        assert store.get_otp(auth_mod.hash_identifier("9876543221")) is None

        # 3. Real TCP socket timeout -> raises 504, no usable OTP stored
        srv.mode = "timeout"
        srv.timeout_delay_seconds = 0.5
        with pytest.raises(HTTPException) as exc_to:
            auth_mod.request_otp("9876543222", client_ip="203.0.113.12")
        assert exc_to.value.status_code == 504
        assert store.get_otp(auth_mod.hash_identifier("9876543222")) is None


def test_task_d_otp_per_phone_and_per_ip_rate_limits_and_verify_lockout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = KavachStateStore()
    monkeypatch.setattr(auth_mod, "ENVIRONMENT", "development")
    monkeypatch.setattr(auth_mod, "DEV_OTP_CODE", "123456")
    monkeypatch.setattr(auth_mod, "DEFAULT_STATE_STORE", store)
    monkeypatch.setattr(auth_mod, "OTP_PHONE_RATE_LIMIT", 2)
    monkeypatch.setattr(auth_mod, "OTP_IP_RATE_LIMIT", 3)

    # Per-phone limit: 2 allowed, 3rd returns 429
    assert auth_mod.request_otp("+919800000301", client_ip="198.51.100.1")["status"] == "sent"
    assert auth_mod.request_otp("+919800000301", client_ip="198.51.100.2")["status"] == "sent"
    with pytest.raises(HTTPException) as exc_phone:
        auth_mod.request_otp("+919800000301", client_ip="198.51.100.3")
    assert exc_phone.value.status_code == 429

    # Per-IP limit: 3 allowed across different phones, 4th from same IP returns 429
    assert auth_mod.request_otp("+919800000302", client_ip="198.51.100.9")["status"] == "sent"
    assert auth_mod.request_otp("+919800000303", client_ip="198.51.100.9")["status"] == "sent"
    assert auth_mod.request_otp("+919800000304", client_ip="198.51.100.9")["status"] == "sent"
    with pytest.raises(HTTPException) as exc_ip:
        auth_mod.request_otp("+919800000305", client_ip="198.51.100.9")
    assert exc_ip.value.status_code == 429

    # Max-attempts lockout on verify_otp: 5 wrong codes -> 429 lockout & OTP deleted
    for _ in range(4):
        with pytest.raises(HTTPException) as exc_bad:
            auth_mod.verify_otp("+919800000302", "000000")
        assert exc_bad.value.status_code == 401
    with pytest.raises(HTTPException) as exc_lock:
        auth_mod.verify_otp("+919800000302", "000000")
    assert exc_lock.value.status_code == 429
    assert store.get_otp(auth_mod.hash_identifier("+919800000302")) is None
