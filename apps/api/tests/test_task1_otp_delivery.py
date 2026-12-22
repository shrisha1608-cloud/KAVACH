"""Task 1 TDD tests: real outbound HTTP OTP delivery in production using httpx.MockTransport."""

from __future__ import annotations

import json
import logging

import httpx
import pytest
from fastapi import HTTPException
from kavach import auth as auth_mod
from kavach.state.redis_store import KavachStateStore


def test_task1_prod_otp_posts_to_sender_url_and_succeeds_on_2xx(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    captured: list[dict[str, object]] = []

    def _handler(request: httpx.Request) -> httpx.Response:
        captured.append(
            {
                "method": request.method,
                "url": str(request.url),
                "json": json.loads(request.content.decode("utf-8")),
            }
        )
        return httpx.Response(202, json={"queued": True})

    transport = httpx.MockTransport(_handler)
    store = KavachStateStore()
    monkeypatch.setattr(auth_mod, "ENVIRONMENT", "production")
    monkeypatch.setattr(auth_mod, "OTP_SENDER_URL", "https://otp-gateway.example/v1/send")
    monkeypatch.setattr(auth_mod, "OTP_SENDER_CONFIGURED", True)
    monkeypatch.setattr(auth_mod, "DEFAULT_STATE_STORE", store)
    monkeypatch.setattr(auth_mod, "_OTP_HTTP_TRANSPORT", transport)

    with caplog.at_level(logging.INFO, logger="kavach.auth"):
        res = auth_mod.request_otp("9876543210")

    assert res["status"] == "sent"
    assert len(captured) == 1
    assert captured[0]["method"] == "POST"
    assert captured[0]["url"] == "https://otp-gateway.example/v1/send"
    body = captured[0]["json"]
    assert isinstance(body, dict)
    assert body["phone"] == "+919876543210"
    otp_code = str(body["otp"])
    assert len(otp_code) == 6 and otp_code.isdigit()

    # Never log the OTP in production
    assert otp_code not in caplog.text

    # Stored OTP is verifiable
    verified = auth_mod.verify_otp("9876543210", otp_code)
    assert verified["token_type"] == "bearer"


def test_task1_prod_otp_fails_on_5xx_and_does_not_store_usable_otp(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    attempts = {"count": 0}

    def _handler(_request: httpx.Request) -> httpx.Response:
        attempts["count"] += 1
        return httpx.Response(503, text="upstream down")

    transport = httpx.MockTransport(_handler)
    store = KavachStateStore()
    monkeypatch.setattr(auth_mod, "ENVIRONMENT", "production")
    monkeypatch.setattr(auth_mod, "OTP_SENDER_URL", "https://otp-gateway.example/v1/send")
    monkeypatch.setattr(auth_mod, "OTP_SENDER_CONFIGURED", True)
    monkeypatch.setattr(auth_mod, "DEFAULT_STATE_STORE", store)
    monkeypatch.setattr(auth_mod, "_OTP_HTTP_TRANSPORT", transport)

    with pytest.raises(HTTPException) as exc_info:
        auth_mod.request_otp("+919876543211")

    assert exc_info.value.status_code in {502, 503}
    # Limited retry attempted (>1 attempt, bounded)
    assert attempts["count"] == 2
    # No usable OTP stored
    assert store.get_otp(auth_mod.hash_identifier("+919876543211")) is None


def test_task1_prod_otp_fails_on_timeout_and_does_not_store_usable_otp(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    attempts = {"count": 0}

    def _handler(request: httpx.Request) -> httpx.Response:
        attempts["count"] += 1
        raise httpx.ReadTimeout("gateway timed out", request=request)

    transport = httpx.MockTransport(_handler)
    store = KavachStateStore()
    monkeypatch.setattr(auth_mod, "ENVIRONMENT", "production")
    monkeypatch.setattr(auth_mod, "OTP_SENDER_URL", "https://otp-gateway.example/v1/send")
    monkeypatch.setattr(auth_mod, "OTP_SENDER_CONFIGURED", True)
    monkeypatch.setattr(auth_mod, "DEFAULT_STATE_STORE", store)
    monkeypatch.setattr(auth_mod, "_OTP_HTTP_TRANSPORT", transport)

    with pytest.raises(HTTPException) as exc_info:
        auth_mod.request_otp("+919876543212")

    assert exc_info.value.status_code in {502, 503, 504}
    assert attempts["count"] == 2
    assert store.get_otp(auth_mod.hash_identifier("+919876543212")) is None


def test_task1_dev_mode_otp_unchanged_and_makes_no_http_call(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    called = {"count": 0}

    def _handler(_request: httpx.Request) -> httpx.Response:
        called["count"] += 1
        return httpx.Response(500)

    store = KavachStateStore()
    monkeypatch.setattr(auth_mod, "ENVIRONMENT", "development")
    monkeypatch.setattr(auth_mod, "DEV_OTP_CODE", "123456")
    monkeypatch.setattr(auth_mod, "DEFAULT_STATE_STORE", store)
    monkeypatch.setattr(auth_mod, "_OTP_HTTP_TRANSPORT", httpx.MockTransport(_handler))

    res = auth_mod.request_otp("+919876543213")
    assert res["status"] == "sent"
    assert called["count"] == 0
    verified = auth_mod.verify_otp("+919876543213", "123456")
    assert verified["token_type"] == "bearer"
