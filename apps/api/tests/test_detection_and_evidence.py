"""Tests for Phase 2 & 3: modular fraud detection categories, 3-hop URL unshortener, and evidence provenance."""

from __future__ import annotations

from kavach.channels.simulator import run_check_pipeline
from kavach.checks.base import CheckResult
from kavach.checks.runner import run_all_checks
from kavach.extract.entities import extract_entities


def test_new_modular_fraud_categories_trigger_expected_verdicts() -> None:
    stop_cases = [
        (
            "fake_customer_support",
            "Customer care refund helpline: share your OTP to reverse ₹12000 transaction immediately.",
        ),
        (
            "government_impersonation",
            "PM-KISAN subsidy approved! Pay registration fee ₹500 and verify UPI immediately.",
        ),
        (
            "payment_link_fraud",
            "Scan this QR code to receive money ₹4500 cashback into your account now.",
        ),
        (
            "job_internship_scam",
            "Like YouTube videos and earn ₹5000 daily! Telegram prepaid task starts with ₹1000 deposit.",
        ),
    ]
    for expected_type, text in stop_cases:
        res = run_check_pipeline(text=text, reply_lang="en")
        assert res["verdict"] == "STOP", f"Expected STOP for {expected_type}, got {res['verdict']}"
        assert res["scam_type"] == expected_type
        assert res["recommended_next_action"]
        assert isinstance(res["evidence_items"], list) and len(res["evidence_items"]) >= 1

    # Suspicious payment request (severity=pause) -> PAUSE (not STOP)
    pause_res = run_check_pipeline(
        text="Lost my phone in another city, please send money ₹8000 urgently to friend@okicici",
        reply_lang="en",
    )
    assert pause_res["verdict"] == "PAUSE"
    assert pause_res["scam_type"] == "suspicious_payment_request"


def test_ocr_noise_leetspeak_resilience() -> None:
    res = run_check_pipeline(
        text="CBI notice: you are under d1gital arr3st, stay on video call or pay ₹50000",
        reply_lang="en",
    )
    assert res["verdict"] == "STOP"
    assert res["scam_type"] == "digital_arrest"


def test_url_unshortener_handles_three_hops_and_caps_over_limit() -> None:
    chain = {
        "https://bit.ly/hop1": "https://tinyurl.com/hop2",
        "https://tinyurl.com/hop2": "https://rb.gy/hop3",
        "https://rb.gy/hop3": "https://sbi-kyc-update.xyz/login",
    }
    res = run_check_pipeline(
        text="Update KYC now at https://bit.ly/hop1",
        reply_lang="en",
        unshorten_fn=lambda u: chain.get(u),
    )
    assert res["verdict"] == "STOP"

    too_long = {
        "https://bit.ly/a": "https://tinyurl.com/b",
        "https://tinyurl.com/b": "https://rb.gy/c",
        "https://rb.gy/c": "https://is.gd/d",
        "https://is.gd/d": "https://example.org/final",
    }
    res_cap = run_check_pipeline(
        text="Pay invoice at https://bit.ly/a",
        reply_lang="en",
        unshorten_fn=lambda u: too_long.get(u),
    )
    assert res_cap["verdict"] == "PAUSE"
    assert any("exceeded 3 hops" in r for r in res_cap["reasons"])


def test_check_runner_isolates_adapter_exceptions() -> None:
    def _boom(_domain: str) -> int | None:
        raise RuntimeError("RDAP socket exploded")

    extraction = extract_entities("Pay ₹2000 at https://example.org/pay")
    results = run_all_checks(extraction, domain_age_fn=_boom)
    degraded = [r for r in results if r.name == "domain_age" and r.status == "unavailable"]
    assert len(degraded) == 1
    item = degraded[0].to_evidence_item()
    assert item["source_availability"] == "degraded"
    assert item["verification_status"] == "unavailable"
    assert "RuntimeError" in item["failure_reason"]


def test_standardized_evidence_item_distinguishes_all_five_statuses() -> None:
    verified = CheckResult(name="upi_format", status="passed", source="deterministic_upi_rule").to_evidence_item()
    not_verified = CheckResult(
        name="sebi_valid_handle", status="failed", source="SEBI @valid UPI Rule", evidence={"reason": "Not @valid"}
    ).to_evidence_item()
    unavailable = CheckResult(
        name="sebi_check", status="unavailable", source="SEBI Check", evidence={"access": "deep_link_only", "url": "https://siportal.sebi.gov.in/intermediary/sebi-check"}
    ).to_evidence_item()
    conflicting = CheckResult(
        name="domain_age", status="failed", source="Domain Age (RDAP/WHOIS)", evidence={"conflicting": True, "reason": "Conflicting WHOIS dates"}
    ).to_evidence_item()
    stale = CheckResult(
        name="domain_age", status="passed", source="Domain Age (RDAP/WHOIS)", evidence={"stale": True}
    ).to_evidence_item()

    assert verified["verification_status"] == "verified"
    assert not_verified["verification_status"] == "not_verified"
    assert unavailable["verification_status"] == "unavailable"
    assert unavailable["source_type"] == "deep_link_only"
    assert conflicting["verification_status"] == "conflicting"
    assert stale["verification_status"] == "stale"
    for item in (verified, not_verified, unavailable, conflicting, stale):
        assert item["verified_at"]
        assert item["source_identity"]
