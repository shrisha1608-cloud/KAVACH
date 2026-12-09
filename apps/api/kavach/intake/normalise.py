"""Normalise incoming WhatsApp artefacts (text, image, audio, link, qr, apk) and detect language."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

InputType = Literal["text", "image", "audio", "link", "qr", "apk"]

_TAMIL_RE = re.compile(r"[\u0B80-\u0BFF]")
_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
_APK_RE = re.compile(r"\b[\w.-]+\.apk\b", re.IGNORECASE)
_UPI_QR_RE = re.compile(r"^upi://pay\?", re.IGNORECASE)


@dataclass(frozen=True)
class IntakeArtefact:
    input_type: InputType
    text: str
    language: str
    filename: str | None = None
    media_key: str | None = None


def detect_language(text: str) -> str:
    """Detect Tamil vs English via Unicode Tamil block ratio (v1 scope: ta, en)."""
    cleaned = (text or "").strip()
    if not cleaned:
        return "en"
    tamil_chars = len(_TAMIL_RE.findall(cleaned))
    return "ta" if tamil_chars >= 3 else "en"


def normalise_input(
    *,
    text: str = "",
    input_type: InputType | None = None,
    filename: str | None = None,
    media_key: str | None = None,
    lang_hint: str | None = None,
) -> IntakeArtefact:
    """Normalise raw user input into a typed IntakeArtefact."""
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    fname = (filename or "").strip() or None

    resolved_type: InputType
    if input_type is not None:
        resolved_type = input_type
    elif fname and fname.lower().endswith(".apk"):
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

    lang = lang_hint if lang_hint in {"ta", "en"} else detect_language(combined_text)
    return IntakeArtefact(
        input_type=resolved_type,
        text=combined_text,
        language=lang,
        filename=fname,
        media_key=media_key,
    )
