# Kavach — One-Pager (`submission/ONE_PAGER.md`)

**Team:** Shri Hari Varshaa Kumar (solo)  
**Product:** Kavach — a WhatsApp-first pause button for household money decisions in India.  
**Tagline:** *Forward it before you pay.*

## Problem
Indian senior citizens (55+) and first-time digital payers face relentless financial fraud over WhatsApp: fake SEBI-registered trading groups promising daily returns, "digital arrest" threats impersonating CBI/TRAI/police, urgent KYC phishing links, malicious `.apk` files, and UPI collect requests disguised as refunds.

## Solution
A user forwards any doubtful screenshot, link, QR code, APK name, or text message (voice notes: **planned**) to Kavach on WhatsApp. Kavach returns an evidence-backed verdict (`STOP`, `PAUSE`, `PROCEED_AFTER_NAMED_CHECK`, `NO_MONEY_OR_DATA_REQUEST`, `CANNOT_READ_INPUT`) in **5 Indian languages** (`ta` default, `en`, `hi`, `te`, `ml`), explicitly separating **what was checked**, **what could not be checked** (with official links like SEBI Check), and **one clear next step**. On **`STOP`**, a consented family guardian receives a **privacy-preserving alert** (never showing message content unless the user taps `SHARE`). If money was already sent (`PAID`), Kavach sends a thin **1930 + NCRP emergency action pack** (*"A freeze is not guaranteed, but fast reporting improves the chance."*).

## Open-Source LLM Architecture
- **Rules decide; LLMs never do.** A 100%-tested deterministic engine sets every verdict.
- **Model-independent adapters (`kavach/llm/client.py`):** Configured for local Ollama (`qwen3:4b`, `qwen2.5:3b`, `gemma4:e4b`, `qwen3-embedding:0.6b`) or OpenAI-compatible open-weight endpoints (`Sarvam-30B`), with two-layer safety validation (5-language banned-word & grounding validator + optional LLM judge) and deterministic template fallback.

## Measured Results (Real Runs — Zero Fabricated Numbers)
- **Offline Synthetic & Public-Advisory Eval (`eval/run_eval.py --strict`):** **`172/172` (`100.0%`)** verdict accuracy across all 5 languages (`en: 52`, `ta: 30`, `hi: 30`, `te: 30`, `ml: 30`), **`100.0%`** STOP precision & recall, **`100.0%`** rules-decided, **`0`** banned-word violations, **`1.0 ms` p95** deterministic latency.
- **Automated Test Suite:** `24` backend pytest tests passing (`100.0%` coverage on `verdict/engine.py` and `safety/validator.py`, incl. red-team suite) + `37` frontend Vitest tests passing (WCAG AA contrast `>= 4.5:1` light & dark, 5-locale key parity, `0` banned words).
- **Local CPU Ollama Benchmark (`docs/MODEL_BENCHMARK.md`):** `qwen2.5:3b` generated valid, grounded, zero-banned-word JSON explanations in `11.33 s` on CPU; `qwen3:4b` truncated at `100` tokens on CPU, confirming the necessity of Kavach's strict JSON parser + template fallback.
