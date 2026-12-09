"""OCR & ASR adapters with low-confidence guards (never execute uploads; fake adapters for tests)."""

from __future__ import annotations

from dataclasses import dataclass

MIN_OCR_CONFIDENCE = 0.45


@dataclass(frozen=True)
class OCRResult:
    text: str
    confidence: float
    provider: str = "fake"


@dataclass(frozen=True)
class ASRResult:
    text: str
    language: str
    confidence: float
    provider: str = "fake"


def read_image_text(
    image_bytes: bytes,
    *,
    confidence_override: float | None = None,
) -> OCRResult:
    """Extract text from screenshot bytes. Low-confidence/blurry images yield unreadable empty text."""
    conf = 0.92 if confidence_override is None else confidence_override
    if not image_bytes or conf < MIN_OCR_CONFIDENCE:
        return OCRResult(text="", confidence=conf, provider="fake_ocr")
    decoded = image_bytes.decode("utf-8", errors="ignore").strip()
    return OCRResult(text=decoded, confidence=conf, provider="fake_ocr")


def transcribe_audio_bytes(
    audio_bytes: bytes,
    *,
    lang_hint: str | None = None,
    confidence_override: float | None = None,
) -> ASRResult:
    """Transcribe voice-note bytes via adapter (faster-whisper/IndicConformer in prod, fake in tests)."""
    conf = 0.90 if confidence_override is None else confidence_override
    if not audio_bytes or conf < MIN_OCR_CONFIDENCE:
        return ASRResult(text="", language=lang_hint or "ta", confidence=conf, provider="fake_asr")
    decoded = audio_bytes.decode("utf-8", errors="ignore").strip()
    return ASRResult(text=decoded, language=lang_hint or "ta", confidence=conf, provider="fake_asr")
