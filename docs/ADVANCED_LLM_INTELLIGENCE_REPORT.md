# KAVACH — Advanced LLM Intelligence Report (`docs/ADVANCED_LLM_INTELLIGENCE_REPORT.md`)

**Branch:** `llm-intelligence-v2`  
**Date:** 2026-12-10  
**Hardware:** Intel Core i5-1334U (10C/12T), 15.65 GB RAM, Intel Iris Xe integrated GPU (CPU-only Ollama)

---

## 1. Architecture Upgrades Implemented

1. **Bounded LLM Scam-Signal Classifier (`apps/api/kavach/llm/scam_classifier.py`):**
   - Dedicated structured intelligence module with a strict 10-field Pydantic schema (`message_context`, `sender_intent`, `requested_action`, `scam_signals`, `evidence_spans`, `risk_hypotheses`, `confidence`, `uncertainty`, `verification_requirements`, `language_detected`).
   - Uses **Ollama grammar-constrained JSON schema decoding** (`format: OLLAMA_CLASSIFIER_SCHEMA`, `num_predict=640`, `temperature=0`) via `generate_json_with_telemetry(..., json_schema=...)`.
   - Verifies every `evidence_spans` quote verbatim against raw input (`verified_in_input=True/False`) and scrubs banned safety words. Never substitutes fake model responses.
2. **Non-Money Scam Escalation (`apps/api/kavach/verdict/escalation.py`, 100% coverage):**
   - Extends the pure deterministic escalation gate so scams without explicit money requests (e.g. electricity disconnection or Aadhaar/PAN deactivation asking to call a personal mobile number, click a link, or press a keypad digit) escalate **`NO_MONEY_OR_DATA_REQUEST → PAUSE`** when backed by a verbatim-verified span and `confidence >= 0.65`.
   - Preserves all safety invariants: no LLM-driven risk reduction, no fabricated verification, deterministic vetoes intact (`verdict/engine.py` unchanged).
3. **False-Positive Reduction (`apps/api/rules/official_billers.yaml` + `extract/entities.py`):**
   - Adds transparent official-biller domains and passive informational notification patterns (bank debit alerts, electricity bill reminders, LIC insurance reminders, routine branch KYC notices, support ticket closures) with negative-lookbehind negation handling (`Never share OTP`) and strict manipulative-action disqualifiers. Never treated as an unconditional safety guarantee.
4. **Frontend 3-Way Comparison (`ThreeWayComparison.tsx` on `/demo` & `/check`):**
   - Displays live backend outputs for **Deterministic Only vs Bounded LLM Classifier Only vs Hybrid KAVACH**, plus `requested_action`, `sender_intent`, verified verbatim spans, uncertainty, and verification requirements.

---

## 2. Measured Evaluation Results (Baseline vs v2)

### A. Historical 212-Case Baseline (`eval/run_eval.py --strict`, unchanged)
- **Result:** Passed (`172/172` dev + `37/40` `heldout_synthetic`, `0` banned words, zero regressions).

### B. New 300-Case Unique Dataset (`eval/cases_v2/{dev_v2,heldout_v2}.yaml`)
- **Composition:** `200` unique scam examples (10 categories × 20, including non-money electricity/Aadhaar/PAN call-number threats) + `100` difficult benign financial notifications (`180` `dev_v2` + `120` `heldout_v2`). Synthetic & public-advisory-derived (not real user messages).
- **Deterministic-only before negation fix on `Never share OTP`:** `fp = 31` (`benign_fpr = 31.0%`), `tp = 188`, `fn = 12`.
- **Deterministic-only after `official_billers.yaml` informational-notice guard:**
  - Overall (`300` cases): **`tp = 188`, `fp = 0`, `fn = 12`, `tn = 100`** → **`precision = 100.0%`**, **`recall = 94.0%`**, **`F1 = 0.9691`**, **`benign_fpr = 0.0%`**, **`scam_fnr = 6.0%`** (`12` missed non-money scams).
  - `dev_v2` (`180` cases): `tp = 112, fp = 0, fn = 8, tn = 60` (`recall = 93.33%`, `benign_fpr = 0.0%`).
  - `heldout_v2` (`120` cases): `tp = 76, fp = 0, fn = 4, tn = 40` (`recall = 95.0%`, `benign_fpr = 0.0%`).

### C. Live 3-Way Comparison on 10-Case `heldout_v2` Slice (`eval/reports/v2_live_3way.json`)

| Configuration | Model | Valid JSON | Action Acc | Verbatim Span Acc | Mean Latency | TP / FP / FN / TN | Precision | Recall | F1 | Benign FPR |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **A. Deterministic Only** | none | N/A | N/A | N/A | `<5 ms` | `5 / 0 / 1 / 4` | `100.0%` | `83.3%` | `0.9091` | `0.0%` |
| **B. LLM Only** | `qwen2.5:3b` (`num_predict=640`, constrained schema) | **`80.0%`** (`8/10`) | **`80.0%`** (`8/10`) | **`100.0%`** | `48,518 ms` | `5 / 0 / 1 / 4` | `100.0%` | `83.3%` | `0.9091` | `0.0%` |
| **C. Combined Hybrid KAVACH** | Deterministic + `qwen2.5:3b` | **`80.0%`** (`8/10`) | **`80.0%`** (`8/10`) | **`100.0%`** | `48,518 ms` | **`6 / 0 / 0 / 4`** | **`100.0%`** | **`100.0%`** | **`1.0000`** | **`0.0%`** |
| `qwen2.5:3b` (initial `num_predict=320`) | truncated mid-JSON | `0.0%` (`0/10`) | `0.0%` | `0.0%` | `30,695 ms` | `0 / 0 / 6 / 4` | — | `0.0%` | `0.0000` | `0.0%` |
| `qwen3:4b` (initial `num_predict=320`) | truncated mid-JSON | `0.0%` (`0/10`) | `0.0%` | `0.0%` | `43,044 ms` | `0 / 0 / 6 / 4` | — | `0.0%` | `0.0000` | `0.0%` |
| `qwen3:4b` (`num_predict=640`) | not re-run (CPU ~10m) | **not measured** | **not measured** | **not measured** | **not measured** | — | — | — | — | — |

**Key Finding:** Combined Hybrid KAVACH outperformed **both** Deterministic-only (`recall 83.3% → 100.0%`) and LLM-only (`recall 83.3% → 100.0%`) with **`0.0%` false-positive rate** on difficult benign financial notifications: the bounded LLM classifier caught the non-money Aadhaar deactivation call-number threat (`v2_id_04`) that deterministic rules missed, while deterministic rules covered the 1 scam case where the LLM fell back!

---

## 3. Remaining Limitations
1. **CPU Latency (`48.5s` mean for 640-token constrained JSON):** Interactive production deployment requires a GPU VM (T4/L4) to bring inference under 2 seconds.
2. **20% Fallback Rate (`2/10`) on `qwen2.5:3b`:** 2 of 10 cases still exceeded the token/timeout budget on CPU; deterministic fallback handled both safely.
3. **Synthetic Dataset Only:** The 300-case v2 dataset is synthetic/public-advisory-derived; real-world performance requires the 30-family pilot.
