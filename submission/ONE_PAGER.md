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

## Measured Results (Real Runs — Explicitly Labeled by Split)
- **Human-Blind Evaluation (`eval/cases_human_blind/human_blind.yaml`):** **Pending** (human-written real-world dataset not yet supplied).
- **Frozen Synthetic Held-Out v2 (`eval/cases_heldout_v2/heldout_v2.yaml`, 40 cases, 8/lang, untuned):** **`90.0%`** accuracy (`36/40`), **`95.0%`** risky recall (`19/20`), **`86.36%`** risky precision, **`15.0%`** FPR (`3/20`), **`3 ms` p95** deterministic latency.
- **Dev Regression Sets (explicitly `dev`, NOT real-world accuracy):** `172/172` (`100.0%`) on `eval/cases/` and `50/50` (`100.0%`) on `eval/cases_dev/unseen_v1_now_dev.yaml` (`0` banned-word violations).
- **3-Way Gated LLM Benchmark (`ollama:qwen2.5:3b` on CPU):** `rules_only` achieved `17 ms` p95 vs `24,077 ms` for `rules_plus_gated_llm` (`0.0` recall gain due to CPU timeouts), so the gated LLM second opinion is **OFF by default** (`KAVACH_LLM_SECOND_OPINION=false`) until GPU inference is provisioned.
- **Automated Quality & Build Gates:** `119` backend `pytest` tests passing (**88% whole-project coverage**, **94% `ocr.py`**, **100.00%** on `kavach.verdict` and `kavach.safety.validator`), `40` frontend Vitest tests passing (`0` banned words / false-reassurance phrases across all 5 locales), and `next build` passing (`59/59` static pages with self-hosted `next/font/local`).
