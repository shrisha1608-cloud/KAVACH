# Kavach — Open-Source LLM Usage (`submission/LLM_USAGE.md`)

## Core Principle: Rules Decide, LLMs Understand & Explain

```mermaid
flowchart LR
    IN["Untrusted Input\n(Text / OCR / ASR)"] --> RE["Regex & Pattern Extractor\n(UPI, Homoglyphs, URLs, APKs)"]
    RE --> CHK["Deterministic Checks\n(SEBI @valid, Scam Rules, URLs)"]
    CHK --> VE["Pure Verdict Engine\n(100% Tested — NO LLM)"]
    VE --> EX["Optional LLM Explainer\n(Ollama / OpenAI-compat\nEvidence-Only Prompt)"]
    EX --> SV["Layer-1 Rule Safety Validator\n(5-Lang Banned Words, URL/Num/Verdict)"]
    SV --> JG["Layer-2 Optional LLM Judge\n(Ungrounded Fact Check)"]
    SV -->|Any Failure/Timeout| TPL["Deterministic 5-Lang Template"]
    JG -->|Violation| TPL
```

## Model Slot Configuration (`apps/api/kavach/llm/client.py`)

| Slot | Default / Benchmarked Model | Settings | Purpose | Fallback | Licence |
| --- | --- | --- | --- | --- | --- |
| **Explain** | `qwen3:4b` / `qwen2.5:3b` (Ollama local); `gemma4:e4b` / `Sarvam-30B` (candidate) | `temperature=0`, `format="json"`, `think=False`, `timeout=6s` | Rewrite deterministic `EvidenceRecord` into 1–2 elder-friendly sentences | Deterministic 5-lang template (`explain/templates.py`) | Apache-2.0 (`Qwen2.5`/`Qwen3`); confirm `Gemma 4` / `Sarvam-30B` from model cards before prod |
| **Safety Judge (Layer 2)** | `qwen3:4b` / `gemma4:e4b` | `temperature=0`, `num_predict=80`, `timeout=4s` | Binary JSON check (`{"violation": bool}`) for ungrounded facts | Layer-1 rule validator + template fallback | Same as above |
| **Extract (Fallback)** | `qwen3:4b` (when regex misses subtle phrasing) | `<untrusted_input>` wrapper, `temperature=0`, strict JSON | Structured entity & intent extraction | Regex-only extraction (`extract/entities.py`) | Same as above |
| **Vision (Low-OCR Fallback)** | `gemma4:e4b` (candidate, not pulled locally) | `vision.txt` untrusted-data prompt | Read blurry/styled screenshots when OCR confidence `< 0.45` | `CANNOT_READ_INPUT` verdict | To confirm from model card |

## Real Local Benchmark (`docs/MODEL_BENCHMARK.md`, Intel i5-1334U CPU)
- **`qwen2.5:3b`:** `11,330.7 ms`, valid JSON = `True`, banned words = `False`.
- **`qwen3:4b`:** Truncated at `num_predict=100` (`Unterminated JSON object`), cleanly handled by fallback.
- **`gemma4:e4b` & `phi4-mini`:** Skipped (`not_pulled_locally`).
