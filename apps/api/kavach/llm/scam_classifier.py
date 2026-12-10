"""Bounded LLM Scam-Signal Classifier with constrained JSON schema and verbatim span verification."""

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

_PROMPT_PATH = Path(__file__).resolve().parent / "prompts" / "scam_classifier.txt"


def _none_to_str(v: Any) -> Any:
    return "" if v is None else v


def _none_to_list(v: Any) -> Any:
    return [] if v is None else v


SafeStr = Annotated[str, BeforeValidator(_none_to_str)]
SafeStrList = Annotated[list[str], BeforeValidator(_none_to_list)]

RequestedActionType = Literal[
    "call_number",
    "click_link",
    "press_keypad",
    "share_personal_info",
    "update_identity_docs",
    "transfer_money",
    "install_app",
    "contact_authority",
    "none",
]

ScamSignalType = Literal[
    "investment_manipulation",
    "electricity_utility_impersonation",
    "aadhaar_pan_phishing",
    "fake_kyc_update",
    "suspicious_customer_support",
    "digital_arrest_threat",
    "government_impersonation",
    "payment_link_manipulation",
    "job_internship_fraud",
    "credential_collection",
]


class MessageContext(BaseModel):
    meaning: SafeStr = ""
    is_informational_notification: bool = False
    urgency_detected: bool = False
    authority_impersonation: bool = False
    persuasion_techniques: SafeStrList = Field(default_factory=list)


class EvidenceSpan(BaseModel):
    quote: SafeStr = ""
    signal: SafeStr = ""
    verified_in_input: bool = False
    start: int | None = None
    end: int | None = None


class RiskHypotheses(BaseModel):
    observed_evidence: SafeStrList = Field(default_factory=list)
    possible_indicators: SafeStrList = Field(default_factory=list)
    legitimate_explanations: SafeStrList = Field(default_factory=list)
    severity: Literal["high", "medium", "low", "none"] = "none"


class ClassifierUncertainty(BaseModel):
    unverified_claims: SafeStrList = Field(default_factory=list)
    missing_information: SafeStrList = Field(default_factory=list)
    legitimate_explanations: SafeStrList = Field(default_factory=list)


class ScamClassifierOutput(BaseModel):
    message_context: MessageContext = Field(default_factory=MessageContext)
    sender_intent: SafeStr = "unclear"
    requested_action: RequestedActionType = "none"
    scam_signals: list[ScamSignalType] = Field(default_factory=list)
    evidence_spans: list[EvidenceSpan] = Field(default_factory=list)
    risk_hypotheses: RiskHypotheses = Field(default_factory=RiskHypotheses)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    uncertainty: ClassifierUncertainty = Field(default_factory=ClassifierUncertainty)
    verification_requirements: SafeStrList = Field(default_factory=list)
    language_detected: Literal["en", "ta", "hi", "te", "ml"] = "en"


# Compact constrained JSON schema for Ollama grammar-guided decoding
OLLAMA_CLASSIFIER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "message_context": {
            "type": "object",
            "properties": {
                "meaning": {"type": "string"},
                "is_informational_notification": {"type": "boolean"},
                "urgency_detected": {"type": "boolean"},
                "authority_impersonation": {"type": "boolean"},
                "persuasion_techniques": {"type": "array", "items": {"type": "string"}},
            },
            "required": [
                "meaning",
                "is_informational_notification",
                "urgency_detected",
                "authority_impersonation",
                "persuasion_techniques",
            ],
        },
        "sender_intent": {"type": "string"},
        "requested_action": {
            "type": "string",
            "enum": [
                "call_number",
                "click_link",
                "press_keypad",
                "share_personal_info",
                "update_identity_docs",
                "transfer_money",
                "install_app",
                "contact_authority",
                "none",
            ],
        },
        "scam_signals": {
            "type": "array",
            "items": {
                "type": "string",
                "enum": [
                    "investment_manipulation",
                    "electricity_utility_impersonation",
                    "aadhaar_pan_phishing",
                    "fake_kyc_update",
                    "suspicious_customer_support",
                    "digital_arrest_threat",
                    "government_impersonation",
                    "payment_link_manipulation",
                    "job_internship_fraud",
                    "credential_collection",
                ],
            },
        },
        "evidence_spans": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "quote": {"type": "string"},
                    "signal": {"type": "string"},
                },
                "required": ["quote", "signal"],
            },
        },
        "risk_hypotheses": {
            "type": "object",
            "properties": {
                "observed_evidence": {"type": "array", "items": {"type": "string"}},
                "possible_indicators": {"type": "array", "items": {"type": "string"}},
                "legitimate_explanations": {"type": "array", "items": {"type": "string"}},
                "severity": {"type": "string", "enum": ["high", "medium", "low", "none"]},
            },
            "required": ["observed_evidence", "possible_indicators", "legitimate_explanations", "severity"],
        },
        "confidence": {"type": "number"},
        "uncertainty": {
            "type": "object",
            "properties": {
                "unverified_claims": {"type": "array", "items": {"type": "string"}},
                "missing_information": {"type": "array", "items": {"type": "string"}},
                "legitimate_explanations": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["unverified_claims", "missing_information", "legitimate_explanations"],
        },
        "verification_requirements": {"type": "array", "items": {"type": "string"}},
        "language_detected": {"type": "string", "enum": ["en", "ta", "hi", "te", "ml"]},
    },
    "required": [
        "message_context",
        "sender_intent",
        "requested_action",
        "scam_signals",
        "evidence_spans",
        "risk_hypotheses",
        "confidence",
        "uncertainty",
        "verification_requirements",
        "language_detected",
    ],
}


@dataclass(frozen=True)
class ClassifierOutcome:
    invoked: bool
    status: Literal["executed", "not_executed", "fallback"]
    data: dict[str, Any] | None = None
    telemetry: dict[str, Any] = field(default_factory=dict)
    error: str | None = None


def _ground_and_scrub(output: ScamClassifierOutput, raw_text: str) -> ScamClassifierOutput:
    """Verify every quoted evidence span verbatim in raw_text and scrub banned safety words."""
    lower_raw = (raw_text or "").lower()
    grounded_spans: list[EvidenceSpan] = []
    for sp in output.evidence_spans[:10]:
        q = sp.quote.strip()
        if q:
            idx = lower_raw.find(q.lower())
            if idx != -1:
                grounded_spans.append(
                    sp.model_copy(
                        update={
                            "quote": raw_text[idx : idx + len(q)],
                            "verified_in_input": True,
                            "start": idx,
                            "end": idx + len(q),
                        }
                    )
                )
                continue
        grounded_spans.append(
            sp.model_copy(update={"quote": "", "verified_in_input": False, "start": None, "end": None})
        )

    meaning = output.message_context.meaning
    if contains_banned_word(meaning):
        meaning = "Model summary withheld due to safety-word policy."

    return output.model_copy(
        update={
            "message_context": output.message_context.model_copy(update={"meaning": meaning}),
            "evidence_spans": grounded_spans,
        }
    )


def classify_scam_signals(
    raw_text: str,
    *,
    provider: str | None = None,
    model: str | None = None,
    timeout: float | None = None,
    max_retries: int = 1,
) -> ClassifierOutcome:
    """Run the bounded LLM scam-signal classifier with constrained JSON schema decoding."""
    active_provider = (provider or LLM_PROVIDER).strip().lower()
    active_model = model or LLM_MODEL

    if active_provider == "fake":
        return ClassifierOutcome(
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
            },
            error=None,
        )

    if not (raw_text or "").strip():
        return ClassifierOutcome(
            invoked=False,
            status="not_executed",
            data=None,
            telemetry={"provider": active_provider, "model": active_model, "invoked": False, "latency_ms": 0.0},
            error="empty_input",
        )

    prompt = _PROMPT_PATH.read_text(encoding="utf-8").replace(
        "{UNTRUSTED_TEXT}", wrap_untrusted_input(raw_text[:2000])
    )
    try:
        call = generate_json_with_telemetry(
            prompt,
            provider=active_provider,
            model=active_model,
            num_predict=640,
            num_ctx=2048,
            timeout=timeout,
            max_retries=max_retries,
            json_schema=OLLAMA_CLASSIFIER_SCHEMA if active_provider == "ollama" else None,
        )
    except UpstreamProviderError as exc:
        return ClassifierOutcome(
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
        validated = ScamClassifierOutput.model_validate(parsed)
        grounded = _ground_and_scrub(validated, raw_text)
        return ClassifierOutcome(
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
        return ClassifierOutcome(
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
