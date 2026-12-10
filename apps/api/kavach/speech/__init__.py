"""Optional modular Text-to-Speech (TTS) providers for Kavach (fake | indicf5)."""

from kavach.speech.tts import IndicF5Speaker, TTSResult, synthesize_speech

__all__ = ["IndicF5Speaker", "TTSResult", "synthesize_speech"]
