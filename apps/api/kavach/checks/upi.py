"""UPI VPA pattern check and SEBI @valid handle verification rule."""

from __future__ import annotations

import re

from kavach.checks.base import CheckResult
from kavach.checks.registry_access import load_registry_access
from kavach.extract.entities import ExtractionResult

_VALID_VPA_RE = re.compile(r"^[a-zA-Z0-9._-]{2,64}@[a-zA-Z0-9._-]{2,32}$")
_PERSONAL_PSP_HANDLES = {
    "okaxis", "okhdfcbank", "okicici", "oksbi", "ybl", "ibl", "axl", "paytm", "upi",
}


def check_upi_and_sebi_valid(extraction: ExtractionResult) -> list[CheckResult]:
    results: list[CheckResult] = []
    if not extraction.upi_ids and "SEBI" not in extraction.claimed_orgs:
        return results

    claims_sebi = "SEBI" in extraction.claimed_orgs
    for vpa in extraction.upi_ids:
        if not _VALID_VPA_RE.match(vpa):
            results.append(
                CheckResult(
                    name="upi_format",
                    status="failed",
                    source="deterministic_upi_rule",
                    evidence={"vpa": vpa, "reason": "Malformed UPI handle"},
                )
            )
            continue

        handle = vpa.split("@", 1)[1].lower()
        if claims_sebi:
            if handle.startswith("valid"):
                results.append(
                    CheckResult(
                        name="sebi_valid_handle",
                        status="passed",
                        source="SEBI @valid UPI Rule",
                        evidence={"vpa": vpa, "handle": handle},
                    )
                )
            else:
                results.append(
                    CheckResult(
                        name="sebi_valid_handle",
                        status="failed",
                        source="SEBI @valid UPI Rule",
                        evidence={
                            "vpa": vpa,
                            "handle": handle,
                            "reason": "Claims SEBI registration but UPI handle is not an @valid handle",
                            "is_personal_psp": handle in _PERSONAL_PSP_HANDLES,
                        },
                    )
                )
        else:
            results.append(
                CheckResult(
                    name="upi_format",
                    status="passed",
                    source="deterministic_upi_rule",
                    evidence={"vpa": vpa, "handle": handle},
                )
            )

    if claims_sebi:
        sebi_reg = load_registry_access()["sebi_check"]
        results.append(
            CheckResult(
                name="sebi_check",
                status="unavailable",
                source=sebi_reg.name,
                evidence={
                    "access": sebi_reg.access,
                    "url": sebi_reg.url,
                    "reason": "Programmatic SEBI Check access is unavailable; user must verify via official link.",
                },
            )
        )

    return results
