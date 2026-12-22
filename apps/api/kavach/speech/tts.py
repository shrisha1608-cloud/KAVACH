"""Modular optional IndicF5 Text-to-Speech integration with timeout & graceful fallback.

Voice quality has NOT been validated with human listening tests yet. Speech generation is strictly
optional so the core KAVACH text/WhatsApp pipeline continues to operate normally if TTS is disabled
or unreachable.
"""

from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Literal

from kavach.config import TTS_PROVIDER
from kavach.explain.templates import SUPPORTED_LOCALES
from kavach.providers.base import FakeSpeaker

INDICF5_URL = os.getenv("KAVACH_INDICF5_URL", "").strip().rstrip("/")
TTS_TIMEOUT_SECONDS = float(os.getenv("KAVACH_TTS_TIMEOUT_SECONDS", "6.0"))

_INDICF5_LANG_MAP = {
    "ta": "ta-IN",
    "en": "en-IN",
    "hi": "hi-IN",
    "te": "te-IN",
    "ml": "ml-IN",
}


@dataclass(frozen=True)
class TTSResult:
    status: Literal["generated", "fallback", "unavailable"]
    provider: str
    language: str
    mime_type: str
    audio_base64: str | None
    duration_ms: float
    fallback_used: bool
    error: str | None = None
    voice_quality_validated: bool = False
    is_playable_audio: bool = False


class IndicF5Speaker:
    """HTTP adapter for an optional self-hosted AI4Bharat IndicF5 TTS microservice."""

    def __init__(self, *, endpoint_url: str | None = None, timeout: float | None = None) -> None:
        self.endpoint_url = (endpoint_url if endpoint_url is not None else INDICF5_URL).strip().rstrip("/")
        self.timeout = TTS_TIMEOUT_SECONDS if timeout is None else timeout

    def speak(self, text: str, lang: str) -> bytes:
        if not self.endpoint_url:
            raise RuntimeError("KAVACH_INDICF5_URL is not configured.")
        loc = lang if lang in SUPPORTED_LOCALES else "ta"
        payload = json.dumps(
            {
                "text": text[:600],
                "language": _INDICF5_LANG_MAP[loc],
                "locale": loc,
                "format": "wav",
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            f"{self.endpoint_url}/synthesize",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return bytes(resp.read())


def synthesize_speech(
    text: str,
    *,
    lang: str = "ta",
    provider: str | None = None,
    endpoint_url: str | None = None,
    timeout: float | None = None,
) -> TTSResult:
    """Generate optional voice reply via IndicF5 or FakeSpeaker; degrades cleanly without crashing."""
    t0 = time.perf_counter()
    active_provider = (provider or TTS_PROVIDER).strip().lower()
    loc = lang if lang in SUPPORTED_LOCALES else "ta"
    cleaned = (text or "").strip()

    if not cleaned:
        return TTSResult(
            status="unavailable",
            provider=active_provider,
            language=loc,
            mime_type="audio/wav",
            audio_base64=None,
            duration_ms=round((time.perf_counter() - t0) * 1000, 2),
            fallback_used=True,
            error="Empty text cannot be synthesized.",
        )

    if active_provider == "fake":
        raw = FakeSpeaker().speak(cleaned, loc)
        return TTSResult(
            status="generated",
            provider="fake",
            language=loc,
            mime_type="application/octet-stream",
            audio_base64=base64.b64encode(raw).decode("ascii"),
            duration_ms=round((time.perf_counter() - t0) * 1000, 2),
            fallback_used=False,
            error=None,
        )

    if active_provider == "indicf5":
        speaker = IndicF5Speaker(endpoint_url=endpoint_url, timeout=timeout)
        try:
            audio = speaker.speak(cleaned, loc)
            return TTSResult(
                status="generated",
                provider="indicf5",
                language=loc,
                mime_type="audio/wav",
                audio_base64=base64.b64encode(audio).decode("ascii"),
                duration_ms=round((time.perf_counter() - t0) * 1000, 2),
                fallback_used=False,
                error=None,
                is_playable_audio=True,
            )
        except (TimeoutError, urllib.error.URLError, RuntimeError, OSError) as exc:
            return TTSResult(
                status="fallback",
                provider="indicf5",
                language=loc,
                mime_type="audio/wav",
                audio_base64=None,
                duration_ms=round((time.perf_counter() - t0) * 1000, 2),
                fallback_used=True,
                error=f"IndicF5 unavailable ({type(exc).__name__}): {exc}. Delivered text-only reply.",
            )

    return TTSResult(
        status="unavailable",
        provider=active_provider,
        language=loc,
        mime_type="audio/wav",
        audio_base64=None,
        duration_ms=round((time.perf_counter() - t0) * 1000, 2),
        fallback_used=True,
        error=f"Unsupported TTS provider: {active_provider}",
    )
