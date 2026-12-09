"""UPI VPA pattern check, homoglyph spoofing detection, and SEBI @valid handle verification rule."""

from __future__ import annotations

import re

from kavach.checks.base import CheckResult
from kavach.checks.registry_access import load_registry_access
from kavach.extract.entities import ExtractionResult

_VALID_ASCII_VPA_RE = re.compile(r"^[a-zA-Z0-9._-]{2,64}@[a-zA-Z][a-zA-Z0-9-]{1,32}$")
_PERSONAL_PSP_HANDLES = {
    "okaxis", "okhdfcbank", "okicici", "oksbi", "ybl", "ibl", "axl", "paytm", "upi",
}
_CONFUSABLE_MAP = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x", "і": "i",
    "І": "i", "1": "l", "0": "o",
})


def _is_homoglyph_valid_spoof(handle: str) -> bool:
    """Detect lookalike @valid handles like @vaIid, @va1id, @valid.fake, or Cyrillic @vаlid."""
    if "." in handle and handle.lower().startswith("valid"):
        return True
    has_non_ascii = any(ord(ch) > 127 for ch in handle)
    has_capital_i_in_valid = "vaIid" in handle
    normalised = handle.translate(_CONFUSABLE_MAP).lower()
    if (has_non_ascii or has_capital_i_in_valid or "1" in handle) and normalised.startswith("valid"):
        return True
    return False


def check_upi_and_sebi_valid(extraction: ExtractionResult) -> list[CheckResult]:
    results: list[CheckResult] = []
    if not extraction.upi_ids and "SEBI" not in extraction.claimed_orgs:
        return results

    claims_sebi = "SEBI" in extraction.claimed_orgs
    for vpa in extraction.upi_ids:
        raw_handle = vpa.split("@", 1)[1] if "@" in vpa else ""
        if _is_homoglyph_valid_spoof(raw_handle):
            results.append(
                CheckResult(
                    name="sebi_valid_handle",
                    status="failed",
                    source="SEBI @valid UPI Rule",
                    evidence={
                        "vpa": vpa,
                        "handle": raw_handle,
                        "scam_type": "investment_scam",
                        "reason": "Lookalike/homoglyph spoof of SEBI @valid UPI handle detected",
                    },
                )
            )
            continue

        if not _VALID_ASCII_VPA_RE.match(vpa):
            results.append(
                CheckResult(
                    name="upi_format",
                    status="failed",
                    source="deterministic_upi_rule",
                    evidence={"vpa": vpa, "reason": "Malformed or non-ASCII UPI handle"},
                )
            )
            continue

        handle = raw_handle.lower()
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
                            "scam_type": "investment_scam",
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
                    "reason": "Programmatic SEBI Check access is unavailable; verify via official link.",
                },
            )
        )

    return results
