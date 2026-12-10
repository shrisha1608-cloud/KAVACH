# Kavach — Evaluation Report (`submission/EVAL_REPORT.md`)

> All evaluation cases are **synthetic or adapted from public regulator advisories** (zero real personal data; human pilot not yet run).

## 1. Deterministic 212-Case Evaluation (`eval/run_eval.py --strict`, offline `KAVACH_LLM_PROVIDER=fake`)
- **Total cases:** `212` (`172` `dev` + `40` `heldout_synthetic`)
- **`dev` Split (`172` cases):** `172/172` verdict match, `0` banned-word violations
- **`heldout_synthetic` Split (`40` cases):** `37/40` exact verdict match (`3` subtle paraphrases `ho_038`–`ho_040` safely fell back to `PAUSE`; `0` banned-word violations)

## 2. Live Local Ollama Measurement (This Session, `qwen2.5:3b` on CPU)
- **Single-case SSE + Escalation (`ho_038`, `KAVACH_LLM_TIMEOUT_SECONDS=45`):**
  - Deterministic verdict (`PAUSE`) streamed at `+21.4 ms`.
  - Final hybrid result (`STOP`, `escalated=True`, `safety_accepted=True`, `llm_reply_present=True`) arrived at `+56,736.7 ms`.
  - Raw counts (`1` case run): `1` escalated, `1` correct, `0` rejected by `safety/validator.py`, `1` Layer-2 judge timeout at `4.0s`.
- **Full 3-way held-out Ollama benchmark (`qwen2.5:3b` / `qwen3:4b`):** **not measured** (CPU-only run exceeded 300s and was canceled).

## 3. Automated Test & Build Gates (This Session)
- **Backend:** `ruff` (`0` errors), `mypy` (`0` issues, `55` files), `pytest` (`61 passed`, `100.00%` coverage on `verdict/engine.py`, `verdict/escalation.py`, `safety/validator.py`).
- **Frontend:** `vitest` (`4` files, `37 passed`), `next build` (`59/59` static pages).
