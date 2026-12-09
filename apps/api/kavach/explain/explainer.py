"""Explainer orchestrator: optional grounded LLM explain() with strict schema & safety_validator fallback."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from kavach.config import LLM_PROVIDER
from kavach.llm.client import UpstreamProviderError, generate_json_text
from kavach.llm.json_parse import parse_llm_json
from kavach.providers.base import EvidenceRecord, Explainer, FakeExplainer
from kavach.safety.validator import ValidationOutcome, validate_reply

_PROMPT_PATH = Path(__file__).resolve().parents[1] / "llm" / "prompts" / "explain.txt"


class LLMExplainer:
    """Grounded LLM explainer that falls back to empty string (triggering deterministic template) on any error."""

    def __init__(self, *, provider: str | None = None, model: str | None = None, max_retries: int = 1) -> None:
        self.provider = provider or LLM_PROVIDER
        self.model = model
        self.max_retries = max_retries
        self.last_error: str | None = None

    def explain(self, evidence: EvidenceRecord, lang: str = "en") -> str:
        self.last_error = None
        template = _PROMPT_PATH.read_text(encoding="utf-8")
        prompt = (
            template.replace("{LANG}", lang)
            .replace("{JSON}", json.dumps(asdict(evidence), ensure_ascii=False))
        )
        try:
            raw = generate_json_text(
                prompt,
                model=self.model,
                provider=self.provider,
                num_predict=220,
                max_retries=self.max_retries,
            )
            parsed = parse_llm_json(raw)
            reply = parsed.get("reply")
            if not isinstance(reply, str) or not reply.strip():
                self.last_error = "schema_missing_reply"
                return ""
            return reply.strip()
        except (UpstreamProviderError, ValueError) as exc:
            self.last_error = str(exc)
            return ""


def produce_reply(
    evidence: EvidenceRecord,
    *,
    lang: str = "en",
    explainer: Explainer | None = None,
) -> ValidationOutcome:
    """Generate a reply via provider explainer and enforce safety_validator with template fallback."""
    if explainer is not None:
        adapter: Explainer = explainer
    elif LLM_PROVIDER != "fake":
        adapter = LLMExplainer(provider=LLM_PROVIDER)
    else:
        adapter = FakeExplainer()
    raw = adapter.explain(evidence, lang=lang)
    return validate_reply(raw, evidence, lang=lang)
