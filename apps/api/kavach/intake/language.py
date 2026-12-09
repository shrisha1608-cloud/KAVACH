"""Unicode script detection (ta, en, hi, te, ml) and Tanglish/Hinglish code-mixed detector."""

from __future__ import annotations

import re
from dataclasses import dataclass

_SCRIPT_REGEXES = {
    "ta": re.compile(r"[\u0B80-\u0BFF]"),
    "hi": re.compile(r"[\u0900-\u097F]"),
    "te": re.compile(r"[\u0C00-\u0C7F]"),
    "ml": re.compile(r"[\u0D00-\u0D7F]"),
}
_LATIN_RE = re.compile(r"[A-Za-z]")

_TANGLISH_WORDS = {
    "panam", "anuppu", "anuppunga", "labam", "udane", "amma", "appa", "vangi", "kaasu",
    "kattu", "kattunga", "tharuvaanga", "nambalama", "link", "panna", "solraanga",
}
_HINGLISH_WORDS = {
    "paisa", "paise", "bhejo", "bhejna", "turant", "abhi", "munafa", "khata", "band",
    "hojayega", "kya", "karna", "hai", "bhai", "chahiye", "naukri", "lakh",
}


@dataclass(frozen=True)
class LanguageInfo:
    language: str
    is_code_mixed: bool
    script: str


def detect_language_detailed(text: str) -> LanguageInfo:
    """Detect language among {ta, en, hi, te, ml} and flag Tanglish/Hinglish code-mixing."""
    s = (text or "").strip()
    if not s:
        return LanguageInfo(language="en", is_code_mixed=False, script="latin")

    counts = {code: len(rx.findall(s)) for code, rx in _SCRIPT_REGEXES.items()}
    best_code = max(counts, key=lambda k: counts[k])
    best_count = counts[best_code]
    latin_count = len(_LATIN_RE.findall(s))

    if best_count >= 3:
        return LanguageInfo(
            language=best_code,
            is_code_mixed=latin_count >= 4,
            script="indic",
        )

    words = set(re.findall(r"[a-z]+", s.lower()))
    if len(words & _TANGLISH_WORDS) >= 2:
        return LanguageInfo(language="ta", is_code_mixed=True, script="latin")
    if len(words & _HINGLISH_WORDS) >= 2:
        return LanguageInfo(language="hi", is_code_mixed=True, script="latin")

    return LanguageInfo(language="en", is_code_mixed=False, script="latin")
