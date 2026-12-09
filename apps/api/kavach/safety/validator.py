"""Safety validator that runs after explain() and falls back to fixed templates on rejection."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from kavach.explain.templates import VERDICT_LABELS, render_template
from kavach.providers.base import EvidenceRecord

BANNED_WORDS_EN = ("safe", "genuine", "legit", "100%")
BANNED_WORDS_TA = ("பாதுகாப்பானது",)

_BANNED_REGEXES = [
    re.compile(r"\bsafe\b", re.IGNORECASE),
    re.compile(r"\bgenuine\b", re.IGNORECASE),
    re.compile(r"\blegit\b", re.IGNORECASE),
    re.compile(r"100\s*%", re.IGNORECASE),
    re.compile(r"பாதுகாப்பானது"),
]
_URL_RE = re.compile(r"https?://[^\s<>\"')]+", re.IGNORECASE)
_NUM_RE = re.compile(r"\b\d+(?:\.\d+)?\b")
MAX_PROSE_CHARS = 600


@dataclass(frozen=True)
class ValidationOutcome:
    accepted: bool
    final_text: str
    rejection_reasons: list[str] = field(default_factory=list)


def contains_banned_word(text: str) -> str | None:
    """Return the first matched banned word/phrase if present, else None."""
    for rx in _BANNED_REGEXES:
        m = rx.search(text or "")
        if m:
            return m.group(0)
    return None


def validate_reply(
    candidate_text: str,
    evidence: EvidenceRecord,
    lang: str = "en",
) -> ValidationOutcome:
    """Validate candidate reply against Kavach safety invariants; fall back to template if rejected."""
    loc = "ta" if lang == "ta" else "en"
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

        # Verify no URL is introduced that is not present in the evidence record
        evidence_blob = " ".join(
            evidence.checked + evidence.not_checked + evidence.required_links + evidence.reasons
        )
        allowed_urls = set(_URL_RE.findall(evidence_blob))
        for found_url in _URL_RE.findall(text):
            cleaned_url = found_url.rstrip(".,);]")
            if cleaned_url not in allowed_urls:
                reasons.append(f"Unverified URL in reply: {cleaned_url}")

        # Verify no unknown numbers are fabricated outside the evidence record
        allowed_nums = set(_NUM_RE.findall(evidence_blob))
        for num in _NUM_RE.findall(text):
            if num not in allowed_nums:
                reasons.append(f"Unverified number in reply: {num}")

        # Enforce max prose length (excluding the structured checked/not_checked lists)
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
