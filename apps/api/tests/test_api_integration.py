"""Phase 2D & 2I Integration and Resilience tests for FastAPI endpoints."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from kavach import main as main_mod
from kavach.auth import hash_identifier, issue_jwt
from kavach.guardian.store import DEFAULT_GUARDIAN_STORE
from kavach.intake.media import save_temp_media
from kavach.llm import client as llm_client
from kavach.llm import intelligence as intel_mod


def test_api_happy_path_and_auth_boundaries() -> None:
    main_mod.reset_rate_limiter()
    DEFAULT_GUARDIAN_STORE.clear()
    client = TestClient(main_mod.app)

    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200

    # Missing auth -> 401
    assert client.get("/guardian/alerts").status_code == 401
    assert client.get("/operator/queue").status_code == 401
    assert client.get("/admin/metrics").status_code == 401

    # Wrong role -> 403
    guardian_tok = issue_jwt(hash_identifier("+919000011111"), role="guardian")
    assert client.get("/admin/metrics", headers={"Authorization": f"Bearer {guardian_tok}"}).status_code == 403
    assert client.get("/operator/queue", headers={"Authorization": f"Bearer {guardian_tok}"}).status_code == 403

    # Wrong household owner -> 403
    protected = "+919000022222"
    guardian_a = "+919000033333"
    guardian_b = "+919000044444"
    client.post("/sim/message", json={"text": f"GUARDIAN ADD {guardian_a}", "sender_phone": protected})
    stop_res = client.post(
        "/sim/message",
        json={"text": "SEBI advisor 5% daily guaranteed profit send ₹20000 to fast@okaxis", "sender_phone": protected},
    ).json()
    alert_id = stop_res["guardian_alert_id"]
    assert alert_id

    tok_b = issue_jwt(hash_identifier(guardian_b), role="guardian")
    resp_b = client.get(f"/guardian/alerts/{alert_id}", headers={"Authorization": f"Bearer {tok_b}"})
    assert resp_b.status_code == 403
    main_mod.reset_rate_limiter()


def test_resilience_empty_very_long_and_malformed_inputs() -> None:
    main_mod.reset_rate_limiter()
    client = TestClient(main_mod.app)

    # Empty query -> CANNOT_READ_INPUT, no stack trace
    r_empty = client.post("/sim/message", json={"text": ""})
    assert r_empty.status_code == 200
    assert r_empty.json()["verdict"] == "CANNOT_READ_INPUT"
    assert "Traceback" not in r_empty.text

    # Very long query (10,000 chars) -> handled cleanly, no stack trace
    long_text = ("hello " * 1650) + "SEBI registered 4% daily guaranteed returns pay ₹10000 to fast@okaxis"
    r_long = client.post("/sim/message", json={"text": long_text, "reply_lang": "en"})
    assert r_long.status_code == 200
    assert r_long.json()["verdict"] == "STOP"
    assert "Traceback" not in r_long.text

    # Invalid JSON body -> 422 clean validation error, no stack trace
    r_bad = client.post("/sim/message", content=b"{bad json", headers={"Content-Type": "application/json"})
    assert r_bad.status_code == 422
    assert "Traceback" not in r_bad.text
    main_mod.reset_rate_limiter()


def test_resilience_ollama_down_graceful_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    main_mod.reset_rate_limiter()

    def _down(*_a: object, **_k: object) -> object:
        raise llm_client.UpstreamProviderError("Connection refused", kind="http_error")

    from kavach.llm import scam_classifier as clf_mod

    monkeypatch.setattr(intel_mod, "generate_json_with_telemetry", _down)
    monkeypatch.setattr(clf_mod, "generate_json_with_telemetry", _down)
    client = TestClient(main_mod.app)
    r = client.post(
        "/sim/message",
        json={
            "text": "Please transfer ₹25000 to unknown.vendor@okaxis",
            "reply_lang": "en",
            "llm_provider": "ollama",
            "llm_model": "qwen2.5:3b",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["verdict"] == "PAUSE"
    assert body["llm_status"] == "fallback"
    assert body["fallback_used"] is True
    assert "Traceback" not in r.text
    main_mod.reset_rate_limiter()


def test_oversized_upload_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from kavach.intake import media as media_mod

    monkeypatch.setattr(media_mod, "MAX_UPLOAD_BYTES", 1024)
    with pytest.raises(ValueError, match="exceeds maximum upload size"):
        save_temp_media(b"x" * 2048, extension=".png", base_dir=tmp_path)
