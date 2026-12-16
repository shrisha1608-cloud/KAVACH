"""Google Safe Browsing check adapter (mocked in tests; unavailable when API key unset)."""

from __future__ import annotations

from collections.abc import Callable

from kavach.checks.base import CheckResult
from kavach.extract.entities import ExtractionResult

SafeBrowsingFn = Callable[[str], bool | None]  # True = threat detected, False = no threat, None = unavailable


def _default_safe_browsing(url: str) -> bool | None:
    from kavach.checks.network import is_live_network_checks_enabled, lookup_safe_browsing

    if not is_live_network_checks_enabled():
        return None
    return lookup_safe_browsing(url)


def check_safe_browsing(
    extraction: ExtractionResult,
    *,
    safe_browsing_fn: SafeBrowsingFn | None = None,
) -> list[CheckResult]:
    if not extraction.urls:
        return []

    lookup = safe_browsing_fn or _default_safe_browsing
    results: list[CheckResult] = []
    for url in extraction.urls:
        is_threat = lookup(url)
        if is_threat is None:
            results.append(
                CheckResult(
                    name="url_threat_lookup",
                    status="unavailable",
                    source="URL Threat Check (Web Risk)",
                    evidence={"url": url, "reason": "URL threat lookup unavailable"},
                )
            )
        elif is_threat:
            results.append(
                CheckResult(
                    name="url_threat_lookup",
                    status="failed",
                    source="URL Threat Check (Web Risk)",
                    evidence={"url": url, "reason": "Flagged by URL threat database as phishing/malware"},
                )
            )
        else:
            results.append(
                CheckResult(
                    name="url_threat_lookup",
                    status="passed",
                    source="URL Threat Check (Web Risk)",
                    evidence={"url": url},
                )
            )
    return results
