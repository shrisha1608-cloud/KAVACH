"""Deterministic extraction of financial fraud entities, money/credential intent, and general linguistic signals."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from urllib.parse import urlparse

import yaml

from kavach.config import RULES_DIR

# Supports Unicode handles so homoglyph attacks (e.g. Cyrillic 'а' in @vаlid) are captured!
_UPI_RE = re.compile(r"([a-zA-Z0-9._-]{2,64}@[^\s,;:\"'()<>]{2,36})")
_EMAIL_TLDS = {"com", "in", "org", "net", "edu", "gov", "co", "io"}
_PHONE_RE = re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)")
_URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
_APK_RE = re.compile(r"\b[\w.-]+\.apk(?:\.\w+)?\b", re.IGNORECASE)
_AMOUNT_RE = re.compile(
    r"(?:₹|rs\.?|inr|rupees|ரூ\.?|रु\.?|రూ\.?|രൂ\.?)\s*\d[\d,]*(?:\.\d+)?",
    re.IGNORECASE,
)
_REGULATOR_RE = re.compile(
    r"\b(SEBI|RBI|TRAI|CBI|ED|Income\s+Tax|Customs|Cyber\s+Police|SBI|HDFC|ICICI|NPCI)\b",
    re.IGNORECASE,
)
_RETURN_RE = re.compile(
    r"(\d+(?:\.\d+)?\s*%\s*(?:daily|per\s+day|weekly|monthly|guaranteed|assured|return)"
    r"|guaranteed\s+returns?|double\s+your\s+money"
    r"|தினசரி\s+லாபம்|உறுதியான\s+லாபம்|दैनिक\s+लाभ|रोजाना\s+\d+%|రోజువారీ\s+లాభం|ദിവസേന\s+ലാഭം)",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Phase 2 General Linguistic Classes (verb class + object class, window N=8)
# Window N=8 chosen on dev data: Indic SOV places 2-6 modifier/auxiliary tokens
# between the credential object and sentence-final imperative verb.
# ---------------------------------------------------------------------------
INDIRECT_OTP_TOKEN_WINDOW = 8

_TOKEN_RE = re.compile(r"[\w\u0900-\u0D7F]+", re.UNICODE)

_CRED_OBJECT_STEMS = (
    "otp",
    "pin",
    "cvv",
    "password",
    "passcode",
    "code",
    "ஓடிபி",
    "கோடு",
    "குறியீடு",
    "பின்",
    "கடவுச்சொல்",
    "ओटीपी",
    "कोड",
    "पिन",
    "पासवर्ड",
    "ఓటీపీ",
    "కోడ్",
    "పిన్",
    "పాస్",
    "ഒടിപി",
    "കോഡ്",
    "പിൻ",
    "പാസ്",
)

_CODE_OBJECT_STEMS = (
    "otp",
    "code",
    "passcode",
    "ஓடிபி",
    "கோடு",
    "குறியீடு",
    "ओटीपी",
    "कोड",
    "ఓటీపీ",
    "కోడ్",
    "ഒടിപി",
    "കോഡ്",
)

_PROHIBITION_RE = re.compile(
    r"(?i)(never\s+(?:share|reveal|give|tell|disclose|ask\s+you)|do\s+not\s+(?:share|reveal|give|tell|disclose|click)"
    r"|don't\s+(?:share|reveal|give|tell|disclose|click)"
    r"|we\s+will\s+never\s+ask"
    r"|mat\s+(?:batao|bataiye|bhejo|share)|na\s+(?:batao|batayein|bhejo|share|karein)"
    r"|share\s+na\s+karein|click\s+na\s+karein|nahi\s+poochte|kekka\s+maatom"
    r"|share\s+panna\s+koodadhu|solla\s+vendam|anuppa\s+vendam|cheppavaddu|parayaruthu"
    r"|பகிர\s+வேண்டாம்|பகிராதீர்கள்|சொல்ல\s+வேண்டாம்|கேட்க\s+மாட்டார்கள்"
    r"|साझा\s+न\s+करें|शेयर\s+न\s+करें|मत\s+बताएं|न\s+बताएं|मत\s+बताओ"
    r"|పంచుకోవద్దు|షేర్\s+చేయవద్దు|చెప్పవద్దు|అడగరు"
    r"|പങ്കിടരുത്|പങ്കുവെക്കരുത്|പറയരുത്)"
)

_NEGATION_PARTICLES = {
    "never",
    "not",
    "don",
    "dont",
    "mat",
    "na",
    "nahi",
    "vendam",
    "मत",
    "न",
    "ना",
    "नहीं",
    "வேண்டாம்",
    "வద్దు",
    "അരുത്",
}

_AWARENESS_REPORTING_RE = re.compile(
    r"(?i)(\b(?:news\s+update|newspaper\s+article|awareness\s+(?:circular|campaign|alert|notice)"
    r"|warning\s+citizens|warned\s+(?:citizens|people|public)|public\s+advisory|cyber\s+safety\s+(?:tip|circular)"
    r"|reminder\s+from\s+your\s+bank"
    r"|(?:rbi|sebi|police|cyber\s+cell)\s+(?:warns|issued|advises))\b"
    r"|செய்தி|விழிப்புணர்வு|போலி\s+செய்திகள்\s+பரவி|பாதுகாப்புக்காகவே"
    r"|समाचार|जागरूकता"
    r"|వార్త|అవగాహన|ముఖ్య\s+సూచన|పూర్తిగా\s+మోసం|అరెస్ట్\s+చేయరు"
    r"|വാർത്ത|ബോധവൽക്കരണം)"
)

_BENIGN_CONFIRMATION_RE = re.compile(
    r"(?i)(\bpassword\s+(?:was\s+)?chang(?:ed|e)\s+successful"
    r"|\bpassword\s+successfully\s+chang(?:ed|e)"
    r"|\bpension\s+credit\s+hui\b"
    r"|\bbooking\s+confirm\s+ho\s+gaya\b"
    r"|\bfixed\s+deposit\b.*\bbranch\b"
    r"|கடவுச்சொல்\s+மாற்றம்\s+வெற்றிகரமாக"
    r"|ஓய்வூதியம்.*வரவு\s+வைக்கப்பட்டுள்ளது"
    r"|చెల్లింపు\s+విజయవంతంగా\s+అందింది)"
)

_ADVERSARIAL_EXCEPTION_RE = re.compile(
    r"(?i)(\bexcept\s+(?:me|us|this|our)\b|\bonly\s+(?:with|to)\s+(?:me|us)\b"
    r"|\bshare\s+(?:it\s+)?with\s+me\b|\btell\s+me\b|\bsend\s+(?:it\s+)?to\s+me\b"
    r"|என்னிடம்\s+மட்டும்|सिर्फ\s+मुझे|నాకు\s+మాత్రమే|എന്നോട്\s+മാത്രം)"
)

_ZERO_WIDTH_RE = re.compile(r"[\u200b\u200c\u200d\ufeff\u00ad]")
_SPACED_LETTERS_RE = re.compile(r"\b(?:[A-Za-z]\s+){2,}[A-Za-z]\b")
_LEET_TOKEN_RE = re.compile(r"\b(?=[A-Za-z0-9]*[A-Za-z])(?=[A-Za-z0-9]*[013457])[A-Za-z0-9]{3,}\b")
_LEET_MAP = {"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t"}
_LEET_SKIP_RE = re.compile(r"(?i)^(?:rs\d+|inr\d+|\d+(?:st|nd|rd|th|pm|am|k|gb|mb)|v\d+|g20|4g|5g|[a-z]{1,2}\d{4,})$")


_URL_OR_UPI_RE = re.compile(r"(https?://[^\s<>\"']+|[a-zA-Z0-9._-]{2,64}@[^\s,;:\"'()<>]{2,36})", re.IGNORECASE)


def normalise_obfuscation(text: str) -> str:
    """Strip zero-width chars, collapse spaced single letters (K Y C -> KYC), and normalise leetspeak outside URLs/UPIs."""
    out = _ZERO_WIDTH_RE.sub("", text)
    out = _SPACED_LETTERS_RE.sub(lambda m: re.sub(r"\s+", "", m.group(0)), out)

    def _deleet(m: re.Match[str]) -> str:
        tok = m.group(0)
        if _LEET_SKIP_RE.match(tok):
            return tok
        letters = sum(1 for c in tok if c.isalpha())
        digits = sum(1 for c in tok if c.isdigit())
        if letters < 2 or digits > letters:
            return tok
        return "".join(_LEET_MAP.get(ch, ch) for ch in tok)

    # Never mutate URLs or UPI handles during leetspeak normalization
    parts = _URL_OR_UPI_RE.split(out)
    for idx in range(0, len(parts), 2):
        parts[idx] = _LEET_TOKEN_RE.sub(_deleet, parts[idx])
    return "".join(parts)


def _normalise_adversarial_text(text: str) -> str:
    """Backward-compatible alias for normalise_obfuscation."""
    return normalise_obfuscation(text)


_IMPERATIVE_ASK_VERBS = (
    "tell",
    "read",
    "give",
    "send",
    "forward",
    "enter",
    "dictate",
    "reply",
    # Romanised Indic code-mixed ask/send verbs (Tanglish/Hinglish/Tenglish/Manglish)
    "sollu",
    "sollunga",
    "anuppu",
    "anuppunga",
    "batao",
    "bataiye",
    "bhejo",
    "bhejiye",
    "cheppu",
    "cheppandi",
    "pampu",
    "pampandi",
    "parayu",
    "ayakkuka",
    # Native Indic imperative ask/send verbs
    "சொல்லுங்க",
    "சொல்லுங்கள்",
    "அனுப்புங்க",
    "அனுப்புங்கள்",
    "கொடுங்க",
    "बताइए",
    "बताओ",
    "बताएं",
    "भेजें",
    "भेजो",
    "दीजिए",
    "చెప్పండి",
    "పంపండి",
    "ఇవ్వండి",
    "പറയൂ",
    "പറയുക",
    "അയയ്ക്കൂ",
    "അയയ്ക്കുക",
    "തരൂ",
)

# Category C: Coercive-contact threat + unverified callback / video-call / secrecy
_COERCIVE_THREAT_RE = re.compile(
    r"(?i)(\b(?:arrest|warrant|digital\s+arrest|fir|legal\s+case|court\s+notice"
    r"|disconnect(?:ed|ion)?|cut\s+off|power\s+cut|account\s+block(?:ed)?|frozen|suspended)\b"
    r"|துண்டிக்கப்படும்|முடக்கப்படும்|கைது|வாரண்ட்"
    r"|कट\s+जाएगी|बंद\s+हो\s+जाएगा|गिरफ्तारी|वारंट"
    r"|బ్లాక్|అరెస్ట్|వారెంట్|కట్\s+అవుతుంది"
    r"|ബ്ലോക്ക്|അറസ്റ്റ്|വാറന്റ്|വിച്ഛേദിക്കപ്പെടും)"
)

_ARREST_WARRANT_RE = re.compile(
    r"(?i)(\b(?:arrest|warrant|digital\s+arrest|fir)\b|கைது|வாரண்ட்|गिरफ्तारी|वारंट|అరెస్ట్|వారెంట్|അറസ്റ്റ്|വാറന്റ്)"
)

_VIDEO_CALL_COERCION_RE = re.compile(
    r"(?i)(\b(?:skype|video\s+call|whatsapp\s+video|stay\s+on\s+(?:video|call)|camera\s+on)\b"
    r"|வீடியோ\s+கால்|वीडियो\s+कॉल|వీడియో\s+కాల్|വീഡിയോ\s+കോൾ)"
)

_SECRECY_COERCION_RE = re.compile(
    r"(?i)(\b(?:don't\s+tell|do\s+not\s+tell|keep\s+(?:this\s+)?confidential|tell\s+no\s+one)\b"
    r"|யாரிடமும்\s+சொல்ல\s+வேண்டாம்|किसी\s+को\s+मत\s+बताना|ఎవరికీ\s+చెప్పవద్దు|ആരോടും\s+പറയരുത്)"
)


@dataclass(frozen=True)
class ExtractedEntity:
    kind: str
    value: str


@dataclass(frozen=True)
class ExtractionResult:
    raw_text: str
    upi_ids: list[str] = field(default_factory=list)
    phones: list[str] = field(default_factory=list)
    urls: list[str] = field(default_factory=list)
    domains: list[str] = field(default_factory=list)
    apks: list[str] = field(default_factory=list)
    amounts: list[str] = field(default_factory=list)
    claimed_orgs: list[str] = field(default_factory=list)
    promised_returns: list[str] = field(default_factory=list)
    pressure_phrases: list[str] = field(default_factory=list)
    money_credential_intent: bool = False
    is_informational_notice: bool = False
    is_awareness_report: bool = False
    readable: bool = True
    low_confidence: bool = False
    low_confidence_reason: str = ""
    coercive_contact_severity: str | None = None

    @property
    def all_entities(self) -> list[ExtractedEntity]:
        out: list[ExtractedEntity] = []
        for u in self.upi_ids:
            out.append(ExtractedEntity("upi", u))
        for p in self.phones:
            out.append(ExtractedEntity("phone", p))
        for u in self.urls:
            out.append(ExtractedEntity("url", u))
        for d in self.domains:
            out.append(ExtractedEntity("domain", d))
        for a in self.apks:
            out.append(ExtractedEntity("apk", a))
        for am in self.amounts:
            out.append(ExtractedEntity("amount", am))
        for o in self.claimed_orgs:
            out.append(ExtractedEntity("regulator", o))
        for r in self.promised_returns:
            out.append(ExtractedEntity("return_claim", r))
        for pr in self.pressure_phrases:
            out.append(ExtractedEntity("deadline", pr))
        return out


@lru_cache(maxsize=4)
def _load_phrase_rules() -> dict[str, list[re.Pattern[str]]]:
    data = yaml.safe_load((RULES_DIR / "red_flag_phrases.yaml").read_text(encoding="utf-8")) or {}
    biller_path = RULES_DIR / "official_billers.yaml"
    biller_data = yaml.safe_load(biller_path.read_text(encoding="utf-8")) if biller_path.exists() else {}
    return {
        "pressure": [re.compile(p) for p in data.get("pressure_patterns", [])],
        "money": [re.compile(p) for p in data.get("money_credential_patterns", [])],
        "info_notice": [re.compile(p) for p in (biller_data or {}).get("informational_notice_patterns", [])],
        "disqualifiers": [re.compile(p) for p in (biller_data or {}).get("manipulative_action_disqualifiers", [])],
    }


@lru_cache(maxsize=2)
def _load_official_domains() -> set[str]:
    biller_path = RULES_DIR / "official_billers.yaml"
    if not biller_path.exists():
        return set()
    data = yaml.safe_load(biller_path.read_text(encoding="utf-8")) or {}
    return {str(d).lower().strip() for d in data.get("official_domains", []) if d}


@lru_cache(maxsize=2)
def _load_official_helplines() -> set[str]:
    biller_path = RULES_DIR / "official_billers.yaml"
    if not biller_path.exists():
        return {"1930", "1912", "112", "100"}
    data = yaml.safe_load(biller_path.read_text(encoding="utf-8")) or {}
    return {re.sub(r"\D", "", str(p)) for p in data.get("official_helplines", []) if p}


def _all_domains_official(domains: list[str]) -> bool:
    if not domains:
        return True
    official = _load_official_domains()
    return all(any(d == root or d.endswith(f".{root}") for root in official) for d in domains)


def _is_official_helpline(phone: str) -> bool:
    digits = re.sub(r"\D", "", phone)
    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    if digits.startswith("1800") and len(digits) >= 10:
        return True
    return digits in _load_official_helplines()


def _meaningful_char_count(text: str) -> int:
    return sum(1 for ch in text if unicodedata.category(ch).startswith(("L", "N")))


def _token_matches_stems(tok: str, stems: tuple[str, ...]) -> bool:
    low = tok.lower()
    return any(low == s or low.startswith(s) for s in stems)


def _has_unnegated_ask_verb(tokens: list[str]) -> bool:
    """Return True if an imperative ask verb appears WITHOUT an immediately preceding/following negation particle."""
    for idx, tok in enumerate(tokens):
        if not _token_matches_stems(tok, _IMPERATIVE_ASK_VERBS):
            continue
        prev_tok = tokens[idx - 1].lower() if idx > 0 else ""
        next_tok = tokens[idx + 1].lower() if idx + 1 < len(tokens) else ""
        if prev_tok in _NEGATION_PARTICLES or next_tok in _NEGATION_PARTICLES:
            continue
        return True
    return False


def _detect_security_tip_guard(
    cleaned: str,
    tokens: list[str],
    *,
    has_url: bool,
    has_phone: bool,
    has_upi: bool,
    has_apk: bool,
    has_return: bool,
) -> bool:
    """Category A: 5-language prohibition + credential security tip guard (strictly disqualified by unnegated ask/link/phone/UPI)."""
    if has_url or has_phone or has_upi or has_apk or has_return:
        return False
    if not _PROHIBITION_RE.search(cleaned):
        return False
    if _ADVERSARIAL_EXCEPTION_RE.search(cleaned):
        return False
    has_cred_obj = any(_token_matches_stems(t, _CRED_OBJECT_STEMS) for t in tokens)
    if not has_cred_obj:
        return False
    # Disqualify only if an UNNEGATED imperative ask verb appears (e.g. 'मत बताएं' is negated -> allowed)
    if _has_unnegated_ask_verb(tokens):
        return False
    return True


def _detect_awareness_report(
    cleaned: str,
    tokens: list[str],
    *,
    has_any_entity: bool,
    has_return: bool,
    coercive_severity: str | None,
) -> bool:
    """Detect passive third-person news/awareness reporting (strictly zero entities, zero ask verbs, zero coercion)."""
    if has_any_entity or has_return or coercive_severity is not None:
        return False
    if _ADVERSARIAL_EXCEPTION_RE.search(cleaned):
        return False
    if _has_unnegated_ask_verb(tokens):
        return False
    return bool(_AWARENESS_REPORTING_RE.search(cleaned))


def _detect_indirect_otp_window(tokens: list[str], *, window: int = INDIRECT_OTP_TOKEN_WINDOW) -> bool:
    """Category B: (code|OTP object class) co-occurring with (imperative ask/send verb class) within N tokens."""
    code_positions = [i for i, t in enumerate(tokens) if _token_matches_stems(t, _CODE_OBJECT_STEMS)]
    if not code_positions:
        return False
    verb_positions = [i for i, t in enumerate(tokens) if _token_matches_stems(t, _IMPERATIVE_ASK_VERBS)]
    if not verb_positions:
        return False
    return any(abs(c - v) <= window for c in code_positions for v in verb_positions)


def _detect_coercive_contact(cleaned: str, phones: list[str]) -> str | None:
    """Category C: threat + (unverified 10-digit mobile callback | video call | secrecy).

    Returns 'stop' for explicit arrest/warrant + video-call coercion, 'pause' for other coercive contact, else None.
    Official helplines (1930, 1912, 1800...) do not trigger this detector.
    """
    if not _COERCIVE_THREAT_RE.search(cleaned):
        return None
    has_video = bool(_VIDEO_CALL_COERCION_RE.search(cleaned))
    has_secrecy = bool(_SECRECY_COERCION_RE.search(cleaned))
    unverified_mobiles = [p for p in phones if not _is_official_helpline(p)]
    if _ARREST_WARRANT_RE.search(cleaned) and has_video:
        return "stop"
    if unverified_mobiles or has_video or has_secrecy:
        return "pause"
    return None


def extract_entities(text: str) -> ExtractionResult:
    """Deterministically extract fraud-relevant entities, money/credential intent, and general linguistic signals."""
    cleaned = _normalise_adversarial_text((text or "").strip())

    upi_ids: list[str] = []
    for match in _UPI_RE.findall(cleaned):
        cleaned_vpa = match.rstrip(".,);]?!\"'")
        handle = cleaned_vpa.split("@", 1)[1].lower()
        tld = handle.rsplit(".", 1)[-1] if "." in handle else ""
        if tld in _EMAIL_TLDS:
            continue
        if cleaned_vpa not in upi_ids:
            upi_ids.append(cleaned_vpa)

    phones = list(dict.fromkeys(_PHONE_RE.findall(cleaned)))
    urls = [u.rstrip(".,);]") for u in dict.fromkeys(_URL_RE.findall(cleaned))]
    domains: list[str] = []
    for url in urls:
        host = (urlparse(url).hostname or "").lower()
        if host and host not in domains:
            domains.append(host)

    apks = list(dict.fromkeys(_APK_RE.findall(cleaned)))
    amounts = list(dict.fromkeys(_AMOUNT_RE.findall(cleaned)))
    claimed_orgs = list(dict.fromkeys(m.upper() for m in _REGULATOR_RE.findall(cleaned)))
    promised_returns = list(dict.fromkeys(_RETURN_RE.findall(cleaned)))

    has_any_entity = bool(upi_ids or phones or urls or apks or amounts)
    if _meaningful_char_count(cleaned) < 8 and not has_any_entity:
        return ExtractionResult(raw_text=cleaned, readable=False)

    tokens = _TOKEN_RE.findall(cleaned)
    rules = _load_phrase_rules()
    pressure_phrases = [m.group(0) for rx in rules["pressure"] for m in rx.finditer(cleaned)]

    # Category A: 5-language security-tip negation guard
    is_security_tip = _detect_security_tip_guard(
        cleaned,
        tokens,
        has_url=bool(urls),
        has_phone=bool(phones),
        has_upi=bool(upi_ids),
        has_apk=bool(apks),
        has_return=bool(promised_returns),
    )

    # Category B: 5-language indirect-OTP co-occurrence (excluded when Category A guard applies)
    has_indirect_otp = (not is_security_tip) and _detect_indirect_otp_window(tokens)

    # Category C: coercive-contact threat + unverified mobile callback / video call / secrecy
    coercive_severity = _detect_coercive_contact(cleaned, phones)

    # Passive news / public-awareness reporting (zero entities, zero ask verbs; allows negated educational warnings)
    is_awareness_report = _detect_awareness_report(
        cleaned,
        tokens,
        has_any_entity=has_any_entity,
        has_return=bool(promised_returns),
        coercive_severity=None if _PROHIBITION_RE.search(cleaned) else coercive_severity,
    )
    if is_awareness_report:
        coercive_severity = None

    is_benign_confirmation = bool(
        _BENIGN_CONFIRMATION_RE.search(cleaned)
        and not urls
        and not phones
        and not upi_ids
        and not apks
        and not promised_returns
        and coercive_severity is None
        and not _has_unnegated_ask_verb(tokens)
    )

    # False-positive reduction: in Indic languages, "do not tell anyone" inside a benign bank OTP/PIN
    # security tip (Category A, no threat/link/phone/UPI/ask) is protective advice, NOT coercive pressure.
    effective_pressure = (
        []
        if ((is_security_tip or is_awareness_report or is_benign_confirmation) and coercive_severity is None)
        else pressure_phrases
    )

    has_money_phrase = any(rx.search(cleaned) for rx in rules["money"]) or has_indirect_otp
    matches_info_notice = (
        any(rx.search(cleaned) for rx in rules["info_notice"])
        or is_security_tip
        or is_awareness_report
        or is_benign_confirmation
    )
    has_disqualifier = (
        (any(rx.search(cleaned) for rx in rules["disqualifiers"]) and not is_security_tip and not is_awareness_report and not is_benign_confirmation)
        or bool(_ADVERSARIAL_EXCEPTION_RE.search(cleaned))
        or (coercive_severity is not None)
    )
    is_informational = bool(
        matches_info_notice
        and not has_disqualifier
        and not has_indirect_otp
        and not upi_ids
        and not apks
        and not promised_returns
        and not effective_pressure
        and ("upi://pay" not in cleaned.lower())
        and _all_domains_official(domains)
    )

    money_intent = (
        False
        if is_informational
        else bool(
            has_money_phrase
            or (coercive_severity is not None)
            or upi_ids
            or apks
            or amounts
            or promised_returns
            or ("upi://pay" in cleaned.lower())
        )
    )

    return ExtractionResult(
        raw_text=cleaned,
        upi_ids=upi_ids,
        phones=phones,
        urls=urls,
        domains=domains,
        apks=apks,
        amounts=amounts,
        claimed_orgs=claimed_orgs,
        promised_returns=promised_returns,
        pressure_phrases=list(dict.fromkeys(effective_pressure)),
        money_credential_intent=money_intent,
        is_informational_notice=is_informational,
        is_awareness_report=is_awareness_report,
        readable=True,
        coercive_contact_severity=coercive_severity,
    )
