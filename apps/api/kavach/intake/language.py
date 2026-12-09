"""Unicode script detection (ta, en, hi, te, ml) and Tanglish/Hinglish/Tenglish/Manglish code-mixed detector."""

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

_CODE_MIX_LEXICONS: dict[str, set[str]] = {
    "ta": {
        "panam", "anuppu", "anuppunga", "labam", "udane", "amma", "appa", "vangi", "kaasu",
        "kattu", "kattunga", "tharuvaanga", "nambalama", "panna", "solraanga", "vendam",
    },
    "hi": {
        "paisa", "paise", "bhejo", "bhejna", "turant", "abhi", "munafa", "khata", "band",
        "hojayega", "kya", "karna", "hai", "bhai", "chahiye", "naukri", "lakh", "jaldi",
    },
    "te": {
        "dabbu", "pampu", "pampandi", "labham", "ventane", "nanna", "cheyandi", "nammavacha",
        "ivvandi", "kattandi", "tvaraga", "pani", "udyamam",
    },
    "ml": {
        "ayakkuka", "ayakkamo", "ayachu", "udan", "achan", "cheyyuka", "vishwasikkamo",
        "vegam", "nalkuka", "kittum", "tharam", "kooduthal",
    },
}


@dataclass(frozen=True)
class LanguageInfo:
    language: str
    is_code_mixed: bool
    script: str


def detect_language_detailed(text: str) -> LanguageInfo:
    """Detect language among {ta, en, hi, te, ml} and flag Indic-Latin code-mixing."""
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
    best_mix_lang = ""
    best_mix_hits = 0
    for code, lexicon in _CODE_MIX_LEXICONS.items():
        hits = len(words & lexicon)
        if hits > best_mix_hits:
            best_mix_hits = hits
            best_mix_lang = code
    if best_mix_hits >= 2:
        return LanguageInfo(language=best_mix_lang, is_code_mixed=True, script="latin")

    return LanguageInfo(language="en", is_code_mixed=False, script="latin")
