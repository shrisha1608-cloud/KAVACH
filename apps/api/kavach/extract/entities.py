"""Deterministic regex/pattern extraction of financial fraud entities and money/credential intent."""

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
    readable: bool = True
    low_confidence: bool = False
    low_confidence_reason: str = ""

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


def _all_domains_official(domains: list[str]) -> bool:
    if not domains:
        return True
    official = _load_official_domains()
    return all(any(d == root or d.endswith(f".{root}") for root in official) for d in domains)


def _meaningful_char_count(text: str) -> int:
    return sum(
        1 for ch in text if unicodedata.category(ch).startswith(("L", "N"))
    )


def extract_entities(text: str) -> ExtractionResult:
    """Deterministically extract fraud-relevant entities and money/credential intent."""
    cleaned = (text or "").strip()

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

    rules = _load_phrase_rules()
    pressure_phrases = [
        m.group(0) for rx in rules["pressure"] for m in rx.finditer(cleaned)
    ]
    has_money_phrase = any(rx.search(cleaned) for rx in rules["money"])
    matches_info_notice = any(rx.search(cleaned) for rx in rules["info_notice"])
    has_disqualifier = any(rx.search(cleaned) for rx in rules["disqualifiers"])
    is_informational = bool(
        matches_info_notice
        and not has_disqualifier
        and not upi_ids
        and not apks
        and not promised_returns
        and not pressure_phrases
        and ("upi://pay" not in cleaned.lower())
        and _all_domains_official(domains)
    )

    money_intent = (
        False
        if is_informational
        else bool(
            has_money_phrase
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
        pressure_phrases=list(dict.fromkeys(pressure_phrases)),
        money_credential_intent=money_intent,
        is_informational_notice=is_informational,
        readable=True,
    )
