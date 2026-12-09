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


@dataclass(frozen=True)
class VerdictDecision:
    verdict: VerdictCode
    scam_type: str | None
    reasons: list[str] = field(default_factory=list)
    checked: list[str] = field(default_factory=list)
    not_checked: list[str] = field(default_factory=list)
    required_links: list[str] = field(default_factory=list)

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
    if not extraction.readable:
        return VerdictDecision(
            verdict="CANNOT_READ_INPUT",
            scam_type=None,
            reasons=["Input has insufficient readable text or identifiers."],
            checked=[],
            not_checked=["Unable to run checks without a clearer screenshot, link, or ID."],
            required_links=[],
        )

    checked: list[str] = []
    not_checked: list[str] = []
    required_links: list[str] = []
    stop_reasons: list[str] = []
    pause_reasons: list[str] = []
    scam_type: str | None = None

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
            if res.name.startswith("scam_rule:") or res.name in _STOP_FAIL_CHECKS:
                stop_reasons.append(reason)
                if scam_type is None:
                    scam_type = str(res.evidence.get("scam_type") or res.name)
            else:
                pause_reasons.append(reason)

    if stop_reasons:
        return VerdictDecision(
            verdict="STOP",
            scam_type=scam_type or "financial_fraud",
            reasons=stop_reasons,
            checked=checked,
            not_checked=not_checked,
            required_links=required_links,
        )

    if not extraction.money_credential_intent:
        return VerdictDecision(
            verdict="NO_MONEY_OR_DATA_REQUEST",
            scam_type=None,
            reasons=["No payment, OTP, app install, login, or credential request detected."],
            checked=checked,
            not_checked=not_checked,
            required_links=required_links,
        )

    if extraction.pressure_phrases:
        pause_reasons.append("Urgency or pressure language detected.")

    if pause_reasons:
        return VerdictDecision(
            verdict="PAUSE",
            scam_type="unverified_payment_request",
            reasons=pause_reasons,
            checked=checked,
            not_checked=not_checked,
            required_links=required_links,
        )

    if required_links:
        return VerdictDecision(
            verdict="PROCEED_AFTER_NAMED_CHECK",
            scam_type=None,
            reasons=["Automated checks passed; complete the named official verification link first."],
            checked=checked,
            not_checked=not_checked,
            required_links=required_links,
        )

    # Default invariant: any money/credential intent without full verification -> PAUSE.
    return VerdictDecision(
        verdict="PAUSE",
        scam_type="unverified_payment_request",
        reasons=["Money or credential request cannot be fully verified automatically."],
        checked=checked,
        not_checked=not_checked or ["Sender identity and bank/regulator registration"],
        required_links=required_links,
    )
