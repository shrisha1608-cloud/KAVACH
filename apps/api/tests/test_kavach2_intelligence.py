"""P3-P4 tests: multi-turn contextual conversation analysis, adversarial obfuscation, code-mixing, and FP reduction."""

from __future__ import annotations

from fastapi.testclient import TestClient
from kavach import main as main_mod
from kavach.extract.conversation import ConversationTurn, analyze_conversation
from kavach.extract.entities import extract_entities


def test_multi_turn_social_engineering_and_authority_upi_contradiction() -> None:
    turns = [
        ConversationTurn(sender="contact", text="Hello sir, I am calling from SEBI compliance desk."),
        ConversationTurn(sender="contact", text="Your demat account faces urgent suspension, keep this confidential."),
        ConversationTurn(sender="contact", text="Please deposit ₹15,000 to verify.desk@okaxis immediately."),
    ]
    res = analyze_conversation(turns, reply_lang="en")
    assert res.verdict == "STOP"
    assert res.multi_stage_social_engineering is True
    assert "stage_1_authority_or_trust_setup" in res.stages_detected
    assert "stage_2_urgency_or_threat_escalation" in res.stages_detected
    assert "stage_3_payment_or_credential_ask" in res.stages_detected
    assert any(c.kind == "authority_vs_personal_upi" for c in res.contradictions)
    assert any(c.kind == "authority_vs_secrecy" for c in res.contradictions)
    # Every contradiction cites verbatim spans from the input turns
    for c in res.contradictions:
        assert len(c.evidence_spans) >= 2
        assert len(c.turn_indices) >= 1


def test_conversation_endpoint_handles_empty_and_benign_conversations() -> None:
    main_mod.reset_rate_limiter()
    client = TestClient(main_mod.app)

    # Empty conversation fails safe to PAUSE (never NO_MONEY)
    r_empty = client.post("/check/conversation", json={"turns": [], "reply_lang": "en"})
    assert r_empty.status_code == 200
    assert r_empty.json()["verdict"] == "PAUSE"

    # Benign family conversation -> NO_MONEY_OR_DATA_REQUEST
    r_benign = client.post(
        "/check/conversation",
        json={
            "turns": [
                {"sender": "contact", "text": "Good morning Amma, did you take your morning medicine?"},
                {"sender": "user", "text": "Yes, I took it after breakfast."},
            ],
            "reply_lang": "en",
        },
    )
    assert r_benign.status_code == 200
    assert r_benign.json()["verdict"] == "NO_MONEY_OR_DATA_REQUEST"
    assert r_benign.json()["multi_stage_social_engineering"] is False


def test_obfuscated_zero_width_spaced_and_codemixed_inputs_detected() -> None:
    assert extract_entities("Tell me the O\u200bT\u200bP right now").money_credential_intent is True
    assert extract_entities("Read out the O T P from SMS").money_credential_intent is True
    assert extract_entities("Send the 0tp c0de now").money_credential_intent is True
    assert extract_entities("Bro phone ku vantha code ippo sollu").money_credential_intent is True
    assert extract_entities("Aapke mobile par code aaya hai abhi bhejo").money_credential_intent is True
    assert extract_entities("Me phone ki vachina otp ipude cheppandi").money_credential_intent is True
    assert extract_entities("Ningalude phone il vanna code ippo parayu").money_credential_intent is True
