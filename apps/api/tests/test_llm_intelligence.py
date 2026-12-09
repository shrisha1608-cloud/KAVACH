"""Tests for LLM Intelligence Engine, span grounding, 9-stage trace, comparison, and SSE streaming."""

from __future__ import annotations

import json
from typing import Any

import pytest
from fastapi.testclient import TestClient
from kavach import main as main_mod
from kavach.channels.simulator import run_check_pipeline
from kavach.llm import client as llm_client
from kavach.llm import intelligence as intel_mod


def test_intelligence_fake_mode_reports_not_executed() -> None:
    out = intel_mod.analyze_message_with_llm("Send ₹5000 to scam@okaxis", provider="fake")
    assert out.invoked is False
    assert out.status == "not_executed"
    assert out.data is None
    assert out.telemetry["invoked"] is False


def test_intelligence_grounds_real_spans_and_rejects_fabricated_spans(monkeypatch: pytest.MonkeyPatch) -> None:
    sample_json = json.dumps(
        {
            "context_summary": {
                "message_summary": "Sender promises 3% daily returns and asks for UPI payment.",
                "requested_user_action": "Transfer ₹25000 to trade.profit@okaxis",
                "money_or_sensitive_info_requested": True,
                "urgency_or_pressure_tactics": ["today"],
                "authority_impersonation_detected": True,
                "investment_persuasion_detected": True,
                "language_detected": "en",
            },
            "extracted_claims": [
                {
                    "claim_text": "Guaranteed 3% daily return",
                    "category": "promised_return",
                    "evidence_span": "3% daily returns",
                },
                {
                    "claim_text": "Hallucinated span",
                    "category": "regulatory_claim",
                    "evidence_span": "RBI certificate #999999",
                },
            ],
            "scam_hypotheses": [
                {
                    "pattern": "investment_manipulation",
                    "observed_evidence": ["3% daily returns", "trade.profit@okaxis"],
                    "model_hypothesis": "Unrealistic daily return claim paired with personal PSP UPI handle.",
                    "confidence": 0.92,
                }
            ],
            "sender_intent": {
                "primary_intent": "persuade_investment",
                "secondary_intents": ["obtain_payment"],
                "confidence": 0.91,
            },
            "uncertainty": {
                "missing_information": ["SEBI registration verification"],
                "ambiguous_claims": [],
                "conflicting_signals": [],
                "requires_external_verification": ["SEBI Check"],
                "cannot_reliably_infer": False,
                "reason": "",
            },
        }
    )

    monkeypatch.setattr(
        intel_mod,
        "generate_json_with_telemetry",
        lambda *_a, **_k: llm_client.LLMCallResult(
            text=sample_json,
            provider="ollama",
            model="qwen2.5:3b",
            invoked=True,
            json_valid=True,
            latency_ms=420.5,
            prompt_tokens=210,
            completion_tokens=150,
            retries=0,
            trace_id="trc_test1234",
        ),
    )

    msg = "SEBI-registered advisor, 3% daily returns, pay ₹25000 today to trade.profit@okaxis"
    out = intel_mod.analyze_message_with_llm(msg, provider="ollama", model="qwen2.5:3b")
    assert out.status == "executed"
    assert out.invoked is True
    assert out.data is not None
    claims = out.data["extracted_claims"]
    assert claims[0]["span_found"] is True
    assert claims[0]["evidence_span"] == "3% daily returns"
    assert claims[1]["span_found"] is False
    assert claims[1]["evidence_span"] is None
    assert out.telemetry["prompt_tokens"] == 210
    assert out.telemetry["completion_tokens"] == 150


def test_intelligence_timeout_degrades_honestly_to_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fail(*_a: Any, **_k: Any) -> Any:
        raise llm_client.UpstreamProviderError("timed out", kind="timeout")

    monkeypatch.setattr(intel_mod, "generate_json_with_telemetry", _fail)
    out = intel_mod.analyze_message_with_llm("Pay ₹1000 to abc@okaxis", provider="ollama")
    assert out.status == "fallback"
    assert out.data is None
    assert out.telemetry["fallback_used"] is True
    assert out.error and "timeout" in out.error


def test_intelligence_coerces_null_optional_fields_from_small_models(monkeypatch: pytest.MonkeyPatch) -> None:
    null_heavy_json = json.dumps(
        {
            "context_summary": {
                "message_summary": "Family dinner reminder.",
                "requested_user_action": None,
                "money_or_sensitive_info_requested": False,
                "urgency_or_pressure_tactics": None,
            },
            "extracted_claims": [],
            "scam_hypotheses": [{"pattern": "none", "observed_evidence": None, "model_hypothesis": None, "confidence": 0.0}],
            "sender_intent": {"primary_intent": "informational", "secondary_intents": None, "confidence": 0.9},
            "uncertainty": {
                "missing_information": None,
                "ambiguous_claims": None,
                "conflicting_signals": None,
                "requires_external_verification": None,
                "cannot_reliably_infer": False,
                "reason": None,
            },
        }
    )
    monkeypatch.setattr(
        intel_mod,
        "generate_json_with_telemetry",
        lambda *_a, **_k: llm_client.LLMCallResult(
            text=null_heavy_json,
            provider="ollama",
            model="qwen2.5:3b",
            invoked=True,
            json_valid=True,
            latency_ms=100.0,
        ),
    )
    out = intel_mod.analyze_message_with_llm("Dinner at 8 PM", provider="ollama", model="qwen2.5:3b")
    assert out.status == "executed"
    assert out.data is not None
    assert out.data["uncertainty"]["missing_information"] == []
    assert out.data["context_summary"]["requested_user_action"] == ""


def test_nine_stage_pipeline_and_sse_streaming() -> None:
    main_mod.reset_rate_limiter()
    res = run_check_pipeline(
        text="SEBI-registered advisor, 3% daily returns, pay ₹25000 to trade.profit@okaxis",
        reply_lang="en",
    )
    assert len(res["pipeline_stages"]) == 9
    assert res["pipeline_stages"][0]["status"] == "EXECUTED"
    assert res["pipeline_stages"][1]["status"] == "NOT_EXECUTED"
    assert res["template_reply"]
    assert res["llm_reply"] is None  # Never fabricated when provider=fake
    assert len(res["highlighted_spans"]) >= 1

    client = TestClient(main_mod.app)
    resp = client.post(
        "/sim/message/stream",
        json={"text": "SEBI-registered advisor, 3% daily returns, pay to trade.profit@okaxis", "reply_lang": "en"},
    )
    assert resp.status_code == 200
    body = resp.text
    assert "event: deterministic_ready" in body
    assert "event: final_ready" in body
    main_mod.reset_rate_limiter()
