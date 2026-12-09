# KAVACH — Part 1: LLM Execution Path & Gap Analysis

**Repository:** `D:\kavach` (`main`, commit `469273f`)  
**Date:** 2026-12-10

---

## 1. Exact Traced Execution Path (Before Transformation)

Tracing `POST /sim/message` → `kavach.channels.simulator.run_check_pipeline()`:

1. `commands/parser.py:parse_command()` — deterministic WhatsApp command check.
2. `intake/normalise.py:normalise_input()` + `intake/language.py:detect_language_detailed()` — deterministic Unicode script & code-mix detection.
3. `extract/entities.py:extract_entities()` — **100% regex/YAML extraction**. Although `llm/prompts/extract.txt` exists on disk, **zero Python files import or invoke it**.
4. `checks/runner.py:run_all_checks()` — parallel deterministic checks (UPI, URL, RDAP, Web Risk, 10 YAML scam rules).
5. `verdict/engine.py:decide_verdict()` — pure deterministic verdict engine (`STOP | PAUSE | PROCEED_AFTER_NAMED_CHECK | NO_MONEY_OR_DATA_REQUEST | CANNOT_READ_INPUT`).
6. `explain/explainer.py:produce_reply()` — calls `FakeExplainer()` by default (`KAVACH_LLM_PROVIDER=fake`), or `LLMExplainer` when `ollama`/`openai_compat` is configured.
   - **Bug Found:** `llm/prompts/explain.txt` instructs the model to return `{"explanation": "..."}`, while `LLMExplainer.explain()` checked `parsed.get("reply")` — causing live LLM explanations to fail schema check and fall back silently!
7. `safety/validator.py:validate_reply()` + `safety/judge.py:run_safety_judge()` — Layer-1 deterministic banned-word/grounding check + Layer-2 optional LLM judge.

---

## 2. Why the LLM Appeared Under-Utilized (Root Causes)

| Gap | Root Cause in Code | Impact on Technical Judges |
| :--- | :--- | :--- |
| **No LLM Reasoning Before Checks** | `extract.txt` unused; no `analyze_message_with_llm()` stage exists | LLM appears bolted on at the very end purely for text rephrasing |
| **Schema Key Mismatch in `explain.txt`** | Prompt asked for `"explanation"`, code read `"reply"` | Live Ollama explanations failed validation and fell back to templates |
| **No Token / JSON / Trace Telemetry** | `llm/client.py` returned raw `str`, discarding Ollama `prompt_eval_count`, `eval_count`, latency, and `trace_id` | Cannot prove actual model inference or measure token/cost efficiency |
| **Under-the-Hood Panel Drops Telemetry** | `apps/web/app/[locale]/demo/page.tsx:244-293` receives `models_used` and `judge` in `DemoResult` but never renders either | Judges cannot see which model ran, whether JSON was valid, or what Layer-2 judge concluded |
| **No Template vs LLM Comparison** | API returns only final `reply`, not `template_reply` vs `llm_reply` vs `final_reply` | Impossible to see what the LLM added beyond rules |
| **Blocking Single-Shot Request** | `POST /sim/message` waits for entire pipeline before responding | When live Ollama runs (3–11s on CPU), UI shows only a spinner instead of immediate deterministic findings |
| **No Adversarial Playground** | Red-team scenarios exist only in pytest (`tests/test_redteam.py`) | Judges cannot interactively try prompt injections or evasion attacks in the UI |

---

## 3. Target Hybrid Architecture (Parts 2–12)

1. **LLM Intelligence Module (`kavach/llm/intelligence.py`):**
   - Performs structured **Contextual Understanding**, **Claim Extraction with Evidence Spans**, **Scam Pattern Reasoning** (distinguishing `observed_evidence` from `model_hypothesis`), **Intent Analysis**, and **Uncertainty Analysis**, validated via strict Pydantic models.
   - **Safety Invariant:** LLM hypotheses NEVER overwrite deterministic checks, NEVER fabricate external registry verification, and NEVER emit banned safety words. If a subtle scam misses regex rules, LLM high-confidence risk hypotheses transparently surface in synthesis and ensure at least `PAUSE` (when money/data intent is present) while preserving deterministic safety rules.
2. **Rich Model Orchestration (`kavach/llm/client.py`):**
   - `LLMCallResult` captures `provider`, `model`, `invoked`, `json_valid`, `latency_ms`, `prompt_tokens`, `completion_tokens`, `retries`, `trace_id`, `error_kind`.
   - Never pretends a deterministic fallback came from an LLM.
3. **Real 9-Stage Execution Trace + Staged SSE Endpoint (`POST /sim/message/stream`):**
   - Emits Stage 1 (`deterministic_ready`) immediately, then runs LLM intelligence + explanation + safety validation and emits `final_ready` with all 9 real stage timings (or `NOT_EXECUTED`).
4. **Judge-Grade Frontend (`/check` 3-Panel AI Investigation Workspace + `/demo` Intelligence Engine, Template vs LLM Comparison, and Adversarial Playground):**
   - Clickable highlighted message fragments, clear visual badges (`Model Inference`, `Deterministic Finding`, `Verified External`, `Unverified`), real model telemetry, and simplified public vs Judge/Technical navigation.
