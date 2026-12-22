"""Step 2 TDD test for tools/demo/preflight.py: verifies real config reading, API health check, locales, and git commit."""

from __future__ import annotations

from pathlib import Path

from kavach import config as cfg_mod


def test_preflight_collects_real_runtime_state_from_config_and_repo() -> None:
    from tools.demo.preflight import collect_preflight_state

    root = Path(__file__).resolve().parents[3]
    state = collect_preflight_state(
        repo_root=root,
        api_health_fn=lambda _url: {"ok": True, "status_code": 200, "body": {"status": "ok"}},
    )

    assert state["api_health"]["ok"] is True
    assert state["components"]["rules"]["active"] is True
    assert state["components"]["rules"]["rule_count"] > 0
    assert state["components"]["normalizer"]["active"] is True
    assert state["components"]["ocr_provider"] == cfg_mod.OCR_PROVIDER
    assert state["components"]["asr_provider"] == cfg_mod.ASR_PROVIDER
    assert state["components"]["tts_provider"] == cfg_mod.TTS_PROVIDER
    assert state["components"]["llm"]["provider"] == cfg_mod.LLM_PROVIDER
    assert state["components"]["llm"]["enabled"] is (cfg_mod.LLM_PROVIDER != "fake")
    assert set(["en", "ta", "hi", "te", "ml"]).issubset(set(state["locales_present"]))
    assert isinstance(state["git"]["commit"], str) and len(state["git"]["commit"]) >= 7


def test_preflight_handles_unreachable_api_gracefully() -> None:
    from tools.demo.preflight import collect_preflight_state

    root = Path(__file__).resolve().parents[3]
    state = collect_preflight_state(
        repo_root=root,
        api_health_fn=lambda _url: {"ok": False, "status_code": None, "error": "Connection refused"},
    )
    assert state["api_health"]["ok"] is False
    assert "Connection refused" in str(state["api_health"]["error"])
