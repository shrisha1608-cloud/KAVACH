"""Deterministic fraud-check contracts and standardized evidence provenance model."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal

CheckStatus = Literal["passed", "failed", "unavailable"]
SourceType = Literal[
    "deterministic_rule",
    "official_registry",
    "external_api",
    "deep_link_only",
    "heuristic",
]
VerificationStatus = Literal[
    "verified",
    "not_verified",
    "unavailable",
    "conflicting",
    "stale",
]
AvailabilityStatus = Literal["available", "unavailable", "degraded", "deep_link_only"]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def derive_provenance(
    name: str,
    status: CheckStatus,
    source: str,
    evidence: dict[str, Any],
) -> tuple[SourceType, VerificationStatus, AvailabilityStatus, str, str]:
    """Derive standardized evidence provenance fields from a CheckResult."""
    access = str(evidence.get("access", ""))
    if access == "deep_link_only":
        source_type: SourceType = "deep_link_only"
        availability: AvailabilityStatus = "deep_link_only"
    elif source in {"URL Threat Check (Web Risk)", "Domain Age (RDAP/WHOIS)", "URL Unshortener (HEAD)"}:
        source_type = "external_api"
        availability = "unavailable" if status == "unavailable" else "available"
    elif "SEBI" in source or "RBI" in source or "NPCI" in source:
        source_type = "official_registry"
        availability = "unavailable" if status == "unavailable" else "available"
    else:
        source_type = "deterministic_rule"
        availability = "degraded" if status == "unavailable" else "available"

    if evidence.get("stale") is True:
        v_status: VerificationStatus = "stale"
    elif evidence.get("conflicting") is True:
        v_status = "conflicting"
    elif status == "unavailable":
        v_status = "unavailable"
    elif status == "failed":
        v_status = "not_verified"
    else:
        v_status = "verified"

    evidence_ref = str(
        evidence.get("url")
        or evidence.get("vpa")
        or evidence.get("domain")
        or evidence.get("rule_id")
        or name
    )
    failure_reason = str(evidence.get("reason", "")) if status in {"failed", "unavailable"} else ""
    return source_type, v_status, availability, evidence_ref, failure_reason


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: CheckStatus
    source: str
    evidence: dict[str, Any] = field(default_factory=dict)
    source_type: SourceType | None = None
    verification_status: VerificationStatus | None = None
    availability: AvailabilityStatus | None = None
    verified_at: str = field(default_factory=utc_now_iso)
    evidence_ref: str | None = None
    failure_reason: str | None = None

    def to_evidence_item(self) -> dict[str, Any]:
        """Serialize into the standardized Kavach evidence provenance model."""
        d_type, d_vstatus, d_avail, d_ref, d_reason = derive_provenance(
            self.name, self.status, self.source, self.evidence
        )
        return {
            "check_name": self.name,
            "source_identity": self.source,
            "source_type": self.source_type or d_type,
            "verified_at": self.verified_at,
            "result": self.status,
            "verification_status": self.verification_status or d_vstatus,
            "source_availability": self.availability or d_avail,
            "evidence_ref": self.evidence_ref if self.evidence_ref is not None else d_ref,
            "failure_reason": self.failure_reason if self.failure_reason is not None else d_reason,
            "details": dict(self.evidence),
        }
