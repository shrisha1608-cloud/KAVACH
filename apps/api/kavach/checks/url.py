"""URL unshortening (bounded 3-hop HEAD resolver), punycode/lookalike, and brand-impersonation check."""

from __future__ import annotations

import re
from collections.abc import Callable
from urllib.parse import urlparse

from kavach.checks.base import CheckResult
from kavach.extract.entities import ExtractionResult

MAX_UNSHORTEN_HOPS = 3

_SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "rb.gy", "is.gd", "shorturl.at", "cutt.ly", "ow.ly"}
_PROTECTED_BRANDS = {
    "sbi": {"sbi.co.in", "onlinesbi.sbi"},
    "hdfc": {"hdfcbank.com"},
    "icici": {"icicibank.com"},
    "sebi": {"sebi.gov.in", "siportal.sebi.gov.in"},
    "rbi": {"rbi.org.in"},
    "npci": {"npci.org.in"},
    "trai": {"trai.gov.in"},
    "indiapost": {"indiapost.gov.in"},
    "pmkisan": {"pmkisan.gov.in"},
    "uidai": {"uidai.gov.in"},
}

UnshortenFn = Callable[[str], str | None]


def _default_unshorten(url: str) -> str | None:
    from kavach.checks.network import is_live_network_checks_enabled, unshorten_url_http

    if not is_live_network_checks_enabled():
        return None
    return unshorten_url_http(url)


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
        resolved_url = url
        host = (urlparse(resolved_url).hostname or "").lower()
        seen_urls: set[str] = {resolved_url}
        hops = 0
        unshorten_failed = False

        while host in _SHORTENERS:
            if hops >= MAX_UNSHORTEN_HOPS:
                results.append(
                    CheckResult(
                        name="url_unshortener",
                        status="unavailable",
                        source="URL Unshortener (HEAD)",
                        evidence={
                            "url": url,
                            "hops": hops,
                            "reason": f"Shortened URL redirect chain exceeded {MAX_UNSHORTEN_HOPS} hops",
                        },
                    )
                )
                unshorten_failed = True
                break
            expanded = resolver(resolved_url)
            if expanded is None or expanded in seen_urls:
                results.append(
                    CheckResult(
                        name="url_unshortener",
                        status="unavailable",
                        source="URL Unshortener (HEAD)",
                        evidence={"url": url, "hops": hops, "reason": "Shortened URL could not be expanded"},
                    )
                )
                unshorten_failed = True
                break
            hops += 1
            seen_urls.add(expanded)
            resolved_url = expanded
            host = (urlparse(resolved_url).hostname or "").lower()

        if unshorten_failed:
            continue

        if "xn--" in host:
            results.append(
                CheckResult(
                    name="url_lookalike",
                    status="failed",
                    source="deterministic_url_rule",
                    evidence={
                        "url": resolved_url,
                        "host": host,
                        "hops": hops,
                        "reason": "Punycode lookalike domain",
                    },
                )
            )
            continue

        impersonated = None
        host_tokens = {tok for tok in re.split(r"[.-]", host) if tok}
        for brand, official_roots in _PROTECTED_BRANDS.items():
            if brand in host_tokens and not _is_official_domain(host, official_roots):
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
                        "hops": hops,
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
                    evidence={"url": resolved_url, "host": host, "hops": hops},
                )
            )
    return results
