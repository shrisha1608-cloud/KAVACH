# Kavach — Evaluation Report (`submission/EVAL_REPORT.md`)

> Every metric below is labeled by split (`human blind` / `synthetic held-out` / `dev`). **Do not cite `dev` scores as real-world accuracy.**

## 1. Headline Evaluation Results

| Split | Label | Cases | Accuracy | Risky Recall | Risky Precision | FPR |
|---|---|---:|---:|---:|---:|---:|
| `eval/cases_human_blind/human_blind.yaml` | **human blind** | **Pending** | — | — | — | — |
| `eval/cases_heldout_v2/heldout_v2.yaml` | **synthetic held-out** | 40 (8/lang) | **90.0%** (36/40) | **95.0%** (19/20) | **86.36%** (19/22) | **15.0%** (3/20) |
| `eval/cases_heldout/` (`run_eval.py`) | **synthetic held-out** | 40 | **92.5%** (37/40) | **100.0%** (actionable) / **86.96%** (STOP) | **100.0%** | **0.0%** |
| `eval/cases_dev/unseen_v1_now_dev.yaml` | **dev** | 50 | **100.0%** (50/50) | **100.0%** | **100.0%** | **0.0%** |
| `eval/cases/` (`run_eval.py`) | **dev** | 172 | **100.0%** (172/172) | **100.0%** | **100.0%** | **0.0%** |

## 2. 3-Way Gated LLM Evaluation (`eval/reports/three_way_heldout_v2.json`, `ollama:qwen2.5:3b` CPU)
- **`rules_only`**: Recall `0.80`, FPR `0.60` (10-case stratified slice), p95 `17 ms`, `0` LLM calls, ₹0/check.
- **`rules_plus_gated_llm`**: Recall `0.80` (`+0.0`), FPR `0.60` (`+0.0`), p95 `24,077 ms` (CPU timeouts fell back safely to rules), ₹0/check.
- **`llm_only`**: Recall `0.00`, FPR `0.00`, p95 `16,030 ms` (CPU timeouts).
- **Result:** Gated LLM second opinion is **OFF by default** (`KAVACH_LLM_SECOND_OPINION=false`) on CPU because recall gain was `0.0` under the production latency budget.

## 3. Automated Quality Gates
- **Backend:** `ruff` (`0`), `mypy` (`0`, `59` files), `pytest` (`119 passed`, **88% whole-project coverage**, **`ocr.py` 94%**, **100.00%** on `verdict/engine.py`, `verdict/escalation.py`, `safety/validator.py`).
- **Frontend:** `tsc --noEmit` (`0`), `vitest` (`5` files, `40 passed`), `next build` (`59/59` static pages, self-hosted `next/font/local`).
