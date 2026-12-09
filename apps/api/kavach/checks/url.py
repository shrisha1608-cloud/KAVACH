"""URL unshortening (mockable HEAD), punycode/lookalike, and brand-impersonation check."""

from __future__ import annotations

from collections.abc import Callable
from urllib.parse import urlparse

from kavach.checks.base import CheckResult
from kavach.extract.entities import ExtractionResult

_SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "rb.gy", "is.gd", "shorturl.at", "cutt.ly"}
_PROTECTED_BRANDS = {
    "sbi": {"sbi.co.in", "onlinesbi.sbi"},
    "hdfc": {"hdfcbank.com"},
    "icici": {"icicibank.com"},
    "sebi": {"sebi.gov.in", "siportal.sebi.gov.in"},
    "rbi": {"rbi.org.in"},
    "npci": {"npci.org.in"},
    "trai": {"trai.gov.in"},
}

UnshortenFn = Callable[[str], str | None]


def _default_unshorten(_url: str) -> str | None:
    # Offline-safe default: no live network call unless an adapter is injected.
    return None


def _is_official_domain(host: str, official_roots: set[str]) -> bool:
    return any(host == root or host.endswith(f".{root}") for root in official_roots)


def check_urls(
    extraction: ExtractionResult,
    *,
    unshorten_fn: UnshortenFn | None = None,
) -> list[CheckResult]:
    if not extraction.urls:
        return []

    resolver = unshorten_fn or _default_unshorten
    results: list[CheckResult] = []
    for url in extraction.urls:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        resolved_url = url
        if host in _SHORTENERS:
            expanded = resolver(url)
            if expanded is None:
                results.append(
                    CheckResult(
                        name="url_unshortener",
                        status="unavailable",
                        source="URL Unshortener (HEAD)",
                        evidence={"url": url, "reason": "Shortened URL could not be expanded"},
                    )
                )
                continue
            resolved_url = expanded
            host = (urlparse(resolved_url).hostname or "").lower()

        if "xn--" in host:
            results.append(
                CheckResult(
                    name="url_lookalike",
                    status="failed",
                    source="deterministic_url_rule",
                    evidence={"url": resolved_url, "host": host, "reason": "Punycode lookalike domain"},
                )
            )
            continue

        impersonated = None
        for brand, official_roots in _PROTECTED_BRANDS.items():
            if brand in host and not _is_official_domain(host, official_roots):
                impersonated = brand.upper()
                break

        if impersonated:
            results.append(
                CheckResult(
                    name="url_brand_impersonation",
                    status="failed",
                    source="deterministic_url_rule",
                    evidence={
                        "url": resolved_url,
                        "host": host,
                        "brand": impersonated,
                        "reason": f"Domain mentions {impersonated} but is not an official {impersonated} domain",
                    },
                )
            )
        else:
            results.append(
                CheckResult(
                    name="url_structure",
                    status="passed",
                    source="deterministic_url_rule",
                    evidence={"url": resolved_url, "host": host},
                )
            )
    return results
