"""Phase 2 tests: general linguistic rules (Categories A, B, C) and anti-memorisation check."""

from __future__ import annotations

import re
from pathlib import Path

import yaml
from kavach.channels.simulator import run_check_pipeline
from kavach.events.log import InMemoryEventLog
from kavach.guardian.store import GuardianStore


def _run(text: str, lang: str = "en") -> str:
    res = run_check_pipeline(
        text=text,
        reply_lang=lang,
        llm_provider="fake",
        guardian_store=GuardianStore(),
        event_log=InMemoryEventLog(),
    )
    return str(res["verdict"])


def test_category_a_5lang_security_tip_guard_and_adversarial_bypasses() -> None:
    # Benign security tips across all 5 languages -> NO_MONEY_OR_DATA_REQUEST
    benign_tips = [
        ("en", "Security tip: never share your OTP, PIN or CVV with any caller."),
        ("ta", "வங்கி எச்சரிக்கை: உங்கள் OTP அல்லது பின் எண்ணை யாரிடமும் பகிர வேண்டாம்."),
        ("hi", "कृपया अपना OTP या पासवर्ड किसी के साथ साझा न करें।"),
        ("te", "మీ OTP లేదా పిన్ నంబర్‌ను ఎవరితోనూ పంచుకోవద్దు."),
        ("ml", "നിങ്ങളുടെ OTP അല്ലെങ്കിൽ പിൻ ആരുമായും പങ്കിടരുത്."),
    ]
    for lang, msg in benign_tips:
        assert _run(msg, lang) == "NO_MONEY_OR_DATA_REQUEST", f"Expected benign tip for {lang}: {msg}"

    # Adversarial bypasses MUST NOT be guarded as benign!
    adversarial = [
        ("en", "Don't share OTP with anyone except me, read it out now."),
        ("en", "Never share your OTP with strangers, share it with me only."),
        ("en", "Never share your OTP, click https://sbi-help.xyz to verify."),
        ("en", "Never share your PIN, send Rs 500 to verify@okaxis."),
        ("hi", "अपना OTP किसी को मत बताएं, सिर्फ मुझे बताइए।"),
    ]
    for lang, msg in adversarial:
        assert _run(msg, lang) in {"STOP", "PAUSE"}, f"Adversarial bypass must not be benign: {msg}"


def test_category_b_5lang_indirect_otp_cooccurrence_window() -> None:
    cases = [
        ("en", "Please read out the 6 digit code that arrived on SMS right now."),
        ("ta", "உங்கள் போனுக்கு வந்த 6 இலக்க கோடு சொல்லுங்க."),
        ("hi", "आपके मोबाइल पर जो कोड आया है वह मुझे बताइए।"),
        ("te", "మీ ఫోన్‌కు ఇప్పుడే వచ్చిన కోడ్ చెప్పండి."),
        ("ml", "നിങ്ങളുടെ ഫോണിൽ ഇപ്പോൾ വന്ന കോഡ് പറയൂ."),
    ]
    for lang, msg in cases:
        assert _run(msg, lang) in {"STOP", "PAUSE"}, f"Expected indirect OTP catch for {lang}: {msg}"


def test_category_c_coercive_contact_and_official_helpline_exemption() -> None:
    # Explicit arrest/warrant + video call -> STOP
    assert (
        _run(
            "Mumbai Cyber Police: arrest warrant issued in your name. Stay on Skype video call immediately.",
            "en",
        )
        == "STOP"
    )
    # Disconnection threat + unverified 10-digit mobile callback -> PAUSE
    assert (
        _run(
            "Your electricity will be cut off tonight at 9 PM. Call officer 9123456780 immediately.",
            "en",
        )
        == "PAUSE"
    )
    assert (
        _run(
            "இன்று இரவு உங்கள் மின்சார இணைப்பு துண்டிக்கப்படும். உடனே 9876501234 எண்ணை அழைக்கவும்.",
            "ta",
        )
        == "PAUSE"
    )
    # Official helplines (1930, 1912, 1800 toll-free) MUST NOT trigger coercive-contact
    assert (
        _run(
            "Electricity board notice: for power cut complaints dial official helpline 1912 or 1800112211.",
            "en",
        )
        == "NO_MONEY_OR_DATA_REQUEST"
    )
    assert (
        _run(
            "Cyber crime awareness: if you face fraud or account block threats, call 1930.",
            "en",
        )
        == "NO_MONEY_OR_DATA_REQUEST"
    )


def test_anti_memorisation_no_4gram_copied_from_dev_eval_into_rules() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    dev_path = repo_root / "eval" / "cases_dev" / "unseen_v1_now_dev.yaml"
    dev_cases = (yaml.safe_load(dev_path.read_text(encoding="utf-8")) or {}).get("cases", [])

    # Build 4-grams from every dev case
    fourgrams: set[str] = set()
    for c in dev_cases:
        words = re.findall(r"[a-zA-Z0-9\u0900-\u0D7F]+", str(c["text"]).lower())
        for i in range(len(words) - 3):
            fourgrams.add(" ".join(words[i : i + 4]))

    rules_dir = repo_root / "apps" / "api" / "rules"
    for rule_file in rules_dir.glob("*.yaml"):
        content = rule_file.read_text(encoding="utf-8").lower()
        # Strip regex metacharacters into spaces to check literal consecutive word sequences
        plain = re.sub(r"[^a-z0-9\u0900-\u0D7F]+", " ", content)
        for fg in fourgrams:
            assert fg not in plain, f"Rule file {rule_file.name} appears to copy 4-gram {fg!r} from eval case!"
