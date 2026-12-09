# Kavach — Evaluation Report (`submission/EVAL_REPORT.md`)

> Generated strictly from real runs of `eval/run_eval.py --strict`, `eval/run_hybrid_eval.py`, `tools/load_test.py`, `pytest --cov`, and `vitest`. All evaluation cases are **synthetic or adapted from public regulator advisories** (zero real personal data).

## 1. 212-Case 5-Language Evaluation (`eval/reports/latest.json`)
- **Total cases:** `212` (`172` `dev` baseline + `40` `heldout_synthetic` stress cases across unseen fraud, adversarial evasion, legitimate communications, Tanglish/Hinglish/Tenglish/Manglish code-mix, OCR/ASR noise, prompt injection, and subtle paraphrases)
- **`dev` Split (`172` cases):** **`100.0%`** verdict accuracy · **`100.0%`** STOP Precision / Recall / F1 · **`0`** banned-word violations
- **`heldout_synthetic` Split (`40` cases):** **`92.5%`** verdict accuracy · **`100.0%`** STOP Precision · **`87.0%`** STOP Recall · **`93.0%`** STOP F1 · **`13.0%`** STOP FNR
  - **Honest Failure Analysis:** The 3 subtle paraphrased scams (`ho_038`–`ho_040`) did not hit a deterministic `STOP` regex and fell back safely to `PAUSE` (**`100.0%`** Actionable Risk `STOP+PAUSE` recall; expected labels were NOT modified).
- **Decided by rules alone:** **`100.0%`** · **Banned-word violations:** **`0`**

## 2. Live 3-Way Hybrid Evaluation (`eval/reports/hybrid_benchmark.json`)
- Compared **Deterministic-only** vs **Live Ollama `qwen2.5:3b` LLM-only** vs **Combined KAVACH Hybrid** on 6 held-out stress cases.
- **Key finding:** Live `qwen2.5:3b` flagged subtle paraphrase `ho_038` (`100%` verbatim span grounding) and resisted prompt injection `ho_033`, while over-flagging legitimate `@valid` handle `ho_022` (prevented by Kavach's deterministic SEBI `@valid` check). See `docs/LLM_INTELLIGENCE_REPORT.md`.

## 3. Concurrent Load Test (`docs/PERFORMANCE_REPORT.md`)
- `200` mixed 5-language requests across `8` threads (`tools/load_test.py`): **`200.9 req/s`**, **`0.0%`** errors, **p50 `28.43 ms`**, **p95 `38.50 ms`**, **p99 `124.58 ms`**.

## 4. Automated Test & Coverage Summary
- **Backend (`pytest`):** `45 passed, 0 failed` (`100.00%` coverage on `kavach/verdict/engine.py` and `kavach/safety/validator.py`).
- **Frontend (`vitest` + `next build`):** `37 passed, 0 failed`; `59/59` static pages across 5 locales.

## 5. Pilot Status
**Pilot not yet run.** All dashboard time-series figures are explicitly labelled **"Synthetic demo data"**.
