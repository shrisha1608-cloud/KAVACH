"""Parallel check runner with per-check timeout budget and isolated failure handling."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeoutError

from kavach.checks.base import CheckResult
from kavach.checks.domain_age import DomainAgeFn, check_domain_age
from kavach.checks.safe_browsing import SafeBrowsingFn, check_safe_browsing
from kavach.checks.scam_rules import check_scam_rules
from kavach.checks.upi import check_upi_and_sebi_valid
from kavach.checks.url import UnshortenFn, check_urls
from kavach.config import CHECK_TIMEOUT_SECONDS
from kavach.extract.entities import ExtractionResult


def run_all_checks(
    extraction: ExtractionResult,
    *,
    unshorten_fn: UnshortenFn | None = None,
    domain_age_fn: DomainAgeFn | None = None,
    safe_browsing_fn: SafeBrowsingFn | None = None,
    timeout_seconds: float | None = None,
) -> list[CheckResult]:
    """Run all deterministic v1 checks in parallel with per-check timeout and exception isolation."""
    if not extraction.readable:
        return []

    budget = CHECK_TIMEOUT_SECONDS if timeout_seconds is None else timeout_seconds
    tasks = [
        ("upi", lambda: check_upi_and_sebi_valid(extraction)),
        ("url", lambda: check_urls(extraction, unshorten_fn=unshorten_fn)),
        ("domain_age", lambda: check_domain_age(extraction, domain_age_fn=domain_age_fn)),
        (
            "safe_browsing",
            lambda: check_safe_browsing(extraction, safe_browsing_fn=safe_browsing_fn),
        ),
        ("scam_rules", lambda: check_scam_rules(extraction)),
    ]

    results: list[CheckResult] = []
    with ThreadPoolExecutor(max_workers=len(tasks)) as pool:
        futures = [(name, pool.submit(fn)) for name, fn in tasks]
        for name, fut in futures:
            try:
                results.extend(fut.result(timeout=budget))
            except FuturesTimeoutError:
                results.append(
                    CheckResult(
                        name=name,
                        status="unavailable",
                        source="check_runner",
                        availability="degraded",
                        verification_status="unavailable",
                        failure_reason=f"Check {name} timed out after {budget}s",
                        evidence={"reason": f"Check {name} timed out after {budget}s"},
                    )
                )
            except Exception as exc:  # noqa: BLE001 - isolate check adapter crashes
                results.append(
                    CheckResult(
                        name=name,
                        status="unavailable",
                        source="check_runner",
                        availability="degraded",
                        verification_status="unavailable",
                        failure_reason=f"Check {name} failed safely: {type(exc).__name__}",
                        evidence={"reason": f"Check {name} failed safely: {type(exc).__name__}"},
                    )
                )
    return results
