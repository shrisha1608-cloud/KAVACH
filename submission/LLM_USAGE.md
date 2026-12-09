# Kavach — Open-Source LLM Usage (`submission/LLM_USAGE.md`)

## Core Principle: Hybrid Intelligence — LLMs Understand, Extract, Reason & Explain; Rules Verify & Decide

```mermaid
flowchart LR
    IN["1. Input Processing\n(Text / OCR / ASR / 5-Lang)"] --> CTX["2–4. LLM Intelligence Engine\n(Context, Claim Spans, Scam Hypotheses,\nSender Intent, Uncertainty — Pydantic JSON)"]
    IN --> DET["3 & 5. Deterministic Extraction & Checks\n(UPI, Homoglyphs, 3-Hop URL, 10 Scam Rules)"]
    CTX --> SYN["6. Evidence Synthesis\n(Distinguishes Model Inference vs\nDeterministic vs Verified External)"]
    DET --> SYN
    SYN --> VE["Pure Verdict Engine\n(100% Tested — Rules Decide)"]
    VE --> EX["7. LLM Contextual Explanation\n(Evidence-Only Prompt, 5 Languages)"]
    EX --> SV["8. Layer-1 + Layer-2 Safety Validation\n(5-Lang Banned Words, Grounding, Judge)"]
    SV -->|Any Failure / Timeout / Violation| TPL["Deterministic 5-Lang Template"]
    SV --> FV["9. Final Verdict\n(HIGH RISK / NEEDS VERIFICATION / NO KNOWN RED FLAGS)"]
```

## Model Orchestration (`apps/api/kavach/llm/`)

| Slot | Implementation | Settings | Purpose | Grounding & Fallback |
| --- | --- | --- | --- | --- |
| **LLM Intelligence (`llm/intelligence.py`)** | `qwen2.5:3b` / `qwen3:4b` (Ollama) or OpenAI-compatible | `temperature=0`, `format="json"`, `think=False`, `<untrusted_input>`, `max_retries=1` | Contextual summary, claim extraction with verbatim `evidence_span` verification, scam-pattern hypotheses (`observed_evidence` vs `model_hypothesis`), sender intent, uncertainty analysis | Verifies every `evidence_span` verbatim against input; scrubs banned words; falls back honestly to `status="fallback"` / `NOT_EXECUTED` without fabricating output |
| **LLM Explanation (`explain/explainer.py`)** | `LLMExplainer` (`qwen2.5:3b` / `qwen3:4b`) | `temperature=0`, strict JSON, evidence-only prompt | Elder-friendly contextual explanation in 5 languages (`ta`, `en`, `hi`, `te`, `ml`), shown side-by-side against rule template in `TemplateVsLlmComparison` | Gated by `safety/validator.py` (100% coverage) + deterministic 5-language template fallback |
| **Layer-2 Safety Judge (`safety/judge.py`)** | Optional LLM judge (`qwen2.5:3b` / `qwen3:4b`) | `temperature=0`, `num_predict=80`, `timeout=4s` | Checks whether candidate explanation adds ungrounded facts or implies safety | Violation forces deterministic template fallback and logs `layer2_judge_violation` |

## Transparency & Non-Fabrication Guarantees
- Every LLM call records `LLMCallResult` (`provider`, `model`, `invoked`, `json_valid`, `latency_ms`, `prompt_tokens`, `completion_tokens`, `retries`, `trace_id`).
- The frontend **KAVACH INTELLIGENCE ENGINE** displays all 9 stages with real measured durations and marks unexecuted stages `NOT_EXECUTED`.
- Private chain-of-thought (`<think>`) is stripped by `llm/json_parse.py` and never exposed to users.
- See `docs/LLM_INTELLIGENCE_REPORT.md` and `docs/MODEL_BENCHMARK.md` for live local Ollama measurements.
