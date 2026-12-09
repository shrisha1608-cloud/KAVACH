"""Explainer orchestrator: optional grounded LLM explain() with strict schema, telemetry & safety_validator fallback."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from kavach.config import LLM_PROVIDER
from kavach.explain.templates import SUPPORTED_LOCALES, VERDICT_LABELS, render_template
from kavach.llm.client import LLM_MODEL, UpstreamProviderError, generate_json_text
from kavach.llm.json_parse import parse_llm_json
from kavach.providers.base import EvidenceRecord, Explainer, FakeExplainer
from kavach.safety.validator import ValidationOutcome, validate_reply

_PROMPT_PATH = Path(__file__).resolve().parents[1] / "llm" / "prompts" / "explain.txt"


@dataclass(frozen=True)
class ExplanationComparison:
    template_reply: str
    llm_reply: str | None
    final_reply: str
    validation: ValidationOutcome
    llm_invoked: bool
    llm_error: str | None = None
    telemetry: dict[str, Any] = field(default_factory=dict)


class LLMExplainer:
    """Grounded LLM explainer that falls back to deterministic template on any error or schema violation."""

    def __init__(self, *, provider: str | None = None, model: str | None = None, max_retries: int = 1) -> None:
        self.provider = provider or LLM_PROVIDER
        self.model = model or LLM_MODEL
        self.max_retries = max_retries
        self.last_error: str | None = None
        self.last_raw_explanation: str | None = None

    def explain(self, evidence: EvidenceRecord, lang: str = "en") -> str:
        self.last_error = None
        self.last_raw_explanation = None
        loc = lang if lang in SUPPORTED_LOCALES else "en"
        template = _PROMPT_PATH.read_text(encoding="utf-8")
        prompt = (
            template.replace("{LANG}", loc)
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
            reply_val = parsed.get("reply") or parsed.get("explanation")
            if not isinstance(reply_val, str) or not reply_val.strip():
                self.last_error = "schema_missing_reply"
                return ""
            cleaned = reply_val.strip()
            self.last_raw_explanation = cleaned
            expected_label = VERDICT_LABELS[loc][evidence.verdict]
            if expected_label not in cleaned:
                return f"Verdict: {expected_label}\n{cleaned}"
            return cleaned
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


def produce_reply_detailed(
    evidence: EvidenceRecord,
    *,
    lang: str = "en",
    explainer: Explainer | None = None,
    provider: str | None = None,
    model: str | None = None,
) -> ExplanationComparison:
    """Produce template reply, optional real LLM reply (never fabricated), and safety-validated final reply."""
    loc = lang if lang in SUPPORTED_LOCALES else "en"
    template_reply = render_template(evidence, lang=loc)
    active_provider = (provider or LLM_PROVIDER).strip().lower()

    if explainer is not None:
        raw = explainer.explain(evidence, lang=loc)
        val = validate_reply(raw, evidence, lang=loc)
        if isinstance(explainer, LLMExplainer):
            llm_text = explainer.last_raw_explanation or (raw if raw else None)
            return ExplanationComparison(
                template_reply=template_reply,
                llm_reply=llm_text,
                final_reply=val.final_text,
                validation=val,
                llm_invoked=True,
                llm_error=explainer.last_error,
            )
        return ExplanationComparison(
            template_reply=template_reply,
            llm_reply=None,
            final_reply=val.final_text,
            validation=val,
            llm_invoked=False,
            llm_error=None,
        )

    if active_provider == "fake":
        val = validate_reply(template_reply, evidence, lang=loc)
        return ExplanationComparison(
            template_reply=template_reply,
            llm_reply=None,
            final_reply=val.final_text,
            validation=val,
            llm_invoked=False,
            llm_error=None,
        )

    llm_adapter = LLMExplainer(provider=active_provider, model=model)
    raw = llm_adapter.explain(evidence, lang=loc)
    val = validate_reply(raw, evidence, lang=loc)
    return ExplanationComparison(
        template_reply=template_reply,
        llm_reply=llm_adapter.last_raw_explanation,
        final_reply=val.final_text,
        validation=val,
        llm_invoked=True,
        llm_error=llm_adapter.last_error,
    )
