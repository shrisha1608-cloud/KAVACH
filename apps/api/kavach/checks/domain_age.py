"""Domain age check (flags domains newer than 90 days via injectable adapter)."""

from __future__ import annotations

from collections.abc import Callable

from kavach.checks.base import CheckResult
from kavach.extract.entities import ExtractionResult

DomainAgeFn = Callable[[str], int | None]
MIN_DOMAIN_AGE_DAYS = 90


def _default_domain_age(_domain: str) -> int | None:
    return None


def check_domain_age(
    extraction: ExtractionResult,
    *,
    domain_age_fn: DomainAgeFn | None = None,
) -> list[CheckResult]:
    if not extraction.domains:
        return []

    lookup = domain_age_fn or _default_domain_age
    results: list[CheckResult] = []
    for domain in extraction.domains:
        age_days = lookup(domain)
        if age_days is None:
            results.append(
                CheckResult(
                    name="domain_age",
                    status="unavailable",
                    source="Domain Age (RDAP/WHOIS)",
                    evidence={"domain": domain, "reason": "Domain age lookup unavailable"},
                )
            )
        elif age_days < MIN_DOMAIN_AGE_DAYS:
            results.append(
                CheckResult(
                    name="domain_age",
                    status="failed",
                    source="Domain Age (RDAP/WHOIS)",
                    evidence={
                        "domain": domain,
                        "age_days": age_days,
                        "risk_level": "pause",
                        "reason": f"Domain is only {age_days} days old (< {MIN_DOMAIN_AGE_DAYS} days)",
                    },
                )
            )
        else:
            results.append(
                CheckResult(
                    name="domain_age",
                    status="passed",
                    source="Domain Age (RDAP/WHOIS)",
                    evidence={"domain": domain, "age_days": age_days},
                )
            )
    return results
