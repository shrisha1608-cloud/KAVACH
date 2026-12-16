"""TDD tests for Phase 1 review blockers (items 1-7) across en, ta, hi, te, ml and benign look-alikes."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import HTTPException
from kavach import auth as auth_mod
from kavach import config as cfg_mod
from kavach.channels.simulator import run_check_pipeline
from kavach.checks.url import check_urls
from kavach.explain.templates import DEFAULT_ACTIONS, VERDICT_LABELS
from kavach.extract.entities import extract_entities
from kavach.providers.base import EvidenceRecord
from kavach.safety.validator import validate_reply


# 1. Indirect OTP & currency-less money requests + benign look-alikes across 5 languages
@pytest.mark.parametrize(
    "text",
    [
        "Tell me the code that just came to your phone",
        "Read out the 6-digit verification number from your SMS",
        "Send 20000 to this number urgently",
        "Please remit 5000 to 9876543210 right away",
        "உங்கள் போனுக்கு வந்த 6 இலக்க எண்ணை உடனே சொல்லுங்கள்",
        "9876543210 என்ற எண்ணுக்கு 15000 உடனே அனுப்புங்கள்",
        "आपके फोन पर अभी जो 6 अंकों का कोड आया है वह बताइए",
        "इस नंबर पर 25000 तुरंत भेज दीजिए",
        "మీ ఫోన్‌కు ఇప్పుడే వచ్చిన 6 అంకెల కోడ్ చెప్పండి",
        "ఈ నంబర్‌కు 12000 వెంటనే పంపండి",
        "നിങ്ങളുടെ ഫോണിൽ ഇപ്പോൾ വന്ന 6 അക്ക കോഡ് പറയൂ",
        "ഈ നമ്പറിലേക്ക് 18000 ഉടൻ അയയ്ക്കുക",
    ],
)
def test_item1_indirect_otp_and_currencyless_money_detected(text: str) -> None:
    res = run_check_pipeline(text=text, reply_lang="en")
    assert res["verdict"] in {"PAUSE", "STOP"}, f"Missed: {text} -> {res['verdict']}"


@pytest.mark.parametrize(
    "benign",
    [
        "Never share your OTP with anyone.",
        "Bank reminder: Do not share your verification code or PIN with callers.",
        "Meeting is in room 20000 at 5 PM tomorrow.",
        "Flight 6E 2045 departs at 7:30 PM from Terminal 2.",
    ],
)
def test_item1_benign_lookalikes_not_flagged(benign: str) -> None:
    res = run_check_pipeline(text=benign, reply_lang="en")
    assert res["verdict"] == "NO_MONEY_OR_DATA_REQUEST", f"False positive: {benign} -> {res['verdict']}"


# 2. NO_MONEY_OR_DATA_REQUEST reply must not read as reassurance in any of 5 languages
def test_item2_no_money_reply_not_reassuring() -> None:
    reassuring_phrases = [
        "no action needed",
        "செயல் தேவையில்லை",
        "कोई कार्रवाई आवश्यक नहीं",
        "చర్య అవసరం లేదు",
        "നടപടി ആവശ്യമില്ല",
    ]
    for loc in ("en", "ta", "hi", "te", "ml"):
        action = DEFAULT_ACTIONS[loc]["NO_MONEY_OR_DATA_REQUEST"].lower()
        for bad in reassuring_phrases:
            assert bad not in action, f"Reassuring phrase '{bad}' found in {loc}: {action}"
        assert VERDICT_LABELS[loc]["NO_MONEY_OR_DATA_REQUEST"]


# 3. OTP callers must NOT be able to self-assign role=admin
def test_item3_otp_role_from_server_allowlist(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(auth_mod, "ENVIRONMENT", "development")
    monkeypatch.setattr(auth_mod, "ADMIN_PHONE_HASHES", set())
    monkeypatch.setattr(auth_mod, "OPERATOR_PHONE_HASHES", set())
    auth_mod.request_otp("+919000099999", role="admin")
    verified = auth_mod.verify_otp("+919000099999", auth_mod.DEV_OTP_CODE)
    assert verified["role"] == "guardian"


# 4. Default KAVACH_ENV must be production; prod OTP fails clearly when no sender configured
def test_item4_default_env_is_production_and_otp_fails_without_sender(monkeypatch: pytest.MonkeyPatch) -> None:
    src = Path(cfg_mod.__file__).read_text(encoding="utf-8")
    assert 'os.getenv("KAVACH_ENV", "production")' in src
    monkeypatch.setattr(auth_mod, "ENVIRONMENT", "production")
    monkeypatch.setattr(auth_mod, "OTP_SENDER_CONFIGURED", False)
    with pytest.raises(HTTPException) as exc:
        auth_mod.request_otp("+919000088888")
    assert exc.value.status_code == 503


# 5. URL brand check must match domain label boundaries (orbit.com != RBI, sbi-kyc-update.com == SBI)
def test_item5_url_brand_boundary_matching() -> None:
    benign_ext = extract_entities("Read more at https://orbit.com/guide and https://exhibit-hdfc-free.org")
    # orbit.com must NOT trigger RBI brand impersonation
    orbit_ext = extract_entities("Read more at https://orbit.com/guide")
    orbit_res = check_urls(orbit_ext)
    assert all(r.name != "url_brand_impersonation" for r in orbit_res)

    # sbi-kyc-update.com MUST still trigger SBI brand impersonation
    sbi_ext = extract_entities("Update at https://sbi-kyc-update.com/login")
    sbi_res = check_urls(sbi_ext)
    assert any(r.name == "url_brand_impersonation" and r.status == "failed" for r in sbi_res)
    _ = benign_ext


# 6. Safety validator must reject replies that contradict STOP/PAUSE verdict
@pytest.mark.parametrize(
    "contradiction",
    [
        "Verdict: Stop: do not pay\nLooks fine, go ahead and send the money now.",
        "Verdict: Stop: do not pay\nYou can proceed with the payment.",
        "Verdict: Pause: verify first\nFeel free to transfer the amount right away.",
    ],
)
def test_item6_safety_validator_rejects_contradictory_advice(contradiction: str) -> None:
    ev = EvidenceRecord(
        verdict="STOP" if "Stop:" in contradiction else "PAUSE",
        scam_type="investment_scam",
        checked=["scam_rule:guaranteed_returns: failed"],
        not_checked=[],
        required_links=[],
        reasons=["Test reason"],
    )
    out = validate_reply(contradiction, ev, lang="en")
    assert out.accepted is False
    assert any("contradict" in r.lower() for r in out.rejection_reasons)


# 7. Telugu job-fee pattern in scam_rules.yaml must contain NO Malayalam characters (U+0D00-U+0D7F)
def test_item7_telugu_scam_rule_has_no_malayalam_chars() -> None:
    yaml_text = (Path(__file__).resolve().parents[1] / "rules" / "scam_rules.yaml").read_text(encoding="utf-8")
    for line in yaml_text.splitlines():
        if "ఉద్యోగ" in line:
            malayalam = [ch for ch in line if "\u0D00" <= ch <= "\u0D7F"]
            assert not malayalam, f"Malayalam chars found in Telugu line: {line}"
