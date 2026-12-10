"""Model-assisted escalation gate (pure, deterministic function of validated LLM output).

Design rules (see docs/LLM_INTELLIGENCE_REPORT.md):
- The LLM can only RAISE risk, never lower it. STOP, PROCEED_AFTER_NAMED_CHECK and
  CANNOT_READ_INPUT are never modified.
- PAUSE -> STOP only when ALL hold:
    * deterministic extraction already found money/credential intent,
    * the top model hypothesis names a scam pattern with confidence >= STOP_CONFIDENCE,
    * at least one piece of model evidence is grounded verbatim in the original text,
    * no deterministic check positively verified a registered handle (veto).
- NO_MONEY_OR_DATA_REQUEST -> PAUSE only when the model reports a money/sensitive-data
  request AND cites a grounded payment/credential/action span.
- Unverified model claims never become verified evidence: escalation reasons are tagged
  "Model-assisted" and the evidence record keeps the deterministic checked/not_checked lists.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from kavach.checks.base import CheckResult
from kavach.extract.entities import ExtractionResult
from kavach.verdict.engine import VerdictDecision

STOP_CONFIDENCE = 0.8
_RISK_CLAIM_CATEGORIES = {"payment_request", "requested_action", "promised_return", "upi_id", "url", "regulatory_claim"}
_VETO_PASSED_CHECKS = {"sebi_valid_handle"}
_PATTERN_TO_SCAM_TYPE = {
    "investment_manipulation": "investment_scam",
    "impersonation": "impersonation",
    "fake_kyc": "kyc_phishing",
    "digital_arrest": "digital_arrest",
    "payment_link_manipulation": "payment_link_fraud",
    "fake_customer_support": "fake_customer_support",
    "fraudulent_job": "job_internship_scam",
    "suspicious_payment": "suspicious_payment_request",
}


@dataclass(frozen=True)
class EscalationResult:
    decision: VerdictDecision
    escalated: bool
    from_verdict: str
    to_verdict: str
    reason: str
    vetoed_by: str | None = None


def _grounded_evidence(llm_data: dict[str, Any], raw_text: str) -> list[str]:
    lower_raw = (raw_text or "").lower()
    grounded: list[str] = []
    for claim in llm_data.get("extracted_claims") or []:
        if claim.get("span_found") and claim.get("category") in _RISK_CLAIM_CATEGORIES and claim.get("evidence_span"):
            grounded.append(str(claim["evidence_span"]))
    for hyp in llm_data.get("scam_hypotheses") or []:
        for obs in hyp.get("observed_evidence") or []:
            snippet = str(obs).strip()
            if len(snippet) >= 4 and snippet.lower() in lower_raw:
                grounded.append(snippet)
    return grounded


def _top_hypothesis(llm_data: dict[str, Any]) -> dict[str, Any] | None:
    hyps = [h for h in (llm_data.get("scam_hypotheses") or []) if h.get("pattern") not in (None, "", "none")]
    if not hyps:
        return None
    best = max(hyps, key=lambda h: float(h.get("confidence") or 0.0))
    return dict(best)


def apply_llm_escalation(
    decision: VerdictDecision,
    llm_data: dict[str, Any] | None,
    check_results: list[CheckResult],
    extraction: ExtractionResult,
) -> EscalationResult:
    """Return a possibly escalated decision; never de-escalates and never invents verification."""
    original = decision.verdict
    if not llm_data:
        return EscalationResult(decision, False, original, original, "llm_not_executed")
    if original not in {"PAUSE", "NO_MONEY_OR_DATA_REQUEST"}:
        return EscalationResult(decision, False, original, original, "verdict_not_escalatable")

    veto = next(
        (c.name for c in check_results if c.name in _VETO_PASSED_CHECKS and c.status == "passed"),
        None,
    )
    if veto:
        return EscalationResult(decision, False, original, original, "deterministic_veto", vetoed_by=veto)

    grounded = _grounded_evidence(llm_data, extraction.raw_text)
    top = _top_hypothesis(llm_data)
    context = llm_data.get("context_summary") or {}

    if original == "PAUSE":
        if not extraction.money_credential_intent:
            return EscalationResult(decision, False, original, original, "no_deterministic_money_intent")
        if top is None or float(top.get("confidence") or 0.0) < STOP_CONFIDENCE:
            return EscalationResult(decision, False, original, original, "confidence_below_threshold")
        if not grounded:
            return EscalationResult(decision, False, original, original, "no_grounded_evidence")
        pattern = str(top.get("pattern"))
        reason = (
            f"Model-assisted escalation: pattern '{pattern}' "
            f"(confidence {float(top.get('confidence') or 0.0):.2f}) grounded in message text"
        )
        new_decision = replace(
            decision,
            verdict="STOP",
            scam_type=_PATTERN_TO_SCAM_TYPE.get(pattern, decision.scam_type or "financial_fraud"),
            reasons=[*decision.reasons, reason],
            recommended_next_action=(
                "Do not pay, click, install, or share OTP/PIN. Verify independently via an official helpline "
                "or call 1930 if you already paid."
            ),
        )
        return EscalationResult(new_decision, True, original, "STOP", reason)

    # original == NO_MONEY_OR_DATA_REQUEST
    if not context.get("money_or_sensitive_info_requested"):
        return EscalationResult(decision, False, original, original, "model_reports_no_money_request")
    if not grounded:
        return EscalationResult(decision, False, original, original, "no_grounded_evidence")
    reason = "Model-assisted escalation: model detected a grounded money or credential request"
    new_decision = replace(
        decision,
        verdict="PAUSE",
        scam_type="unverified_payment_request",
        reasons=[*decision.reasons, reason],
        recommended_next_action=(
            "Pause before sending money or credentials. Confirm the request on a known phone number or official portal first."
        ),
    )
    return EscalationResult(new_decision, True, original, "PAUSE", reason)
