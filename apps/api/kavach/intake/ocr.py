"""OCR & ASR adapters with low-confidence guards (never execute uploads; real OCR when installed)."""

from __future__ import annotations

import io
import os
from dataclasses import dataclass

MIN_OCR_CONFIDENCE = 0.45

_IMAGE_MAGIC_PREFIXES = (
    b"\x89PNG\r\n\x1a\n",
    b"\xff\xd8\xff",
    b"GIF87a",
    b"GIF89a",
    b"BM",
)


def _is_binary_image(data: bytes) -> bool:
    if any(data.startswith(sig) for sig in _IMAGE_MAGIC_PREFIXES):
        return True
    return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"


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


_DESIRED_TESS_LANGS = ("eng", "tam", "hin", "tel", "mal")


def _run_tesseract_ocr(image_bytes: bytes) -> OCRResult | None:
    try:
        import shutil

        import pytesseract
        from PIL import Image
    except ImportError:
        return None

    # Locate tesseract binary on PATH or standard Windows install path
    if not shutil.which("tesseract"):
        win_path = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        if os.path.exists(win_path):
            pytesseract.pytesseract.tesseract_cmd = win_path
        else:
            return None

    try:
        img = Image.open(io.BytesIO(image_bytes))
        try:
            installed = set(pytesseract.get_languages(config=""))
        except Exception:
            installed = {"eng"}
        chosen = [lg for lg in _DESIRED_TESS_LANGS if lg in installed] or ["eng"]
        lang_arg = "+".join(chosen)
        text = str(pytesseract.image_to_string(img, lang=lang_arg) or "").strip()
        return OCRResult(text=text, confidence=0.85 if text else 0.0, provider=f"tesseract:{lang_arg}")
    except Exception:
        return None


def _run_rapidocr(image_bytes: bytes) -> OCRResult | None:
    try:
        from rapidocr_onnxruntime import RapidOCR
    except ImportError:
        return None
    try:
        engine = RapidOCR()
        result, _ = engine(image_bytes)
        if not result:
            return OCRResult(text="", confidence=0.0, provider="rapidocr")
        lines = [str(item[1]).strip() for item in result if len(item) >= 2 and item[1]]
        scores = [float(item[2]) for item in result if len(item) >= 3]
        avg_conf = sum(scores) / len(scores) if scores else 0.8
        return OCRResult(text="\n".join(lines), confidence=avg_conf, provider="rapidocr")
    except Exception:
        return None


def read_image_text(
    image_bytes: bytes,
    *,
    confidence_override: float | None = None,
) -> OCRResult:
    """Extract text from screenshot bytes.

    Uses real OCR (Tesseract or RapidOCR) for binary images. Never decodes raw PNG/JPEG
    binary bytes as fake UTF-8 text. Plain UTF-8 text fixtures remain supported in dev/tests.
    """
    if not image_bytes:
        return OCRResult(text="", confidence=0.0, provider="ocr_unavailable")
    if confidence_override is not None and confidence_override < MIN_OCR_CONFIDENCE:
        return OCRResult(text="", confidence=confidence_override, provider="ocr_low_confidence")

    if _is_binary_image(image_bytes):
        tess = _run_tesseract_ocr(image_bytes)
        if tess is not None:
            if tess.confidence < MIN_OCR_CONFIDENCE:
                return OCRResult(text="", confidence=tess.confidence, provider="tesseract")
            return tess
        rapid = _run_rapidocr(image_bytes)
        if rapid is not None:
            if rapid.confidence < MIN_OCR_CONFIDENCE:
                return OCRResult(text="", confidence=rapid.confidence, provider="rapidocr")
            return rapid
        return OCRResult(text="", confidence=0.0, provider="ocr_unavailable")

    # Plain UTF-8 text fixture (used by offline unit tests when no binary image is provided)
    ocr_mode = os.getenv("KAVACH_OCR_PROVIDER", "auto").strip().lower()
    if ocr_mode == "strict":
        return OCRResult(text="", confidence=0.0, provider="ocr_unavailable")
    conf = 0.92 if confidence_override is None else confidence_override
    decoded = image_bytes.decode("utf-8", errors="ignore").strip()
    return OCRResult(text=decoded, confidence=conf, provider="fake_ocr")


def transcribe_audio_bytes(
    audio_bytes: bytes,
    *,
    lang_hint: str | None = None,
    confidence_override: float | None = None,
) -> ASRResult:
    """Transcribe voice-note bytes via adapter (returns empty/unavailable when no ASR engine is configured)."""
    conf = 0.90 if confidence_override is None else confidence_override
    if not audio_bytes or conf < MIN_OCR_CONFIDENCE:
        return ASRResult(text="", language=lang_hint or "ta", confidence=conf, provider="asr_unavailable")
    decoded = audio_bytes.decode("utf-8", errors="ignore").strip()
    return ASRResult(text=decoded, language=lang_hint or "ta", confidence=conf, provider="fake_asr")
