"""Explainer orchestrator: template first, optional LLM explain(), always gated by safety_validator."""

from __future__ import annotations

from kavach.providers.base import EvidenceRecord, Explainer, FakeExplainer
from kavach.safety.validator import ValidationOutcome, validate_reply


def produce_reply(
    evidence: EvidenceRecord,
    *,
    lang: str = "en",
    explainer: Explainer | None = None,
) -> ValidationOutcome:
    """Generate a reply via provider explainer and enforce safety_validator with template fallback."""
    adapter = explainer or FakeExplainer()
    raw = adapter.explain(evidence, lang=lang)
    return validate_reply(raw, evidence, lang=lang)
