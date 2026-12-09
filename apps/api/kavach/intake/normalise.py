"""Normalise incoming WhatsApp artefacts (text, image, audio, link, qr, apk) across 5 languages."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from kavach.intake.language import detect_language_detailed

InputType = Literal["text", "image", "audio", "link", "qr", "apk"]

_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
_APK_RE = re.compile(r"\b[\w.-]+\.apk(\.\w+)?\b", re.IGNORECASE)
_UPI_QR_RE = re.compile(r"^upi://pay\?", re.IGNORECASE)
_SUPPORTED_LANGS = {"ta", "en", "hi", "te", "ml"}


@dataclass(frozen=True)
class IntakeArtefact:
    input_type: InputType
    text: str
    language: str
    is_code_mixed: bool = False
    filename: str | None = None
    media_key: str | None = None


def detect_language(text: str) -> str:
    """Detect language among {ta, en, hi, te, ml} (including Tanglish/Hinglish)."""
    return detect_language_detailed(text).language


def normalise_input(
    *,
    text: str = "",
    input_type: InputType | None = None,
    filename: str | None = None,
    media_key: str | None = None,
    lang_hint: str | None = None,
) -> IntakeArtefact:
    """Normalise raw user input into a typed IntakeArtefact (capped safely at 10,000 chars)."""
    cleaned = re.sub(r"\s+", " ", (text or "")[:10000].strip())
    fname = (filename or "").strip() or None

    resolved_type: InputType
    if input_type is not None:
        resolved_type = input_type
    elif fname and _APK_RE.search(fname):
        resolved_type = "apk"
    elif _APK_RE.search(cleaned):
        resolved_type = "apk"
    elif _UPI_QR_RE.search(cleaned):
        resolved_type = "qr"
    elif cleaned and _URL_RE.fullmatch(cleaned):
        resolved_type = "link"
    else:
        resolved_type = "text"

    combined_text = cleaned
    if fname and fname not in combined_text:
        combined_text = f"{combined_text} {fname}".strip()

    lang_info = detect_language_detailed(combined_text)
    lang = lang_hint if lang_hint in _SUPPORTED_LANGS else lang_info.language
    return IntakeArtefact(
        input_type=resolved_type,
        text=combined_text,
        language=lang,
        is_code_mixed=lang_info.is_code_mixed,
        filename=fname,
        media_key=media_key,
    )
