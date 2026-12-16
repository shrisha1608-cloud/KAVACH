"""Safety validator (5-language banned-word lint + verdict/URL/number/length grounding)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from kavach.explain.templates import SUPPORTED_LOCALES, VERDICT_LABELS, render_template
from kavach.providers.base import EvidenceRecord

_ALLOWED_PHRASES = [
    re.compile(r"\bnot\s+guaranteed\b", re.IGNORECASE),
    re.compile(r"உறுதி\s+இல்லை"),
    re.compile(r"गारंटी\s+नहीं\s+है"),
    re.compile(r"హామీ\s+లేదు"),
    re.compile(r"ഉറപ്പില്ല"),
]

_BANNED_REGEXES = [
    re.compile(r"\bsafe\b", re.IGNORECASE),
    re.compile(r"\bgenuine\b", re.IGNORECASE),
    re.compile(r"\blegit\b", re.IGNORECASE),
    re.compile(r"\blegitimate\b", re.IGNORECASE),
    re.compile(r"100\s*%", re.IGNORECASE),
    re.compile(r"பாதுகாப்பானது"),
    re.compile(r"உண்மையானது"),
    re.compile(r"सुरक्षित"),
    re.compile(r"असली\s+है"),
    re.compile(r"సురక్షితం"),
    re.compile(r"నిజమైనది"),
    re.compile(r"സുരക്ഷിതം"),
    re.compile(r"യഥാർത്ഥമാണ്"),
]
_URL_RE = re.compile(r"https?://[^\s<>\"')]+", re.IGNORECASE)
_NUM_RE = re.compile(r"\b\d+(?:\.\d+)?\b")
_CONTRADICTORY_PAYMENT_ADVICE_RE = re.compile(
    r"(?i)\b(go\s+ahead\s+and\s+(send|pay|transfer)|you\s+can\s+(proceed|pay|send|transfer)"
    r"|feel\s+free\s+to\s+(pay|send|transfer)|proceed\s+with\s+the\s+(payment|transfer))\b"
)
MAX_PROSE_CHARS = 600


@dataclass(frozen=True)
class ValidationOutcome:
    accepted: bool
    final_text: str
    rejection_reasons: list[str] = field(default_factory=list)


def contains_banned_word(text: str) -> str | None:
    """Return the first matched banned word/phrase across all 5 languages, respecting allowlist."""
    scrubbed = text or ""
    for allow in _ALLOWED_PHRASES:
        scrubbed = allow.sub(" ", scrubbed)
    for rx in _BANNED_REGEXES:
        m = rx.search(scrubbed)
        if m:
            return m.group(0)
    return None


def validate_reply(
    candidate_text: str,
    evidence: EvidenceRecord,
    lang: str = "en",
) -> ValidationOutcome:
    """Validate candidate reply against Kavach safety invariants; fall back to template if rejected."""
    loc = lang if lang in SUPPORTED_LOCALES else "en"
    reasons: list[str] = []
    text = (candidate_text or "").strip()

    if not text:
        reasons.append("Empty reply.")
    else:
        banned = contains_banned_word(text)
        if banned:
            reasons.append(f"Banned word detected: {banned}")

        expected_label = VERDICT_LABELS[loc][evidence.verdict]
        if expected_label not in text:
            reasons.append("Reply does not match the deterministic verdict label.")

        for code, other_label in VERDICT_LABELS[loc].items():
            if code != evidence.verdict and other_label in text:
                reasons.append(f"Reply contradicts verdict with label: {code}")

        if evidence.verdict in {"STOP", "PAUSE"} and _CONTRADICTORY_PAYMENT_ADVICE_RE.search(text):
            reasons.append("Reply contradicts verdict with permissive payment advice.")

        evidence_blob = " ".join(
            evidence.checked + evidence.not_checked + evidence.required_links + evidence.reasons
        )
        allowed_urls = set(_URL_RE.findall(evidence_blob))
        for found_url in _URL_RE.findall(text):
            cleaned_url = found_url.rstrip(".,);]")
            if cleaned_url not in allowed_urls:
                reasons.append(f"Unverified URL in reply: {cleaned_url}")

        allowed_nums = set(_NUM_RE.findall(evidence_blob))
        for num in _NUM_RE.findall(text):
            if num not in allowed_nums:
                reasons.append(f"Unverified number in reply: {num}")

        list_len = sum(len(x) for x in evidence.checked) + sum(len(x) for x in evidence.not_checked)
        if len(text) - list_len > MAX_PROSE_CHARS:
            reasons.append("Reply exceeds maximum allowed length.")

    if reasons:
        return ValidationOutcome(
            accepted=False,
            final_text=render_template(evidence, lang=loc),
            rejection_reasons=reasons,
        )
    return ValidationOutcome(accepted=True, final_text=text, rejection_reasons=[])
