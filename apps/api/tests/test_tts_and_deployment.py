"""Tests for IndicF5 TTS provider, /ready probe, X-Request-ID tracing, and WhatsApp outbound sender."""

from __future__ import annotations

import base64
from typing import Any

import pytest
from fastapi.testclient import TestClient
from kavach import main as main_mod
from kavach.channels import whatsapp as wa_mod
from kavach.speech import tts as tts_mod


def test_tts_fake_and_indicf5_fallback_and_success(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_res = tts_mod.synthesize_speech("நிறுத்துங்கள்", lang="ta", provider="fake")
    assert fake_res.status == "generated"
    assert fake_res.audio_base64 is not None
    assert fake_res.voice_quality_validated is False

    # Unconfigured IndicF5 falls back cleanly without crashing
    unconf = tts_mod.synthesize_speech("நிறுத்துங்கள்", lang="ta", provider="indicf5", endpoint_url="")
    assert unconf.status == "fallback"
    assert unconf.fallback_used is True
    assert unconf.audio_base64 is None

    # Mocked IndicF5 WAV response
    monkeypatch.setattr(tts_mod.IndicF5Speaker, "speak", lambda self, _t, _l: b"RIFF_WAV_BYTES")
    ok = tts_mod.synthesize_speech("நிறுத்துங்கள்", lang="ta", provider="indicf5", endpoint_url="http://indicf5.local")
    assert ok.status == "generated"
    assert ok.mime_type == "audio/wav"
    assert base64.b64decode(ok.audio_base64 or "") == b"RIFF_WAV_BYTES"


def test_ready_probe_request_id_and_tts_endpoint() -> None:
    main_mod.reset_rate_limiter()
    client = TestClient(main_mod.app)

    r = client.get("/ready", headers={"X-Request-ID": "req_trace_test"})
    assert r.status_code == 200
    assert r.headers.get("X-Request-ID") == "req_trace_test"
    body = r.json()
    assert body["ready"] is True
    assert body["checks"]["registry_access"] is True
    assert body["checks"]["database"] is True

    tts_resp = client.post("/tts/speak", json={"text": "Pause before paying.", "lang": "en", "provider": "fake"})
    assert tts_resp.status_code == 200
    assert tts_resp.json()["status"] == "generated"
    main_mod.reset_rate_limiter()


def test_whatsapp_outbound_sender_dry_run_and_mocked_send(monkeypatch: pytest.MonkeyPatch) -> None:
    dry = wa_mod.send_whatsapp_text("+919000000001", "Verdict: STOP", access_token="", phone_number_id="")
    assert dry["status"] == "dry_run"
    assert dry["sent"] is False

    class _DummyResp:
        def __enter__(self) -> _DummyResp:
            return self

        def __exit__(self, *_a: Any) -> None:
            return None

        def read(self) -> bytes:
            return b'{"messages":[{"id":"wamid.out123"}]}'

    monkeypatch.setattr(wa_mod.urllib.request, "urlopen", lambda *_a, **_k: _DummyResp())
    sent = wa_mod.send_whatsapp_text(
        "+919000000001", "Verdict: STOP", access_token="tok_test", phone_number_id="12345"
    )
    assert sent["status"] == "sent"
    assert sent["sent"] is True
