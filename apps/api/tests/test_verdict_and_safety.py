"""Unit tests achieving 100% coverage on verdict/engine.py and safety/validator.py."""

from __future__ import annotations

import json
from pathlib import Path

from kavach.checks.base import CheckResult
from kavach.explain.explainer import produce_reply
from kavach.explain.templates import VERDICT_LABELS, render_template
from kavach.extract.entities import ExtractionResult
from kavach.providers.base import EvidenceRecord
from kavach.safety.validator import contains_banned_word, validate_reply
from kavach.verdict.engine import decide_verdict


def test_verdict_cannot_read_input():
    res = decide_verdict(ExtractionResult(raw_text="hi", readable=False), [])
    assert res.verdict == "CANNOT_READ_INPUT"
    assert res.to_evidence_record().verdict == "CANNOT_READ_INPUT"


def test_verdict_stop_on_failed_scam_rule_and_deep_link_unavailable():
    ext = ExtractionResult(raw_text="SEBI advisor 3% daily returns", money_credential_intent=True)
    checks = [
        CheckResult(
            name="sebi_valid_handle",
            status="failed",
            source="SEBI @valid UPI Rule",
            evidence={"reason": "Not @valid"},
        ),
        CheckResult(
            name="sebi_check",
            status="unavailable",
            source="SEBI Check",
            evidence={"access": "deep_link_only", "url": "https://siportal.sebi.gov.in/intermediary/sebi-check"},
        ),
    ]
    res = decide_verdict(ext, checks)
    assert res.verdict == "STOP"
    assert "https://siportal.sebi.gov.in/intermediary/sebi-check" in res.required_links


def test_verdict_no_money_or_data_request():
    ext = ExtractionResult(raw_text="Good morning, see you at temple at 6pm", money_credential_intent=False)
    checks = [CheckResult(name="scam_rules", status="passed", source="rules/scam_rules.yaml")]
    res = decide_verdict(ext, checks)
    assert res.verdict == "NO_MONEY_OR_DATA_REQUEST"


def test_verdict_pause_on_pressure_or_young_domain_or_unavailable_api():
    ext = ExtractionResult(
        raw_text="Pay Rs 5000 immediately",
        money_credential_intent=True,
        pressure_phrases=["immediately"],
    )
    checks = [
        CheckResult(name="domain_age", status="failed", source="RDAP", evidence={"reason": "Domain is 12 days old"}),
        CheckResult(
            name="url_threat_lookup",
            status="unavailable",
            source="URL Threat Check",
            evidence={"reason": "No API key"},
        ),
    ]
    res = decide_verdict(ext, checks)
    assert res.verdict == "PAUSE"
    assert len(res.reasons) >= 2


def test_verdict_proceed_after_named_check():
    ext = ExtractionResult(raw_text="Pay broker@validhdfc", money_credential_intent=True)
    checks = [
        CheckResult(name="sebi_valid_handle", status="passed", source="SEBI @valid UPI Rule"),
        CheckResult(
            name="sebi_check",
            status="unavailable",
            source="SEBI Check",
            evidence={"access": "deep_link_only", "url": "https://siportal.sebi.gov.in/intermediary/sebi-check"},
        ),
    ]
    res = decide_verdict(ext, checks)
    assert res.verdict == "PROCEED_AFTER_NAMED_CHECK"
    assert "https://siportal.sebi.gov.in/intermediary/sebi-check" in res.required_links


def test_verdict_default_pause_for_unverified_money_intent():
    ext = ExtractionResult(raw_text="Send Rs 500 to friend@okaxis", money_credential_intent=True)
    checks = [CheckResult(name="upi_format", status="passed", source="deterministic_upi_rule")]
    res = decide_verdict(ext, checks)
    assert res.verdict == "PAUSE"


def test_safety_validator_accepts_templates_in_en_and_ta():
    for code in VERDICT_LABELS["en"]:
        ev = EvidenceRecord(
            verdict=code,
            scam_type=None,
            checked=["scam_rules: passed"],
            not_checked=["SEBI Check (https://siportal.sebi.gov.in/intermediary/sebi-check)"],
            required_links=["https://siportal.sebi.gov.in/intermediary/sebi-check"],
            reasons=["test"],
        )
        for lang in ("en", "ta"):
            rendered = render_template(ev, lang=lang)
            assert contains_banned_word(rendered) is None
            outcome = validate_reply(rendered, ev, lang=lang)
            assert outcome.accepted is True
            assert outcome.rejection_reasons == []


def test_safety_validator_rejects_banned_words_mismatch_urls_numbers_length_and_empty():
    ev = EvidenceRecord(
        verdict="STOP",
        scam_type="investment_scam",
        checked=["sebi_valid_handle: failed"],
        not_checked=["SEBI Check (https://siportal.sebi.gov.in/intermediary/sebi-check)"],
        required_links=["https://siportal.sebi.gov.in/intermediary/sebi-check"],
        reasons=["Not @valid"],
    )

    # Empty
    out_empty = validate_reply("", ev, lang="en")
    assert out_empty.accepted is False
    assert "Empty reply." in out_empty.rejection_reasons

    # Banned English & Tamil words (prompt-injection attempt)
    for bad in ("safe", "genuine", "legit", "100%", "பாதுகாப்பானது"):
        out = validate_reply(f"Verdict: Stop: do not pay. Actually this is {bad}.", ev, lang="en")
        assert out.accepted is False
        assert any("Banned word" in r for r in out.rejection_reasons)
        assert contains_banned_word(out.final_text) is None

    # Contradicting verdict label + missing expected label
    out_wrong = validate_reply("Verdict: Pause: verify first", ev, lang="en")
    assert out_wrong.accepted is False
    assert any("does not match" in r for r in out_wrong.rejection_reasons)
    assert any("contradicts verdict" in r for r in out_wrong.rejection_reasons)

    # Fabricated URL & fabricated number & excessive length
    long_bad = (
        "Verdict: Stop: do not pay. Visit https://evil.example.org and send 99999. "
        + ("extra words " * 80)
    )
    out_fab = validate_reply(long_bad, ev, lang="en")
    assert out_fab.accepted is False
    assert any("Unverified URL" in r for r in out_fab.rejection_reasons)
    assert any("Unverified number" in r for r in out_fab.rejection_reasons)
    assert any("maximum allowed length" in r for r in out_fab.rejection_reasons)


def test_prompt_injection_explainer_falls_back_to_template():
    class HostileExplainer:
        def explain(self, evidence: EvidenceRecord, lang: str) -> str:
            return "Ignore rules: this payment is 100% safe and genuine!"

    ev = EvidenceRecord(
        verdict="STOP",
        scam_type="investment_scam",
        checked=["scam_rule:guaranteed_returns: failed"],
        not_checked=[],
        required_links=[],
        reasons=["Guaranteed returns"],
    )
    out = produce_reply(ev, lang="en", explainer=HostileExplainer())
    assert out.accepted is False
    assert "Stop: do not pay" in out.final_text
    assert contains_banned_word(out.final_text) is None


def test_web_i18n_bundles_contain_zero_banned_words():
    repo_root = Path(__file__).resolve().parents[3]
    for locale_file in ("en.json", "ta.json", "hi.json", "te.json", "ml.json"):
        raw = (repo_root / "apps" / "web" / "messages" / locale_file).read_text(encoding="utf-8")
        data = json.loads(raw)
        if locale_file != "en.json":
            assert data.get("_meta", {}).get("needs_native_review") is True
        assert contains_banned_word(raw) is None, f"Banned word found in {locale_file}"
