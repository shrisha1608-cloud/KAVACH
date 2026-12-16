"""Model-assisted escalation gate (pure, deterministic function of validated LLM output).

Design rules:
- The LLM can only RAISE risk, never lower it. STOP, PROCEED_AFTER_NAMED_CHECK and
  CANNOT_READ_INPUT are never modified.
- PAUSE -> STOP only when ALL hold:
    * deterministic extraction already found money/credential intent,
    * the top model hypothesis/signal has confidence >= STOP_CONFIDENCE,
    * at least one piece of model evidence is grounded verbatim in the original text,
    * no deterministic check positively verified a registered handle (veto).
- NO_MONEY_OR_DATA_REQUEST -> PAUSE when EITHER:
    * the model reports a money/sensitive-data request with a grounded span, OR
    * the bounded scam classifier reports a manipulative non-money requested_action
      (call_number, click_link, press_keypad, share_personal_info, update_identity_docs,
      install_app, contact_authority) + scam_signal + confidence >= NON_MONEY_PAUSE_CONFIDENCE
      + verbatim-verified evidence span (and not an informational notification).
- Unverified model claims never become verified facts.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from kavach.checks.base import CheckResult
from kavach.extract.entities import ExtractionResult
from kavach.verdict.engine import VerdictDecision

STOP_CONFIDENCE = 0.8
NON_MONEY_PAUSE_CONFIDENCE = 0.65
MIN_STOP_GROUNDED_SPANS = 2
_RISK_CLAIM_CATEGORIES = {"payment_request", "requested_action", "promised_return", "upi_id", "url", "regulatory_claim"}
_RISKY_NON_MONEY_ACTIONS = {
    "call_number",
    "click_link",
    "press_keypad",
    "share_personal_info",
    "update_identity_docs",
    "install_app",
    "contact_authority",
}
_VETO_PASSED_CHECKS = {"sebi_valid_handle"}
_PATTERN_TO_SCAM_TYPE = {
    "investment_manipulation": "investment_scam",
    "electricity_utility_impersonation": "electricity_utility_impersonation",
    "aadhaar_pan_phishing": "aadhaar_pan_phishing",
    "fake_kyc": "kyc_phishing",
    "fake_kyc_update": "kyc_phishing",
    "suspicious_customer_support": "fake_customer_support",
    "fake_customer_support": "fake_customer_support",
    "digital_arrest": "digital_arrest",
    "digital_arrest_threat": "digital_arrest",
    "government_impersonation": "government_impersonation",
    "payment_link_manipulation": "payment_link_fraud",
    "job_internship_fraud": "job_internship_scam",
    "fraudulent_job": "job_internship_scam",
    "credential_collection": "kyc_phishing",
    "impersonation": "impersonation",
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
    for sp in llm_data.get("evidence_spans") or []:
        if sp.get("verified_in_input") and sp.get("quote"):
            grounded.append(str(sp["quote"]))
    for hyp in llm_data.get("scam_hypotheses") or []:
        for obs in hyp.get("observed_evidence") or []:
            snippet = str(obs).strip()
            if len(snippet) >= 4 and snippet.lower() in lower_raw:
                grounded.append(snippet)
    return grounded


def _top_signal_and_conf(llm_data: dict[str, Any]) -> tuple[str | None, float]:
    hyps = [h for h in (llm_data.get("scam_hypotheses") or []) if h.get("pattern") not in (None, "", "none")]
    if hyps:
        best = max(hyps, key=lambda h: float(h.get("confidence") or 0.0))
        return str(best.get("pattern")), float(best.get("confidence") or 0.0)
    signals = [str(s) for s in (llm_data.get("scam_signals") or []) if s]
    if signals:
        return signals[0], float(llm_data.get("confidence") or 0.0)
    return None, 0.0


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
    pattern, conf = _top_signal_and_conf(llm_data)
    context = llm_data.get("context_summary") or {}
    msg_ctx = llm_data.get("message_context") or {}

    if original == "PAUSE":
        if not extraction.money_credential_intent:
            return EscalationResult(decision, False, original, original, "no_deterministic_money_intent")
        if pattern is None or conf < STOP_CONFIDENCE:
            return EscalationResult(decision, False, original, original, "confidence_below_threshold")
        unique_grounded = list(dict.fromkeys(g.strip().lower() for g in grounded if g.strip()))
        if len(unique_grounded) < MIN_STOP_GROUNDED_SPANS:
            return EscalationResult(decision, False, original, original, "no_grounded_evidence")
        reason = (
            f"Model-assisted escalation: pattern '{pattern}' "
            f"(confidence {conf:.2f}, {len(unique_grounded)} grounded spans) grounded in message text"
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
    requested_action = str(llm_data.get("requested_action") or "none")
    is_info = bool(msg_ctx.get("is_informational_notification", False))
    non_money_threat = (
        not is_info
        and requested_action in _RISKY_NON_MONEY_ACTIONS
        and pattern is not None
        and conf >= NON_MONEY_PAUSE_CONFIDENCE
    )
    money_requested = bool(context.get("money_or_sensitive_info_requested")) or requested_action == "transfer_money"
    if not money_requested and not non_money_threat:
        return EscalationResult(decision, False, original, original, "model_reports_no_money_request")
    if not grounded:
        return EscalationResult(decision, False, original, original, "no_grounded_evidence")
    reason = (
        f"Model-assisted escalation: non-money scam signal '{pattern}' requesting '{requested_action}'"
        if non_money_threat
        else "Model-assisted escalation: model detected a grounded money or credential request"
    )
    new_decision = replace(
        decision,
        verdict="PAUSE",
        scam_type=_PATTERN_TO_SCAM_TYPE.get(pattern or "", "unverified_payment_request"),
        reasons=[*decision.reasons, reason],
        recommended_next_action=(
            "Pause before calling back, clicking links, or sharing details. Confirm via an official helpline first."
        ),
    )
    return EscalationResult(new_decision, True, original, "PAUSE", reason)
