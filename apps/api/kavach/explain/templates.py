"""Deterministic 5-language reply templates for Kavach (en, ta, hi, te, ml).

All non-English strings carry needs_native_review = True until signed off by native speakers.
Zero banned words appear in any template.
"""

from __future__ import annotations

from kavach.providers.base import EvidenceRecord

NON_ENGLISH_NEEDS_NATIVE_REVIEW = True
SUPPORTED_LOCALES = ("en", "ta", "hi", "te", "ml")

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
    "hi": {
        "STOP": "रोकिए: भुगतान न करें",
        "PAUSE": "ठहरिए: पहले जाँच करें",
        "PROCEED_AFTER_NAMED_CHECK": "यह जाँच करने के बाद ही आगे बढ़ें",
        "NO_MONEY_OR_DATA_REQUEST": "पैसे या निजी जानकारी की माँग नहीं है",
        "CANNOT_READ_INPUT": "कृपया साफ़ कॉपी भेजें",
    },
    "te": {
        "STOP": "నిలిపివేయండి: డబ్బు చెల్లించవద్దు",
        "PAUSE": "ఆగండి: ముందు ధృవీకరించండి",
        "PROCEED_AFTER_NAMED_CHECK": "ఈ తనిఖీ తర్వాత మాత్రమే కొనసాగండి",
        "NO_MONEY_OR_DATA_REQUEST": "డబ్బు లేదా వ్యక్తిగత సమాచారం అడగలేదు",
        "CANNOT_READ_INPUT": "దయచేసి స్పష్టమైన కాపీ పంపండి",
    },
    "ml": {
        "STOP": "നിർത്തുക: പണം അയയ്ക്കരുത്",
        "PAUSE": "കാത്തിരിക്കുക: ആദ്യം പരിശോധിക്കുക",
        "PROCEED_AFTER_NAMED_CHECK": "ഈ പരിശോധനയ്ക്ക് ശേഷം മാത്രം തുടരുക",
        "NO_MONEY_OR_DATA_REQUEST": "പണമോ വ്യക്തിഗത വിവരങ്ങളോ ചോദിച്ചിട്ടില്ല",
        "CANNOT_READ_INPUT": "ദയവായി വ്യക്തമായ പകർപ്പ് അയയ്ക്കുക",
    },
}

FIELD_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "verdict": "Verdict",
        "checked": "I checked",
        "not_checked": "I could not check",
        "do_now": "What to do now",
        "none": "None",
    },
    "ta": {
        "verdict": "முடிவு",
        "checked": "நான் சரிபார்த்தவை",
        "not_checked": "சரிபார்க்க முடியாதவை",
        "do_now": "இப்போது செய்ய வேண்டியது",
        "none": "எதுவும் இல்லை",
    },
    "hi": {
        "verdict": "निर्णय",
        "checked": "मैंने जाँचा",
        "not_checked": "जाँच नहीं हो सकी",
        "do_now": "अभी क्या करें",
        "none": "कोई नहीं",
    },
    "te": {
        "verdict": "నిర్ణయం",
        "checked": "నేను తనిఖీ చేసినవి",
        "not_checked": "తనిఖీ చేయలేనివి",
        "do_now": "ఇప్పుడు చేయాల్సింది",
        "none": "ఏదీ లేదు",
    },
    "ml": {
        "verdict": "തീരുമാനം",
        "checked": "ഞാൻ പരിശോധിച്ചത്",
        "not_checked": "പരിശോധിക്കാൻ കഴിയാത്തത്",
        "do_now": "ഇപ്പോൾ ചെയ്യേണ്ടത്",
        "none": "ഒന്നുമില്ല",
    },
}

DEFAULT_ACTIONS: dict[str, dict[str, str]] = {
    "en": {
        "STOP": "Do not pay. Do not share an OTP or install any app. Your guardian has been alerted (if you allowed this).",
        "PAUSE": "Pause and verify the sender directly using an official number or family member.",
        "PROCEED_AFTER_NAMED_CHECK": "Verify the entity on the official link above before paying.",
        "NO_MONEY_OR_DATA_REQUEST": (
            "We did not spot a payment or personal-data request in this text, and we could not verify the sender. "
            "Forward again if they later ask for money, a code, or a link."
        ),
        "CANNOT_READ_INPUT": "Send a clearer screenshot, full link, UPI ID, or phone number.",
    },
    "ta": {
        "STOP": "பணம் அனுப்ப வேண்டாம். OTP பகிர வேண்டாம், எந்த செயலியையும் நிறுவ வேண்டாம். நீங்கள் அனுமதித்திருந்தால் உங்கள் பாதுகாவலருக்கு எச்சரிக்கை அனுப்பப்பட்டுள்ளது.",
        "PAUSE": "இப்போது நிறுத்தி, அதிகாரப்பூர்வ எண் அல்லது குடும்ப உறுப்பினர் மூலம் முதலில் சரிபார்க்கவும்.",
        "PROCEED_AFTER_NAMED_CHECK": "பணம் அனுப்பும் முன் மேலே உள்ள அதிகாரப்பூர்வ இணைப்பில் சரிபார்க்கவும்.",
        "NO_MONEY_OR_DATA_REQUEST": (
            "இந்த செய்தியில் பணம் அல்லது தனிப்பட்ட தகவல் கோரிக்கை கண்டறியப்படவில்லை; "
            "அனுப்புநரை சரிபார்க்க முடியவில்லை. பின்னர் பணம், குறியீடு அல்லது இணைப்பு கேட்டால் மீண்டும் அனுப்பவும்."
        ),
        "CANNOT_READ_INPUT": "தெளிவான ஸ்கிரீன்ஷாட், முழு இணைப்பு, UPI ID அல்லது தொலைபேசி எண்ணை அனுப்பவும்.",
    },
    "hi": {
        "STOP": "भुगतान न करें। OTP साझा न करें और कोई ऐप इंस्टॉल न करें। यदि आपने अनुमति दी है, तो आपके अभिभावक को अलर्ट भेजा गया है।",
        "PAUSE": "ठहरें और आधिकारिक नंबर या परिवार के सदस्य के माध्यम से पहले जाँच करें।",
        "PROCEED_AFTER_NAMED_CHECK": "भुगतान से पहले ऊपर दिए गए आधिकारिक लिंक पर जाँच करें।",
        "NO_MONEY_OR_DATA_REQUEST": (
            "इस संदेश में पैसे या निजी जानकारी की माँग नहीं दिखी, पर भेजने वाले की पुष्टि नहीं हो सकी। "
            "बाद में पैसे, कोड या लिंक माँगें तो फिर भेजें।"
        ),
        "CANNOT_READ_INPUT": "कृपया स्पष्ट स्क्रीनशॉट, पूरा लिंक, UPI ID या फ़ोन नंबर भेजें।",
    },
    "te": {
        "STOP": "డబ్బు చెల్లించవద్దు. OTP పంచుకోవద్దు, ఏ యాప్ ఇన్‌స్టాల్ చేయవద్దు. మీరు అనుమతిస్తే మీ సంరక్షకుడికి అలర్ట్ పంపబడింది.",
        "PAUSE": "ఆగి, అధికారిక నంబర్ లేదా కుటుంబ సభ్యుల ద్వారా ముందు ధృవీకరించండి.",
        "PROCEED_AFTER_NAMED_CHECK": "చెల్లించే ముందు పైన ఉన్న అధికారిక లింక్‌లో తనిఖీ చేయండి.",
        "NO_MONEY_OR_DATA_REQUEST": (
            "ఈ సందేశంలో డబ్బు లేదా వ్యక్తిగత సమాచారం అడిగినట్లు కనిపించలేదు, "
            "కానీ పంపినవారిని ధృవీకరించలేకపోయాము. తర్వాత డబ్బు, కోడ్ లేదా లింక్ అడిగితే మళ్లీ పంపండి."
        ),
        "CANNOT_READ_INPUT": "దయచేసి స్పష్టమైన స్క్రీన్‌షాట్, పూర్తి లింక్, UPI ID లేదా ఫోన్ నంబర్ పంపండి.",
    },
    "ml": {
        "STOP": "പണം അയയ്ക്കരുത്. OTP പങ്കുവെക്കരുത്, ഒരു ആപ്പും ഇൻസ്റ്റാൾ ചെയ്യരുത്. നിങ്ങൾ അനുമതി നൽകിയിട്ടുണ്ടെങ്കിൽ രക്ഷിതാവിന് മുന്നറിയിപ്പ് അയച്ചിട്ടുണ്ട്.",
        "PAUSE": "കാത്തിരിക്കുക, ഔദ്യോഗിക നമ്പർ വഴിയോ കുടുംബാംഗം വഴിയോ ആദ്യം പരിശോധിക്കുക.",
        "PROCEED_AFTER_NAMED_CHECK": "പണം അയയ്ക്കുന്നതിന് മുമ്പ് മുകളിലുള്ള ഔദ്യോഗിക ലിങ്കിൽ പരിശോധിക്കുക.",
        "NO_MONEY_OR_DATA_REQUEST": (
            "ഈ സന്ദേശത്തിൽ പണമോ വ്യക്തിഗത വിവരങ്ങളോ ചോദിച്ചതായി കണ്ടില്ല, "
            "പക്ഷേ അയച്ചയാളെ സ്ഥിരീകരിക്കാൻ കഴിഞ്ഞില്ല. പിന്നീട് പണം, കോഡ്, അല്ലെങ്കിൽ ലിങ്ക് ചോദിച്ചാൽ വീണ്ടും അയയ്ക്കുക."
        ),
        "CANNOT_READ_INPUT": "വ്യക്തമായ സ്ക്രീൻഷോട്ട്, പൂർണ്ണ ലിങ്ക്, UPI ID അല്ലെങ്കിൽ ഫോൺ നമ്പർ അയയ്ക്കുക.",
    },
}

NO_GUARANTEE_LINES: dict[str, str] = {
    "en": "A freeze is not guaranteed, but fast reporting improves the chance.",
    "ta": "பணம் திரும்பக் கிடைக்கும் என்று உறுதி இல்லை; விரைவாகப் புகார் செய்தால் வாய்ப்பு அதிகம்.",
    "hi": "पैसा वापस मिलने की गारंटी नहीं है, पर जल्दी शिकायत करने से संभावना बढ़ती है।",
    "te": "డబ్బు తిరిగి వస్తుందని హామీ లేదు, కానీ త్వరగా ఫిర్యాదు చేస్తే అవకాశం పెరుగుతుంది.",
    "ml": "പണം തിരികെ ലഭിക്കുമെന്ന് ഉറപ്പില്ല, എന്നാൽ വേഗത്തിൽ പരാതിപ്പെട്ടാൽ സാധ്യത കൂടും.",
}


VERDICT_EMOJIS: dict[str, str] = {
    "STOP": "🛑",
    "PAUSE": "⏸️",
    "PROCEED_AFTER_NAMED_CHECK": "✅",
    "NO_MONEY_OR_DATA_REQUEST": "ℹ️",
    "CANNOT_READ_INPUT": "⏸️",
}

STOP_COMPREHENSION_PROMPTS: dict[str, str] = {
    "en": "Reply 1 = I will not pay, 2 = I already paid, 3 = call my family",
    "ta": "பதில்: 1 = பணம் அனுப்ப மாட்டேன், 2 = ஏற்கனவே அனுப்பிவிட்டேன், 3 = குடும்பத்தை அழைக்கவும்",
    "hi": "जवाब दें: 1 = पैसे नहीं भेजूँगा, 2 = पैसे भेज दिए, 3 = परिवार को कॉल करें",
    "te": "జవాబు: 1 = డబ్బు పంపను, 2 = ఇప్పటికే పంపాను, 3 = కుటుంబానికి కాల్ చేయండి",
    "ml": "മറുപടി: 1 = പണം അയയ്ക്കില്ല, 2 = ഇതിനകം അയച്ചു, 3 = കുടുംബത്തെ വിളിക്കുക",
}


def render_template(evidence: EvidenceRecord, lang: str = "en", explanation: str = "") -> str:
    """Render a short, senior-friendly reply (<= 3 short lines + 1 action) with emoji verdict anchor first."""
    loc = lang if lang in SUPPORTED_LOCALES else "en"
    f = FIELD_LABELS[loc]
    emoji = VERDICT_EMOJIS.get(evidence.verdict, "⏸️")
    label = VERDICT_LABELS[loc][evidence.verdict]
    checked_str = "; ".join(evidence.checked[:2]) if evidence.checked else f["none"]
    not_checked_str = "; ".join(evidence.not_checked[:2]) if evidence.not_checked else f["none"]
    action = DEFAULT_ACTIONS[loc][evidence.verdict]
    if evidence.verdict == "PROCEED_AFTER_NAMED_CHECK" and evidence.required_links:
        link = evidence.required_links[0]
        action = f"{action} ({link})"

    # Verdict word comes first with emoji anchor; max 3 short lines + 1 clear action line
    lines = [f"{emoji} {label}"]
    if explanation.strip():
        lines.append(explanation.strip())
    else:
        lines.append(f"{f['checked']}: {checked_str}")
        lines.append(f"{f['not_checked']}: {not_checked_str}")
    lines.append(f"{f['do_now']}: {action}")
    return "\n".join(lines)
