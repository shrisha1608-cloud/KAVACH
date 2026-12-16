"""Pure deterministic verdict engine for Kavach.

Rules decide; no LLM ever sets or modifies a verdict.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from kavach.checks.base import CheckResult
from kavach.extract.entities import ExtractionResult
from kavach.providers.base import EvidenceRecord

VerdictCode = Literal[
    "STOP",
    "PAUSE",
    "PROCEED_AFTER_NAMED_CHECK",
    "NO_MONEY_OR_DATA_REQUEST",
    "CANNOT_READ_INPUT",
]

# Checks whose failure triggers an immediate STOP verdict
_STOP_FAIL_CHECKS = {
    "sebi_valid_handle",
    "upi_format",
    "url_lookalike",
    "url_brand_impersonation",
    "url_threat_lookup",
}

_RECOMMENDED_NEXT_ACTIONS: dict[VerdictCode, str] = {
    "STOP": "Do not pay, click, install, or share OTP/PIN. Verify independently via an official helpline or call 1930 if you already paid.",
    "PAUSE": "Pause before sending money or credentials. Confirm the request on a known phone number or official portal first.",
    "PROCEED_AFTER_NAMED_CHECK": "Complete the named official verification check before taking any financial action.",
    "NO_MONEY_OR_DATA_REQUEST": "No payment or credential request detected; forward any follow-up message if money or OTP is asked later.",
    "CANNOT_READ_INPUT": "Send a clearer screenshot, full link, or UPI ID so Kavach can run deterministic checks.",
}


@dataclass(frozen=True)
class VerdictDecision:
    verdict: VerdictCode
    scam_type: str | None
    reasons: list[str] = field(default_factory=list)
    checked: list[str] = field(default_factory=list)
    not_checked: list[str] = field(default_factory=list)
    required_links: list[str] = field(default_factory=list)
    missing_information: list[str] = field(default_factory=list)
    recommended_next_action: str = ""

    def to_evidence_record(self) -> EvidenceRecord:
        return EvidenceRecord(
            verdict=self.verdict,
            scam_type=self.scam_type,
            checked=list(self.checked),
            not_checked=list(self.not_checked),
            required_links=list(self.required_links),
            reasons=list(self.reasons),
        )


def decide_verdict(
    extraction: ExtractionResult,
    check_results: list[CheckResult],
) -> VerdictDecision:
    """Pure deterministic verdict decision from extracted entities and check results."""
    if not extraction.readable and not extraction.low_confidence:
        return VerdictDecision(
            verdict="CANNOT_READ_INPUT",
            scam_type=None,
            reasons=["Input has insufficient readable text or identifiers."],
            checked=[],
            not_checked=["Unable to run checks without a clearer screenshot, link, or ID."],
            required_links=[],
            missing_information=["Readable text, full URL, or UPI ID"],
            recommended_next_action="Could not read this input. Please type the message or call 1930.",
        )

    checked: list[str] = []
    not_checked: list[str] = []
    required_links: list[str] = []
    stop_reasons: list[str] = []
    pause_reasons: list[str] = []
    scam_type: str | None = None
    pause_scam_type: str | None = None

    for res in check_results:
        if res.status == "unavailable":
            url = str(res.evidence.get("url", "")).strip()
            label = f"{res.source} ({url})" if url else res.source
            not_checked.append(label)
            if url and url not in required_links:
                required_links.append(url)
            if res.evidence.get("access") != "deep_link_only":
                pause_reasons.append(str(res.evidence.get("reason", f"{res.name} unavailable")))
            continue

        checked.append(f"{res.name}: {res.status}")
        if res.status == "failed":
            reason = str(res.evidence.get("reason", f"{res.name} failed"))
            is_stop_rule = (
                res.name.startswith("scam_rule:") and res.evidence.get("severity", "stop") != "pause"
            )
            if is_stop_rule or res.name in _STOP_FAIL_CHECKS:
                stop_reasons.append(reason)
                if scam_type is None:
                    scam_type = str(res.evidence.get("scam_type") or res.name)
            else:
                pause_reasons.append(reason)
                if pause_scam_type is None and res.evidence.get("scam_type"):
                    pause_scam_type = str(res.evidence["scam_type"])

    if stop_reasons:
        return VerdictDecision(
            verdict="STOP",
            scam_type=scam_type or "financial_fraud",
            reasons=stop_reasons,
            checked=checked,
            not_checked=not_checked,
            required_links=required_links,
            missing_information=list(not_checked),
            recommended_next_action=_RECOMMENDED_NEXT_ACTIONS["STOP"],
        )

    unreadable_short_link = any(
        res.name == "url_unshortener" and res.status == "unavailable" for res in check_results
    )
    if extraction.low_confidence or unreadable_short_link:
        reason_text = extraction.low_confidence_reason or "could_not_read:short_link_unexpanded"
        if not reason_text.startswith("could_not_read"):
            reason_text = f"could_not_read: {reason_text}"
        combined_reasons = [reason_text, *[r for r in pause_reasons if r != reason_text]]
        return VerdictDecision(
            verdict="PAUSE",
            scam_type="unreadable_input",
            reasons=combined_reasons,
            checked=checked,
            not_checked=not_checked or ["Could not reliably read input"],
            required_links=required_links,
            missing_information=not_checked or ["Clear typed message or screenshot"],
            recommended_next_action="Could not reliably read this input. Please type the message or call 1930.",
        )

    if not extraction.money_credential_intent:
        return VerdictDecision(
            verdict="NO_MONEY_OR_DATA_REQUEST",
            scam_type=None,
            reasons=["No payment, OTP, app install, login, or credential request detected."],
            checked=checked,
            not_checked=not_checked,
            required_links=required_links,
            missing_information=list(not_checked),
            recommended_next_action=_RECOMMENDED_NEXT_ACTIONS["NO_MONEY_OR_DATA_REQUEST"],
        )

    if extraction.pressure_phrases:
        pause_reasons.append("Urgency or pressure language detected.")

    if pause_reasons:
        return VerdictDecision(
            verdict="PAUSE",
            scam_type=pause_scam_type or "unverified_payment_request",
            reasons=pause_reasons,
            checked=checked,
            not_checked=not_checked,
            required_links=required_links,
            missing_information=list(not_checked),
            recommended_next_action=_RECOMMENDED_NEXT_ACTIONS["PAUSE"],
        )

    if required_links:
        return VerdictDecision(
            verdict="PROCEED_AFTER_NAMED_CHECK",
            scam_type=None,
            reasons=["Automated checks passed; complete the named official verification link first."],
            checked=checked,
            not_checked=not_checked,
            required_links=required_links,
            missing_information=list(not_checked),
            recommended_next_action=_RECOMMENDED_NEXT_ACTIONS["PROCEED_AFTER_NAMED_CHECK"],
        )

    # Default invariant: any money/credential intent without full verification -> PAUSE.
    missing = not_checked or ["Sender identity and bank/regulator registration"]
    return VerdictDecision(
        verdict="PAUSE",
        scam_type="unverified_payment_request",
        reasons=["Money or credential request cannot be fully verified automatically."],
        checked=checked,
        not_checked=missing,
        required_links=required_links,
        missing_information=list(missing),
        recommended_next_action=_RECOMMENDED_NEXT_ACTIONS["PAUSE"],
    )
