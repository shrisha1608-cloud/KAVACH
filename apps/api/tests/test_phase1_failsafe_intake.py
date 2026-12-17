"""Phase 1 tests: fail-safe intake across text/image/voice/link, real Tesseract confidence, script mismatch, RapidOCR."""

from __future__ import annotations

import io
import os
import shutil
import sys
import types
from typing import Any

import pytest
from kavach.channels.simulator import run_check_pipeline
from kavach.events.log import InMemoryEventLog
from kavach.extract.entities import ExtractionResult
from kavach.guardian.store import GuardianStore
from kavach.intake import ocr as ocr_mod
from kavach.verdict.engine import decide_verdict
from PIL import Image, ImageDraw, ImageFont


def _make_png(text: str, *, font_path: str | None = None, size: tuple[int, int] = (1000, 160)) -> bytes:
    img = Image.new("RGB", size, "white")
    if text:
        draw = ImageDraw.Draw(img)
        font = ImageFont.truetype(font_path, 36) if (font_path and os.path.exists(font_path)) else ImageFont.load_default(size=34)
        draw.text((30, 50), text, fill="black", font=font)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_failsafe_never_returns_no_money_for_unreadable_inputs_across_all_four_paths() -> None:
    """Non-negotiable invariant: unreadable text, image, voice, or link NEVER returns NO_MONEY_OR_DATA_REQUEST."""
    # 1. Text path (unreadable / emoji-only)
    r_text = run_check_pipeline(
        text="???",
        input_type="text",
        guardian_store=GuardianStore(),
        event_log=InMemoryEventLog(),
    )
    assert r_text["verdict"] != "NO_MONEY_OR_DATA_REQUEST"

    # 2. Image path (blank white PNG) -> PAUSE + could_not_read + 1930
    blank_png = _make_png("")
    r_img = run_check_pipeline(
        input_type="image",
        media_bytes=blank_png,
        guardian_store=GuardianStore(),
        event_log=InMemoryEventLog(),
    )
    assert r_img["verdict"] == "PAUSE"
    assert any("could_not_read" in reason for reason in r_img["reasons"])
    assert "1930" in r_img["recommended_next_action"]

    # 3. Voice path (audio bytes with default planned ASR or low confidence) -> PAUSE + could_not_read
    r_voice = run_check_pipeline(
        input_type="audio",
        media_bytes=b"OggS\x00\x02dummy_voice_note",
        ocr_confidence=0.25,
        guardian_store=GuardianStore(),
        event_log=InMemoryEventLog(),
    )
    assert r_voice["verdict"] == "PAUSE"
    assert any("could_not_read" in reason for reason in r_voice["reasons"])

    # 4. Link path (broken link & unexpandable short link) -> PAUSE + could_not_read
    r_broken_link = run_check_pipeline(
        text="not-a-valid-url",
        input_type="link",
        guardian_store=GuardianStore(),
        event_log=InMemoryEventLog(),
    )
    assert r_broken_link["verdict"] == "PAUSE"

    r_short_link = run_check_pipeline(
        text="https://bit.ly/unexpandable123",
        input_type="link",
        guardian_store=GuardianStore(),
        event_log=InMemoryEventLog(),
    )
    assert r_short_link["verdict"] == "PAUSE"
    assert any("could_not_read" in reason for reason in r_short_link["reasons"])


def test_clear_english_scam_png_gives_stop_and_garbled_indic_png_gives_pause() -> None:
    # Clear English scam PNG -> STOP
    arial = r"C:\Windows\Fonts\arial.ttf"
    en_png = _make_png("SEBI advisor 3% daily returns pay 20000 to fast@okaxis", font_path=arial)
    r_en = run_check_pipeline(
        input_type="image",
        media_bytes=en_png,
        reply_lang="en",
        guardian_store=GuardianStore(),
        event_log=InMemoryEventLog(),
    )
    assert r_en["verdict"] == "STOP"

    # Garbled / Indic-only PNG with RapidOCR Latin-only fallback -> PAUSE (never NO_MONEY)
    nirmala = r"C:\Windows\Fonts\Nirmala.ttc"
    ta_png = _make_png("உங்கள் மின்சார இணைப்பு துண்டிக்கப்படும்", font_path=nirmala)
    r_ta = run_check_pipeline(
        input_type="image",
        media_bytes=ta_png,
        reply_lang="ta",
        guardian_store=GuardianStore(),
        event_log=InMemoryEventLog(),
    )
    assert r_ta["verdict"] == "PAUSE"
    assert any("could_not_read" in reason for reason in r_ta["reasons"])


def test_tesseract_weighted_confidence_and_script_mismatch(monkeypatch: pytest.MonkeyPatch) -> None:
    # 1. Verify length-weighted mean confidence excludes conf <= 0
    text, conf = ocr_mod._compute_tesseract_weighted_confidence(
        {"text": ["SEBI", "", "scam", "bad"], "conf": ["90", "-1", "70", "notnum"]}
    )
    assert text == "SEBI scam bad"
    # (90*4 + 70*4) / 8 = 80.0 -> 0.80
    assert conf == 0.8

    empty_text, zero_conf = ocr_mod._compute_tesseract_weighted_confidence({"text": ["", " "], "conf": ["-1", "0"]})
    assert empty_text == ""
    assert zero_conf == 0.0

    # 2. Verify script-mismatch check (<30% Indic chars when expecting Tamil)
    is_low, reason, dom = ocr_mod.check_ocr_script_quality("mostly english words here", expected_lang="ta")
    assert is_low is True
    assert "script_mismatch" in reason
    assert dom == "en"

    is_low_ok, _, dom_ta = ocr_mod.check_ocr_script_quality("பணம் அனுப்ப வேண்டாம் OTP", expected_lang="ta")
    assert is_low_ok is False
    assert dom_ta == "ta"

    # 3. Verify garbled OCR heuristic
    assert ocr_mod.is_garbled_ocr_text("l60T 6vITL lQImUGm") is True
    assert ocr_mod.is_garbled_ocr_text("@@@###$$$%%%") is True
    assert ocr_mod.is_garbled_ocr_text("Please send Rs 2000 to fast@okaxis") is False

    # 4. Verify mocked Tesseract path end-to-end inside read_image_text
    fake_pytess = types.SimpleNamespace(
        Output=types.SimpleNamespace(DICT="dict"),
        pytesseract=types.SimpleNamespace(tesseract_cmd="tesseract"),
        get_languages=lambda config="": ["eng", "tam", "hin", "tel", "mal"],
        image_to_data=lambda img, lang="", output_type="": {
            "text": ["உங்கள்", "கணக்கு", "முடக்கப்படும்"],
            "conf": ["88", "92", "85"],
        },
    )
    monkeypatch.setitem(sys.modules, "pytesseract", fake_pytess)
    monkeypatch.setattr(shutil, "which", lambda _name: "/usr/bin/tesseract")

    png_bytes = _make_png("test")
    res = ocr_mod.read_image_text(png_bytes, expected_lang="ta")
    assert res.provider == "tesseract:eng+tam+hin+tel+mal"
    assert res.low_confidence is False
    assert res.dominant_script == "ta"
    assert res.confidence > 0.80

    # Mocked Tesseract returning English-only for expected Hindi -> script mismatch -> low_confidence
    fake_pytess.image_to_data = lambda img, lang="", output_type="": {
        "text": ["hello", "world", "only", "latin"],
        "conf": ["90", "90", "90", "90"],
    }
    res_mismatch = ocr_mod.read_image_text(png_bytes, expected_lang="hi")
    assert res_mismatch.low_confidence is True
    assert "script_mismatch" in res_mismatch.reason

    # Mocked Tesseract returning very low confidence -> low_confidence
    fake_pytess.image_to_data = lambda img, lang="", output_type="": {
        "text": ["blurry"],
        "conf": ["15"],
    }
    res_low = ocr_mod.read_image_text(png_bytes)
    assert res_low.low_confidence is True


def test_ocr_and_asr_edge_branches(monkeypatch: pytest.MonkeyPatch) -> None:
    # Empty image bytes -> low_confidence
    assert ocr_mod.read_image_text(b"").low_confidence is True
    # Strict mode rejects plain text fixtures
    monkeypatch.setenv("KAVACH_OCR_PROVIDER", "strict")
    assert ocr_mod.read_image_text(b"plain text fixture").low_confidence is True
    monkeypatch.delenv("KAVACH_OCR_PROVIDER", raising=False)
    # Empty whitespace fixture -> low_confidence
    assert ocr_mod.read_image_text(b"   ").low_confidence is True
    # Script counts across all 5 scripts
    counts = ocr_mod.count_script_chars("abc அ क అ അ")
    assert all(counts[k] >= 1 for k in ("en", "ta", "hi", "te", "ml"))
    # Latin entity extractor pulls UPI, URL, phone, amount, APK
    extracted = ocr_mod.extract_latin_entities_only("garbled fast@okaxis https://a.xyz 9876543210 Rs 500 app.apk")
    assert "fast@okaxis" in extracted and "https://a.xyz" in extracted and "app.apk" in extracted

    # ASR default (planned) -> low_confidence
    assert ocr_mod.transcribe_audio_bytes(b"").low_confidence is True
    assert ocr_mod.transcribe_audio_bytes(b"audio bytes").low_confidence is True
    # ASR fake mode works when explicitly set
    monkeypatch.setenv("KAVACH_ASR_PROVIDER", "fake")
    asr_ok = ocr_mod.transcribe_audio_bytes(b"Send Rs 5000 to scam@ybl", lang_hint="en")
    assert asr_ok.low_confidence is False
    assert "scam@ybl" in asr_ok.text
    # ASR faster_whisper fallback when not installed
    monkeypatch.setenv("KAVACH_ASR_PROVIDER", "faster_whisper")
    assert ocr_mod.transcribe_audio_bytes(b"audio bytes").low_confidence is True

    # Mocked faster_whisper happy path and low-confidence path
    class _FakeSeg:
        def __init__(self, t: str) -> None:
            self.text = t

    class _FakeWhisper:
        def __init__(self, *_a: Any, **_k: Any) -> None:
            pass

        def transcribe(self, _path: str, language: str | None = None) -> tuple[list[Any], Any]:
            info = types.SimpleNamespace(language=language or "ta", language_probability=0.91)
            return [_FakeSeg("Pay Rs 5000 to scam@ybl")], info

    monkeypatch.setitem(sys.modules, "faster_whisper", types.SimpleNamespace(WhisperModel=_FakeWhisper))
    fw_ok = ocr_mod.transcribe_audio_bytes(b"OggS_audio", lang_hint="ta")
    assert fw_ok.low_confidence is False
    assert fw_ok.provider.startswith("faster_whisper:")
    monkeypatch.delenv("KAVACH_ASR_PROVIDER", raising=False)

    # Tesseract + RapidOCR both unavailable -> ocr_unavailable
    monkeypatch.setattr(ocr_mod, "_run_tesseract_ocr", lambda _b: None)
    monkeypatch.setattr(ocr_mod, "_run_rapidocr", lambda _b: None)
    no_eng = ocr_mod.read_image_text(_make_png("hello"))
    assert no_eng.provider == "ocr_unavailable"
    assert no_eng.low_confidence is True

    # No-letters script quality check
    is_low_nl, reason_nl, _ = ocr_mod.check_ocr_script_quality("123456")
    assert is_low_nl is True and "no_readable_letters" in reason_nl
    assert ocr_mod.is_garbled_ocr_text("") is True

    # Engine branch: low_confidence without 'could_not_read' prefix gets prefixed cleanly
    dec = decide_verdict(ExtractionResult(raw_text="x", low_confidence=True, low_confidence_reason="blurry"), [])
    assert dec.verdict == "PAUSE"
    assert dec.reasons[0].startswith("could_not_read:")
