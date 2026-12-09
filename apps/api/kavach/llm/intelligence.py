"""Structured LLM Intelligence Engine: contextual understanding, claim extraction, scam reasoning, intent & uncertainty."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, Field, ValidationError

from kavach.config import LLM_PROVIDER
from kavach.llm.client import (
    LLM_MODEL,
    UpstreamProviderError,
    generate_json_with_telemetry,
    wrap_untrusted_input,
)
from kavach.llm.json_parse import parse_llm_json
from kavach.safety.validator import contains_banned_word

_PROMPT_PATH = Path(__file__).resolve().parent / "prompts" / "intelligence.txt"


def _none_to_str(v: Any) -> Any:
    return "" if v is None else v


def _none_to_list(v: Any) -> Any:
    return [] if v is None else v


SafeStr = Annotated[str, BeforeValidator(_none_to_str)]
SafeStrList = Annotated[list[str], BeforeValidator(_none_to_list)]


class ContextUnderstanding(BaseModel):
    message_summary: SafeStr = ""
    requested_user_action: SafeStr = "none"
    money_or_sensitive_info_requested: bool = False
    urgency_or_pressure_tactics: SafeStrList = Field(default_factory=list)
    authority_impersonation_detected: bool = False
    investment_persuasion_detected: bool = False
    language_detected: SafeStr = "en"


class ExtractedClaimItem(BaseModel):
    claim_text: SafeStr = ""
    category: SafeStr = "financial_claim"
    evidence_span: str | None = None
    span_found: bool = False
    span_start: int | None = None
    span_end: int | None = None


class ScamHypothesis(BaseModel):
    pattern: SafeStr = "none"
    observed_evidence: SafeStrList = Field(default_factory=list)
    model_hypothesis: SafeStr = ""
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class SenderIntent(BaseModel):
    primary_intent: SafeStr = "unclear"
    secondary_intents: SafeStrList = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class UncertaintyAnalysis(BaseModel):
    missing_information: SafeStrList = Field(default_factory=list)
    ambiguous_claims: SafeStrList = Field(default_factory=list)
    conflicting_signals: SafeStrList = Field(default_factory=list)
    requires_external_verification: SafeStrList = Field(default_factory=list)
    cannot_reliably_infer: bool = False
    reason: SafeStr = ""


class LLMIntelligenceOutput(BaseModel):
    context_summary: ContextUnderstanding = Field(default_factory=ContextUnderstanding)
    extracted_claims: list[ExtractedClaimItem] = Field(default_factory=list)
    scam_hypotheses: list[ScamHypothesis] = Field(default_factory=list)
    sender_intent: SenderIntent = Field(default_factory=SenderIntent)
    uncertainty: UncertaintyAnalysis = Field(default_factory=UncertaintyAnalysis)


@dataclass(frozen=True)
class IntelligenceOutcome:
    invoked: bool
    status: Literal["executed", "not_executed", "fallback"]
    data: dict[str, Any] | None = None
    telemetry: dict[str, Any] = field(default_factory=dict)
    error: str | None = None


def _ground_claim_spans(output: LLMIntelligenceOutput, raw_text: str) -> LLMIntelligenceOutput:
    """Verify every LLM-cited evidence_span exists verbatim in raw_text; never allow fabricated spans."""
    lower_raw = (raw_text or "").lower()
    grounded_claims: list[ExtractedClaimItem] = []
    for item in output.extracted_claims[:12]:
        span = (item.evidence_span or "").strip()
        if span:
            idx = lower_raw.find(span.lower())
            if idx != -1:
                grounded_claims.append(
                    item.model_copy(
                        update={
                            "evidence_span": raw_text[idx : idx + len(span)],
                            "span_found": True,
                            "span_start": idx,
                            "span_end": idx + len(span),
                        }
                    )
                )
                continue
        grounded_claims.append(
            item.model_copy(
                update={
                    "evidence_span": None,
                    "span_found": False,
                    "span_start": None,
                    "span_end": None,
                }
            )
        )
    return output.model_copy(update={"extracted_claims": grounded_claims})


def _scrub_banned_words(output: LLMIntelligenceOutput) -> LLMIntelligenceOutput:
    """Reject or neutralise any banned safety-reassurance wording in model summaries."""
    summary = output.context_summary.message_summary
    if contains_banned_word(summary):
        summary = "Model summary withheld due to safety-word policy; see deterministic evidence."
    cleaned_hyps: list[ScamHypothesis] = []
    for h in output.scam_hypotheses[:6]:
        hyp_text = h.model_hypothesis
        if contains_banned_word(hyp_text):
            hyp_text = "Pattern hypothesis withheld due to safety-word policy."
        cleaned_hyps.append(h.model_copy(update={"model_hypothesis": hyp_text}))
    return output.model_copy(
        update={
            "context_summary": output.context_summary.model_copy(update={"message_summary": summary}),
            "scam_hypotheses": cleaned_hyps,
        }
    )


def analyze_message_with_llm(
    raw_text: str,
    *,
    provider: str | None = None,
    model: str | None = None,
    timeout: float | None = None,
    max_retries: int = 1,
) -> IntelligenceOutcome:
    """Run structured LLM intelligence analysis; cleanly report NOT_EXECUTED or fallback on failure."""
    active_provider = (provider or LLM_PROVIDER).strip().lower()
    active_model = model or LLM_MODEL

    if active_provider == "fake":
        return IntelligenceOutcome(
            invoked=False,
            status="not_executed",
            data=None,
            telemetry={
                "provider": "fake",
                "model": "none (deterministic_only)",
                "invoked": False,
                "json_valid": None,
                "fallback_used": True,
                "latency_ms": 0.0,
                "prompt_tokens": None,
                "completion_tokens": None,
            },
            error=None,
        )

    if not (raw_text or "").strip():
        return IntelligenceOutcome(
            invoked=False,
            status="not_executed",
            data=None,
            telemetry={
                "provider": active_provider,
                "model": active_model,
                "invoked": False,
                "json_valid": None,
                "fallback_used": True,
                "latency_ms": 0.0,
            },
            error="empty_input",
        )

    prompt_tpl = _PROMPT_PATH.read_text(encoding="utf-8")
    prompt = prompt_tpl.replace("{UNTRUSTED_TEXT}", wrap_untrusted_input(raw_text[:2000]))

    try:
        call = generate_json_with_telemetry(
            prompt,
            provider=active_provider,
            model=active_model,
            num_predict=420,
            num_ctx=2048,
            timeout=timeout,
            max_retries=max_retries,
        )
    except UpstreamProviderError as exc:
        return IntelligenceOutcome(
            invoked=True,
            status="fallback",
            data=None,
            telemetry={
                "provider": active_provider,
                "model": active_model,
                "invoked": True,
                "json_valid": False,
                "fallback_used": True,
                "latency_ms": 0.0,
                "error_kind": exc.kind,
            },
            error=f"{exc.kind}: {exc}",
        )

    try:
        parsed = parse_llm_json(call.text)
        validated = LLMIntelligenceOutput.model_validate(parsed)
        grounded = _scrub_banned_words(_ground_claim_spans(validated, raw_text))
        return IntelligenceOutcome(
            invoked=True,
            status="executed",
            data=grounded.model_dump(),
            telemetry={
                "provider": call.provider,
                "model": call.model,
                "invoked": True,
                "json_valid": True,
                "fallback_used": False,
                "latency_ms": call.latency_ms,
                "prompt_tokens": call.prompt_tokens,
                "completion_tokens": call.completion_tokens,
                "retries": call.retries,
                "trace_id": call.trace_id,
            },
            error=None,
        )
    except (ValueError, ValidationError) as exc:
        return IntelligenceOutcome(
            invoked=True,
            status="fallback",
            data=None,
            telemetry={
                "provider": call.provider,
                "model": call.model,
                "invoked": True,
                "json_valid": False,
                "fallback_used": True,
                "latency_ms": call.latency_ms,
                "prompt_tokens": call.prompt_tokens,
                "completion_tokens": call.completion_tokens,
                "retries": call.retries,
                "trace_id": call.trace_id,
                "error_kind": "schema_validation_failed",
            },
            error=f"schema_validation_failed: {exc}",
        )
