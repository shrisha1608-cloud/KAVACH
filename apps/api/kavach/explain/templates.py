"""Deterministic Tamil and English reply templates for Kavach.

All Tamil strings carry needs_native_review = True until signed off by a native speaker.
Zero banned words ("safe", "பாதுகாப்பானது", "genuine", "legit", "100%") appear anywhere here.
"""

from __future__ import annotations

from kavach.providers.base import EvidenceRecord

TAMIL_NEEDS_NATIVE_REVIEW = True

VERDICT_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "STOP": "Stop: do not pay",
        "PAUSE": "Pause: verify first",
        "PROCEED_AFTER_NAMED_CHECK": "Proceed only after this check",
        "NO_MONEY_OR_DATA_REQUEST": "No payment or personal data requested",
        "CANNOT_READ_INPUT": "Please send a clearer copy",
    },
    "ta": {
        "STOP": "நிறுத்துங்கள்: பணம் அனுப்ப வேண்டாம்",
        "PAUSE": "காத்திருங்கள்: முதலில் சரிபார்க்கவும்",
        "PROCEED_AFTER_NAMED_CHECK": "இந்த சரிபார்ப்புக்குப் பிறகு மட்டும் தொடரவும்",
        "NO_MONEY_OR_DATA_REQUEST": "பணமோ தனிப்பட்ட தகவலோ கேட்கப்படவில்லை",
        "CANNOT_READ_INPUT": "தெளிவான நகலை அனுப்பவும்",
    },
}

DEFAULT_ACTIONS: dict[str, dict[str, str]] = {
    "en": {
        "STOP": (
            "Do not pay. Do not share an OTP or install any app. "
            "Your guardian has been alerted (if you allowed this)."
        ),
        "PAUSE": "Pause and verify the sender directly using an official number or family member.",
        "PROCEED_AFTER_NAMED_CHECK": "Verify the entity on the official link above before paying.",
        "NO_MONEY_OR_DATA_REQUEST": "No action needed now; forward again if they later ask for money or OTP.",
        "CANNOT_READ_INPUT": "Send a clearer screenshot, full link, UPI ID, or phone number.",
    },
    "ta": {
        "STOP": (
            "பணம் அனுப்ப வேண்டாம். OTP பகிர வேண்டாம், எந்த செயலியையும் நிறுவ வேண்டாம். "
            "நீங்கள் அனுமதித்திருந்தால் உங்கள் பாதுகாவலருக்கு எச்சரிக்கை அனுப்பப்பட்டுள்ளது."
        ),
        "PAUSE": "இப்போது நிறுத்தி, அதிகாரப்பூர்வ எண் அல்லது குடும்ப உறுப்பினர் மூலம் முதலில் சரிபார்க்கவும்.",
        "PROCEED_AFTER_NAMED_CHECK": "பணம் அனுப்பும் முன் மேலே உள்ள அதிகாரப்பூர்வ இணைப்பில் சரிபார்க்கவும்.",
        "NO_MONEY_OR_DATA_REQUEST": "இப்போது செயல் தேவையில்லை; பின்னர் பணம் அல்லது OTP கேட்டால் மீண்டும் அனுப்பவும்.",
        "CANNOT_READ_INPUT": "தெளிவான ஸ்கிரீன்ஷாட், முழு இணைப்பு, UPI ID அல்லது தொலைபேசி எண்ணை அனுப்பவும்.",
    },
}


def render_template(evidence: EvidenceRecord, lang: str = "en") -> str:
    """Render a deterministic, safety-compliant reply in EN or TA."""
    loc = "ta" if lang == "ta" else "en"
    label = VERDICT_LABELS[loc][evidence.verdict]
    checked_str = "; ".join(evidence.checked) if evidence.checked else (
        "எதுவும் இல்லை" if loc == "ta" else "None"
    )
    not_checked_str = "; ".join(evidence.not_checked) if evidence.not_checked else (
        "எதுவும் இல்லை" if loc == "ta" else "None"
    )
    action = DEFAULT_ACTIONS[loc][evidence.verdict]
    if evidence.verdict == "PROCEED_AFTER_NAMED_CHECK" and evidence.required_links:
        link = evidence.required_links[0]
        if loc == "ta":
            action = f"பணம் அனுப்பும் முன் {link} இணைப்பில் சரிபார்க்கவும்."
        else:
            action = f"Verify on {link} before paying."

    if loc == "ta":
        return (
            f"முடிவு: {label}\n"
            f"நான் சரிபார்த்தவை: {checked_str}\n"
            f"சரிபார்க்க முடியாதவை: {not_checked_str}\n"
            f"இப்போது செய்ய வேண்டியது: {action}"
        )
    return (
        f"Verdict: {label}\n"
        f"I checked: {checked_str}\n"
        f"I could not check: {not_checked_str}\n"
        f"What to do now: {action}"
    )
