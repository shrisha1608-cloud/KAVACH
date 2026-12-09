"""Model-independent provider interfaces and offline FakeProvider adapters."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class Transcript:
    text: str
    language: str
    confidence: float = 1.0


@dataclass(frozen=True)
class ProviderEntity:
    kind: str
    value: str


@dataclass(frozen=True)
class ExtractionHint:
    entities: list[ProviderEntity] = field(default_factory=list)
    money_credential_intent: bool = False


@dataclass(frozen=True)
class ScamTypeGuess:
    scam_type: str | None
    confidence: float = 0.0


@dataclass(frozen=True)
class EvidenceRecord:
    verdict: str
    scam_type: str | None
    checked: list[str]
    not_checked: list[str]
    required_links: list[str]
    reasons: list[str]


class Transcriber(Protocol):
    def transcribe(self, audio: bytes, lang_hint: str | None = None) -> Transcript: ...


class Extractor(Protocol):
    def extract(self, text: str) -> ExtractionHint: ...


class Classifier(Protocol):
    def classify(self, text: str, entities: list[ProviderEntity]) -> ScamTypeGuess: ...


class Explainer(Protocol):
    def explain(self, evidence: EvidenceRecord, lang: str) -> str: ...


class Speaker(Protocol):
    def speak(self, text: str, lang: str) -> bytes: ...


class FakeTranscriber:
    def transcribe(self, audio: bytes, lang_hint: str | None = None) -> Transcript:
        decoded = audio.decode("utf-8", errors="ignore").strip()
        return Transcript(text=decoded, language=lang_hint or "ta", confidence=1.0)


class FakeExtractor:
    def extract(self, text: str) -> ExtractionHint:
        return ExtractionHint()


class FakeClassifier:
    def classify(self, text: str, entities: list[ProviderEntity]) -> ScamTypeGuess:
        return ScamTypeGuess(scam_type=None, confidence=0.0)


class FakeExplainer:
    def explain(self, evidence: EvidenceRecord, lang: str) -> str:
        from kavach.explain.templates import render_template

        return render_template(evidence, lang=lang)


class FakeSpeaker:
    def speak(self, text: str, lang: str) -> bytes:
        return f"FAKE_AUDIO:{lang}:{len(text)}".encode("utf-8")
