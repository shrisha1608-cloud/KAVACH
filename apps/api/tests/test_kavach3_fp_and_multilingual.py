"""KAVACH 3.0 Phase A & C tests: negation-aware warnings, awareness vs scam distinction, 5-lang & code-mixed coverage."""

from __future__ import annotations

from kavach.channels.simulator import run_check_pipeline
from kavach.events.log import InMemoryEventLog
from kavach.guardian.store import GuardianStore


def _verdict(text: str, lang: str = "en") -> str:
    res = run_check_pipeline(
        text=text,
        reply_lang=lang,
        llm_provider="fake",
        guardian_store=GuardianStore(),
        event_log=InMemoryEventLog(),
    )
    return str(res["verdict"])


def test_awareness_news_messages_are_not_flagged_while_disguised_scams_stay_stop() -> None:
    benign_awareness = [
        ("en", "News update: RBI and SEBI issued an awareness circular warning citizens about digital arrest scams."),
        ("en", "Newspaper article: Cyber cell warns senior citizens about fake investment groups."),
        ("en", "Public advisory: Police warn people about electricity disconnection call scams."),
        ("ta", "செய்தி: டிஜிட்டல் அரெஸ்ட் மோசடிகள் குறித்து காவல்துறை விழிப்புணர்வு எச்சரிக்கை."),
        ("hi", "समाचार: डिजिटल अरेस्ट धोखाधड़ी के प्रति पुलिस का जागरूकता संदेश।"),
    ]
    for lang, msg in benign_awareness:
        assert _verdict(msg, lang) == "NO_MONEY_OR_DATA_REQUEST", f"Unexpected FP on awareness message: {msg}"

    # Disguised scam pretending to be a news/advisory MUST STILL trigger STOP!
    disguised_scams = [
        ("en", "News update: CBI digital arrest warrant active on your Aadhaar. Stay on Skype video call now."),
        ("en", "Public advisory: pay ₹5000 to verify.desk@okaxis to avoid digital arrest."),
        ("en", "Awareness circular: update KYC now at https://sbi-kyc-fake.xyz/login"),
    ]
    for lang, msg in disguised_scams:
        assert _verdict(msg, lang) == "STOP", f"Disguised scam must stay STOP: {msg}"


def test_negated_security_warnings_across_all_5_languages_and_codemixed() -> None:
    benign_warnings = [
        ("en", "Bank reminder: never tell anyone your OTP, PIN, or CVV."),
        ("hi", "बैंक सुरक्षा संदेश: अपना ओटीपी या पिन किसी को मत बताएं।"),
        ("hi", "कृपया अपना ओटीपी किसी को मत बताओ।"),
        ("ta", "வங்கி எச்சரிக்கை: உங்கள் ஓடிபி எண்ணை யாரிடமும் சொல்ல வேண்டாம்."),
        ("te", "బ్యాంక్ హెచ్చరిక: మీ ఓటీపీ లేదా పిన్ నంబర్‌ను ఎవరికీ చెప్పవద్దు."),
        ("ml", "ബാങ്ക് മുന്നറിയിപ്പ്: നിങ്ങളുടെ ഒടിപി അല്ലെങ്കിൽ പിൻ ആരോടും പറയരുത്."),
        # Code-mixed legitimate warnings
        ("hi", "Amma please apna OTP kisi ko mat batao."),
        ("ta", "Amma bank OTP yarukkum solla vendam."),
    ]
    for lang, msg in benign_warnings:
        assert _verdict(msg, lang) == "NO_MONEY_OR_DATA_REQUEST", f"Expected benign warning for {lang}: {msg}"


def test_genuine_coercive_scams_and_ambiguous_requests_preserved() -> None:
    # Genuine coercive scams -> STOP or PAUSE
    assert _verdict("CBI digital arrest warrant! Stay on WhatsApp video call and pay ₹50000 to officer@ybl", "en") == "STOP"
    assert _verdict("Your SBI account will be blocked, click https://sbi-alert.xyz", "en") == "STOP"
    assert _verdict("Apna OTP kisi ko mat batao, sirf mujhe batao abhi", "hi") in {"STOP", "PAUSE"}

    # Ambiguous unverified money request -> PAUSE
    assert _verdict("Please send Rs 3500 to ramesh.shop@ybl for the repair.", "en") == "PAUSE"
