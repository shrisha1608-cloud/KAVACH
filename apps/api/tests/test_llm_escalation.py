"""100% branch tests for the model-assisted escalation gate (verdict/escalation.py)."""

from __future__ import annotations

from typing import Any

from kavach.checks.base import CheckResult
from kavach.extract.entities import ExtractionResult
from kavach.verdict.engine import VerdictDecision
from kavach.verdict.escalation import apply_llm_escalation

TEXT = "Our mentor doubled everyone's capital in three days, wire ₹25000 to mentor@okicici."


def _decision(verdict: str) -> VerdictDecision:
    return VerdictDecision(verdict=verdict, scam_type="unverified_payment_request", reasons=["base"])  # type: ignore[arg-type]


def _llm(conf: float = 0.9, pattern: str = "investment_manipulation", span: str | None = "wire ₹25000",
         money: bool = True, observed: list[str] | None = None) -> dict[str, Any]:
    return {
        "context_summary": {"money_or_sensitive_info_requested": money},
        "extracted_claims": [
            {"claim_text": "pay", "category": "payment_request", "evidence_span": span, "span_found": span is not None}
        ],
        "scam_hypotheses": [{"pattern": pattern, "confidence": conf, "observed_evidence": observed or []}],
    }


EXT = ExtractionResult(raw_text=TEXT, money_credential_intent=True)


def test_no_llm_data_is_noop() -> None:
    r = apply_llm_escalation(_decision("PAUSE"), None, [], EXT)
    assert not r.escalated and r.reason == "llm_not_executed"


def test_stop_and_proceed_are_never_modified() -> None:
    for v in ("STOP", "PROCEED_AFTER_NAMED_CHECK", "CANNOT_READ_INPUT"):
        r = apply_llm_escalation(_decision(v), _llm(), [], EXT)
        assert not r.escalated and r.decision.verdict == v


def test_deterministic_veto_blocks_escalation() -> None:
    checks = [CheckResult(name="sebi_valid_handle", status="passed", source="SEBI @valid UPI Rule")]
    r = apply_llm_escalation(_decision("PAUSE"), _llm(), checks, EXT)
    assert not r.escalated and r.vetoed_by == "sebi_valid_handle"


def test_pause_requires_deterministic_money_intent() -> None:
    ext = ExtractionResult(raw_text=TEXT, money_credential_intent=False)
    r = apply_llm_escalation(_decision("PAUSE"), _llm(), [], ext)
    assert r.reason == "no_deterministic_money_intent"


def test_pause_requires_confidence_and_pattern() -> None:
    assert apply_llm_escalation(_decision("PAUSE"), _llm(conf=0.5), [], EXT).reason == "confidence_below_threshold"
    assert apply_llm_escalation(_decision("PAUSE"), _llm(pattern="none"), [], EXT).reason == "confidence_below_threshold"


def test_pause_requires_grounded_evidence() -> None:
    r = apply_llm_escalation(_decision("PAUSE"), _llm(span=None, observed=["fabricated text"]), [], EXT)
    assert r.reason == "no_grounded_evidence"


def test_pause_escalates_to_stop_with_grounded_span() -> None:
    # Single span is NOT enough for PAUSE -> STOP (requires >= 2 distinct grounded spans)
    r_one = apply_llm_escalation(_decision("PAUSE"), _llm(), [], EXT)
    assert not r_one.escalated and r_one.reason == "no_grounded_evidence"

    # Two distinct grounded spans -> escalates PAUSE -> STOP
    r = apply_llm_escalation(_decision("PAUSE"), _llm(observed=["doubled everyone's capital"]), [], EXT)
    assert r.escalated and r.decision.verdict == "STOP"
    assert r.decision.scam_type == "investment_scam"
    assert r.decision.reasons[-1].startswith("Model-assisted escalation")


def test_pause_escalates_via_observed_evidence_and_unknown_pattern() -> None:
    r = apply_llm_escalation(
        _decision("PAUSE"),
        _llm(span=None, pattern="novel_pattern", observed=["doubled everyone's capital", "wire ₹25000"]),
        [],
        EXT,
    )
    assert r.escalated and r.decision.scam_type == "unverified_payment_request"


def test_no_money_escalates_to_pause_only_with_grounded_request() -> None:
    assert apply_llm_escalation(_decision("NO_MONEY_OR_DATA_REQUEST"), _llm(money=False), [], EXT).reason == (
        "model_reports_no_money_request"
    )
    assert apply_llm_escalation(_decision("NO_MONEY_OR_DATA_REQUEST"), _llm(span=None), [], EXT).reason == (
        "no_grounded_evidence"
    )
    r = apply_llm_escalation(_decision("NO_MONEY_OR_DATA_REQUEST"), _llm(), [], EXT)
    assert r.escalated and r.decision.verdict == "PAUSE"
