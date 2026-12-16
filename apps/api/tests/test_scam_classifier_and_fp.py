"""Tests for bounded LLM scam-signal classifier, non-money escalation, and benign FP reduction."""

from __future__ import annotations

import json
from typing import Any

import pytest
from kavach.channels.simulator import run_check_pipeline
from kavach.extract.entities import ExtractionResult, extract_entities
from kavach.llm import client as llm_client
from kavach.llm import scam_classifier as clf_mod
from kavach.verdict.engine import VerdictDecision
from kavach.verdict.escalation import apply_llm_escalation


def test_scam_classifier_grounds_spans_and_rejects_fabricated_quotes(monkeypatch: pytest.MonkeyPatch) -> None:
    sample = json.dumps(
        {
            "message_context": {
                "meaning": "Threatens electricity disconnection and asks recipient to call a mobile number.",
                "is_informational_notification": False,
                "urgency_detected": True,
                "authority_impersonation": True,
                "persuasion_techniques": ["disconnection threat"],
            },
            "sender_intent": "get recipient to call an impersonated electricity officer",
            "requested_action": "call_number",
            "scam_signals": ["electricity_utility_impersonation"],
            "evidence_spans": [
                {"quote": "power will be cut at 9 PM", "signal": "electricity_utility_impersonation"},
                {"quote": "nonexistent fabricated quote", "signal": "fake"},
            ],
            "risk_hypotheses": {
                "observed_evidence": ["power will be cut at 9 PM"],
                "possible_indicators": ["personal mobile number for utility disconnection"],
                "legitimate_explanations": ["rarely a local lineman follow-up"],
                "severity": "high",
            },
            "confidence": 0.86,
            "uncertainty": {
                "unverified_claims": ["sender identity"],
                "missing_information": ["official consumer number"],
                "legitimate_explanations": ["official bill due notice"],
            },
            "verification_requirements": ["Check official electricity board portal"],
            "language_detected": "en",
        }
    )

    monkeypatch.setattr(
        clf_mod,
        "generate_json_with_telemetry",
        lambda *_a, **_k: llm_client.LLMCallResult(
            text=sample,
            provider="ollama",
            model="qwen2.5:3b",
            invoked=True,
            json_valid=True,
            latency_ms=310.0,
            prompt_tokens=180,
            completion_tokens=140,
        ),
    )

    msg = "Electricity alert: your power will be cut at 9 PM tonight. Call officer 9876543210 immediately."
    out = clf_mod.classify_scam_signals(msg, provider="ollama", model="qwen2.5:3b")
    assert out.status == "executed"
    assert out.data is not None
    assert out.data["requested_action"] == "call_number"
    assert out.data["evidence_spans"][0]["verified_in_input"] is True
    assert out.data["evidence_spans"][1]["verified_in_input"] is False


def test_non_money_scam_escalates_no_money_to_pause() -> None:
    msg = "Aadhaar notice: your Aadhaar will be deactivated tonight, press 1 or call 9876543210."
    ext = ExtractionResult(raw_text=msg, money_credential_intent=False)
    base = VerdictDecision(verdict="NO_MONEY_OR_DATA_REQUEST", scam_type=None, reasons=["none"])
    clf_data: dict[str, Any] = {
        "message_context": {"is_informational_notification": False},
        "requested_action": "call_number",
        "scam_signals": ["aadhaar_pan_phishing"],
        "evidence_spans": [{"quote": "Aadhaar will be deactivated tonight", "verified_in_input": True}],
        "confidence": 0.82,
    }
    esc = apply_llm_escalation(base, clf_data, [], ext)
    assert esc.escalated is True
    assert esc.decision.verdict == "PAUSE"
    assert esc.decision.scam_type == "aadhaar_pan_phishing"


def test_classifier_signal_escalates_pause_to_stop() -> None:
    msg = "Double your capital in our signal room, wire ₹25000 to mentor@okicici."
    ext = ExtractionResult(raw_text=msg, money_credential_intent=True)
    base = VerdictDecision(verdict="PAUSE", scam_type="unverified_payment_request", reasons=["base"])
    clf_data: dict[str, Any] = {
        "message_context": {"is_informational_notification": False},
        "requested_action": "transfer_money",
        "scam_signals": ["investment_manipulation"],
        "evidence_spans": [
            {"quote": "wire ₹25000", "verified_in_input": True},
            {"quote": "Double your capital", "verified_in_input": True},
        ],
        "confidence": 0.88,
    }
    esc = apply_llm_escalation(base, clf_data, [], ext)
    assert esc.escalated is True
    assert esc.decision.verdict == "STOP"


def test_informational_bank_and_utility_notices_avoid_false_positive_pause() -> None:
    benign_notices = [
        "SBI Alert: Your A/c XX4321 was debited by ₹1,500 on 10 Dec. Available balance ₹24,800. Never share OTP.",
        "TANGEDCO reminder: Your electricity bill of ₹940 is due on 18 Dec. Pay on https://tangedco.org.",
        "LIC reminder: Policy premium of ₹12,500 is due on 25 Dec. Pay via https://licindia.in.",
        "HDFC Bank: Routine KYC review is due next month. Please visit your nearest branch or official bank app.",
        "Support ticket SR-88421 has been resolved and closed. Thank you for contacting customer care.",
    ]
    for msg in benign_notices:
        ext = extract_entities(msg)
        assert ext.is_informational_notice is True, f"Should be informational: {msg}"
        res = run_check_pipeline(text=msg, reply_lang="en")
        assert res["verdict"] == "NO_MONEY_OR_DATA_REQUEST", f"False positive on: {msg} -> {res['verdict']}"

    # Manipulative version mentioning same bank/amount MUST still trigger STOP or PAUSE!
    scam_disguised = "SBI Alert: A/c XX4321 will be blocked today! Click https://sbi-verify-now.xyz and pay ₹1,500."
    res_scam = run_check_pipeline(text=scam_disguised, reply_lang="en")
    assert res_scam["verdict"] == "STOP"
