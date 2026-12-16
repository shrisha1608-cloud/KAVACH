"""OCR & ASR adapters with real confidence scoring, script-mismatch guards, and fail-safe PAUSE semantics."""

from __future__ import annotations

import io
import os
import re
import shutil
import unicodedata
from dataclasses import dataclass
from typing import Any, Protocol

MIN_OCR_CONFIDENCE = 0.45
MIN_INDIC_SCRIPT_SHARE = 0.30

_INDIC_LANGS = {"ta", "hi", "te", "ml"}
_DESIRED_TESS_LANGS = ("eng", "tam", "hin", "tel", "mal")

_IMAGE_MAGIC_PREFIXES = (
    b"\x89PNG\r\n\x1a\n",
    b"\xff\xd8\xff",
    b"GIF87a",
    b"GIF89a",
    b"BM",
)

# Latin-only entity extractors for RapidOCR fallback (never feed garbled Indic text to intent rules)
_LATIN_UPI_RE = re.compile(r"\b[a-zA-Z0-9._-]{2,64}@[a-zA-Z0-9._-]{2,36}\b")
_LATIN_URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
_LATIN_PHONE_RE = re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)")
_LATIN_AMOUNT_RE = re.compile(r"(?:₹|rs\.?|inr)\s*\d[\d,]*(?:\.\d+)?", re.IGNORECASE)
_LATIN_APK_RE = re.compile(r"\b[\w.-]+\.apk(?:\.\w+)?\b", re.IGNORECASE)


def _is_binary_image(data: bytes) -> bool:
    if any(data.startswith(sig) for sig in _IMAGE_MAGIC_PREFIXES):
        return True
    return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"


def count_script_chars(text: str) -> dict[str, int]:
    """Count characters across Tamil, Devanagari, Telugu, Malayalam, and Latin Unicode blocks."""
    counts = {"ta": 0, "hi": 0, "te": 0, "ml": 0, "en": 0}
    for ch in text:
        cp = ord(ch)
        if 0x0B80 <= cp <= 0x0BFF:
            counts["ta"] += 1
        elif 0x0900 <= cp <= 0x097F:
            counts["hi"] += 1
        elif 0x0C00 <= cp <= 0x0C7F:
            counts["te"] += 1
        elif 0x0D00 <= cp <= 0x0D7F:
            counts["ml"] += 1
        elif ("A" <= ch <= "Z") or ("a" <= ch <= "z"):
            counts["en"] += 1
    return counts


def detect_dominant_script(text: str) -> str:
    """Return dominant script code among ta/hi/te/ml/en, or 'unknown' if no letters exist."""
    counts = count_script_chars(text)
    best_lang = max(counts, key=lambda k: counts[k])
    return best_lang if counts[best_lang] > 0 else "unknown"


def is_garbled_ocr_text(text: str) -> bool:
    """Detect broken/garbled OCR sequences (excessive symbol noise or broken mixed-case fragments)."""
    cleaned = text.strip()
    if not cleaned:
        return True
    total = len(re.sub(r"\s+", "", cleaned))
    if total == 0:
        return True
    # High punctuation/symbol junk ratio (allow Letters, Numbers, and Indic combining Marks 'M')
    junk = sum(
        1
        for ch in cleaned
        if not (
            unicodedata.category(ch).startswith(("L", "N", "M"))
            or ch.isspace()
            or ch in ".,:@/?=&%+-₹_()"
        )
    )
    if junk / total > 0.25:
        return True
    # Tokens with weird alternating internal case/digit gibberish like 'l60T', '6vITL', 'lQImUGm'
    tokens = [t for t in re.findall(r"[A-Za-z0-9]+", cleaned) if len(t) >= 3]
    if tokens:
        weird = sum(
            1
            for t in tokens
            if (re.search(r"[a-z][A-Z]", t) and re.search(r"[A-Z][a-z]", t))
            or (re.search(r"\d", t) and re.search(r"[A-Za-z]", t) and not re.match(r"^(?:rs|inr|upi|v\d|\d+(?:k|pm|am|st|nd|rd|th))$", t, re.I))
        )
        if len(tokens) >= 2 and (weird / len(tokens)) >= 0.40:
            return True
    return False


def check_ocr_script_quality(text: str, expected_lang: str | None = None) -> tuple[bool, str, str]:
    """Validate OCR text against expected Indic script and garble heuristics.

    Returns (is_low_confidence, reason, dominant_script).
    """
    counts = count_script_chars(text)
    total_letters = sum(counts.values())
    dominant = detect_dominant_script(text)
    indic_total = counts["ta"] + counts["hi"] + counts["te"] + counts["ml"]

    if total_letters == 0:
        return True, "could_not_read:no_readable_letters", dominant

    if is_garbled_ocr_text(text):
        return True, "could_not_read:garbled_ocr_output", dominant

    if expected_lang in _INDIC_LANGS:
        indic_share = indic_total / total_letters
        if indic_share < MIN_INDIC_SCRIPT_SHARE:
            return (
                True,
                f"could_not_read:script_mismatch_expected_{expected_lang}_indic_share_{indic_share:.2f}",
                dominant,
            )

    return False, "", dominant


def extract_latin_entities_only(text: str) -> str:
    """Pull out only structured Latin entities (UPI, URL, phone, amount, APK) from RapidOCR output."""
    found: list[str] = []
    for rx in (_LATIN_UPI_RE, _LATIN_URL_RE, _LATIN_PHONE_RE, _LATIN_AMOUNT_RE, _LATIN_APK_RE):
        for m in rx.findall(text):
            val = m.strip()
            if val and val not in found:
                found.append(val)
    return " ".join(found)


@dataclass(frozen=True)
class OCRResult:
    text: str
    confidence: float
    provider: str = "fake"
    low_confidence: bool = False
    reason: str = ""
    dominant_script: str = "unknown"
    latin_entities_only: bool = False


@dataclass(frozen=True)
class ASRResult:
    text: str
    language: str
    confidence: float
    provider: str = "planned"
    low_confidence: bool = False
    reason: str = ""


class Transcriber(Protocol):
    def transcribe(self, audio_bytes: bytes, *, lang_hint: str | None = None) -> ASRResult: ...


def _compute_tesseract_weighted_confidence(data: dict[str, list[Any]]) -> tuple[str, float]:
    """Compute length-weighted mean confidence (0.0-1.0) across words with conf > 0."""
    texts = data.get("text") or []
    confs = data.get("conf") or []
    words: list[str] = []
    weighted_sum = 0.0
    total_weight = 0
    for raw_word, raw_conf in zip(texts, confs, strict=False):
        word = str(raw_word or "").strip()
        if not word:
            continue
        words.append(word)
        try:
            c = float(raw_conf)
        except (TypeError, ValueError):
            continue
        if c > 0:
            w = len(word)
            weighted_sum += c * w
            total_weight += w
    full_text = " ".join(words).strip()
    if not full_text or total_weight == 0:
        return full_text, 0.0
    return full_text, round((weighted_sum / total_weight) / 100.0, 4)


def _run_tesseract_ocr(image_bytes: bytes) -> OCRResult | None:
    try:
        import pytesseract
        from PIL import Image
    except ImportError:
        return None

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
        data = pytesseract.image_to_data(img, lang=lang_arg, output_type=pytesseract.Output.DICT)
        text, conf = _compute_tesseract_weighted_confidence(data)
        return OCRResult(
            text=text,
            confidence=conf,
            provider=f"tesseract:{lang_arg}",
            low_confidence=(not text or conf < MIN_OCR_CONFIDENCE),
            reason="" if (text and conf >= MIN_OCR_CONFIDENCE) else "could_not_read:low_tesseract_confidence",
            dominant_script=detect_dominant_script(text),
        )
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
            return OCRResult(
                text="",
                confidence=0.0,
                provider="rapidocr_latin",
                low_confidence=True,
                reason="could_not_read:blank_or_unreadable_image",
                latin_entities_only=True,
            )
        lines = [str(item[1]).strip() for item in result if len(item) >= 2 and item[1]]
        scores = [float(item[2]) for item in result if len(item) >= 3]
        avg_conf = sum(scores) / len(scores) if scores else 0.0
        full_text = "\n".join(lines).strip()
        return OCRResult(
            text=full_text,
            confidence=round(avg_conf, 4),
            provider="rapidocr_latin",
            low_confidence=(not full_text or avg_conf < MIN_OCR_CONFIDENCE),
            reason="" if (full_text and avg_conf >= MIN_OCR_CONFIDENCE) else "could_not_read:low_rapidocr_confidence",
            dominant_script=detect_dominant_script(full_text),
            latin_entities_only=True,
        )
    except Exception:
        return None


def read_image_text(
    image_bytes: bytes,
    *,
    confidence_override: float | None = None,
    expected_lang: str | None = None,
) -> OCRResult:
    """Extract text from screenshot bytes with real confidence scoring and fail-safe script-mismatch checks."""
    if not image_bytes:
        return OCRResult(
            text="",
            confidence=0.0,
            provider="ocr_unavailable",
            low_confidence=True,
            reason="could_not_read:empty_image",
        )
    if confidence_override is not None and confidence_override < MIN_OCR_CONFIDENCE:
        return OCRResult(
            text="",
            confidence=confidence_override,
            provider="ocr_low_confidence",
            low_confidence=True,
            reason="could_not_read:low_confidence_image",
        )

    if _is_binary_image(image_bytes):
        tess = _run_tesseract_ocr(image_bytes)
        if tess is not None:
            if tess.low_confidence or not tess.text:
                return OCRResult(
                    text="",
                    confidence=tess.confidence,
                    provider=tess.provider,
                    low_confidence=True,
                    reason=tess.reason or "could_not_read:low_confidence",
                    dominant_script=tess.dominant_script,
                )
            bad_script, script_reason, dom = check_ocr_script_quality(tess.text, expected_lang=expected_lang)
            if bad_script:
                return OCRResult(
                    text=extract_latin_entities_only(tess.text),
                    confidence=tess.confidence,
                    provider=tess.provider,
                    low_confidence=True,
                    reason=script_reason,
                    dominant_script=dom,
                    latin_entities_only=True,
                )
            return OCRResult(
                text=tess.text,
                confidence=tess.confidence,
                provider=tess.provider,
                low_confidence=False,
                reason="",
                dominant_script=dom,
            )

        rapid = _run_rapidocr(image_bytes)
        if rapid is not None:
            if rapid.low_confidence or not rapid.text:
                return OCRResult(
                    text="",
                    confidence=rapid.confidence,
                    provider=rapid.provider,
                    low_confidence=True,
                    reason=rapid.reason or "could_not_read:blank_image",
                    dominant_script=rapid.dominant_script,
                    latin_entities_only=True,
                )
            # RapidOCR is Latin-only: NEVER feed Indic or garbled text to intent rules
            bad_script, script_reason, dom = check_ocr_script_quality(rapid.text, expected_lang=expected_lang)
            if expected_lang in _INDIC_LANGS or bad_script:
                return OCRResult(
                    text=extract_latin_entities_only(rapid.text),
                    confidence=rapid.confidence,
                    provider=rapid.provider,
                    low_confidence=True,
                    reason=script_reason or f"could_not_read:rapidocr_latin_only_for_{expected_lang}",
                    dominant_script=dom,
                    latin_entities_only=True,
                )
            return OCRResult(
                text=rapid.text,
                confidence=rapid.confidence,
                provider=rapid.provider,
                low_confidence=False,
                reason="",
                dominant_script=dom,
                latin_entities_only=True,
            )

        return OCRResult(
            text="",
            confidence=0.0,
            provider="ocr_unavailable",
            low_confidence=True,
            reason="could_not_read:no_ocr_engine_installed",
        )

    # Plain UTF-8 text fixture (used by offline unit tests when no binary image is provided)
    ocr_mode = os.getenv("KAVACH_OCR_PROVIDER", "auto").strip().lower()
    if ocr_mode == "strict":
        return OCRResult(
            text="",
            confidence=0.0,
            provider="ocr_unavailable",
            low_confidence=True,
            reason="could_not_read:strict_ocr_mode",
        )
    conf = 0.92 if confidence_override is None else confidence_override
    decoded = image_bytes.decode("utf-8", errors="ignore").strip()
    if not decoded:
        return OCRResult(
            text="",
            confidence=0.0,
            provider="fake_ocr",
            low_confidence=True,
            reason="could_not_read:empty_text_fixture",
        )
    return OCRResult(
        text=decoded,
        confidence=conf,
        provider="fake_ocr",
        low_confidence=False,
        dominant_script=detect_dominant_script(decoded),
    )


def _run_faster_whisper_asr(audio_bytes: bytes, *, lang_hint: str | None = None) -> ASRResult | None:
    try:
        import tempfile

        from faster_whisper import WhisperModel
    except ImportError:
        return None
    try:
        model_size = os.getenv("KAVACH_WHISPER_MODEL", "small").strip()
        model = WhisperModel(model_size, device="cpu", compute_type="int8")
        with tempfile.NamedTemporaryFile(suffix=".ogg", delete=True) as tmp:
            tmp.write(audio_bytes)
            tmp.flush()
            segments, info = model.transcribe(tmp.name, language=lang_hint)
            seg_list = list(segments)
        text = " ".join(s.text.strip() for s in seg_list if s.text.strip()).strip()
        avg_prob = float(getattr(info, "language_probability", 0.0) or 0.0)
        low_conf = (not text) or (avg_prob < MIN_OCR_CONFIDENCE)
        return ASRResult(
            text="" if low_conf else text,
            language=str(getattr(info, "language", lang_hint or "ta")),
            confidence=round(avg_prob, 4),
            provider=f"faster_whisper:{model_size}",
            low_confidence=low_conf,
            reason="" if not low_conf else "could_not_read:low_asr_confidence",
        )
    except Exception:
        return None


def transcribe_audio_bytes(
    audio_bytes: bytes,
    *,
    lang_hint: str | None = None,
    confidence_override: float | None = None,
) -> ASRResult:
    """Transcribe voice-note bytes with fail-safe confidence gate (returns low_confidence=True when ASR unavailable)."""
    if not audio_bytes:
        return ASRResult(
            text="",
            language=lang_hint or "ta",
            confidence=0.0,
            provider="planned",
            low_confidence=True,
            reason="could_not_read:empty_audio",
        )
    if confidence_override is not None and confidence_override < MIN_OCR_CONFIDENCE:
        return ASRResult(
            text="",
            language=lang_hint or "ta",
            confidence=confidence_override,
            provider="asr_low_confidence",
            low_confidence=True,
            reason="could_not_read:low_asr_confidence",
        )

    asr_provider = os.getenv("KAVACH_ASR_PROVIDER", "planned").strip().lower()
    if asr_provider == "faster_whisper":
        fw = _run_faster_whisper_asr(audio_bytes, lang_hint=lang_hint)
        if fw is not None:
            return fw
        return ASRResult(
            text="",
            language=lang_hint or "ta",
            confidence=0.0,
            provider="planned",
            low_confidence=True,
            reason="could_not_read:faster_whisper_not_installed",
        )

    if asr_provider == "fake":
        conf = 0.90 if confidence_override is None else confidence_override
        decoded = audio_bytes.decode("utf-8", errors="ignore").strip()
        low = not decoded or conf < MIN_OCR_CONFIDENCE
        return ASRResult(
            text="" if low else decoded,
            language=lang_hint or "ta",
            confidence=conf,
            provider="fake_asr",
            low_confidence=low,
            reason="" if not low else "could_not_read:low_asr_confidence",
        )

    # Default honest fail-safe: voice ASR is planned; never return NO_MONEY_OR_DATA_REQUEST
    return ASRResult(
        text="",
        language=lang_hint or "ta",
        confidence=0.0,
        provider="planned",
        low_confidence=True,
        reason="could_not_read:voice_notes_planned",
    )
