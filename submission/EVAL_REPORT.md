# Kavach — Evaluation Report (`submission/EVAL_REPORT.md`)

> Generated strictly from real runs of `eval/run_eval.py --strict`, `pytest --cov`, `vitest`, and `eval/run_bench.py`. All evaluation cases are **synthetic or adapted from public regulator advisories** (zero real personal data).

## 1. 172-Case 5-Language Evaluation (`eval/reports/latest.json`)
- **Total cases:** `172` (`22` core + `150` balanced 5-language suite: `30` investment/trading, `20` digital arrest, `20` KYC/link, `15` APK/remote, `15` job/fee/lottery, `10` refund/collect, `25` benign, `15` `PROCEED_AFTER_NAMED_CHECK`)
- **Verdict accuracy:** **`100.00%`** (`172/172`)
- **STOP precision / recall:** **`100.00%`** / **`100.00%`**
- **Decided by rules alone:** **`100.00%`**
- **Banned-word violations:** **`0`**
- **Deterministic latency p50 / p95:** **`0.0 ms`** / **`1.0 ms`**
- **Cost per check (rules/template mode):** **`₹0.00`**

| Language | Cases | Verdict Accuracy | STOP Recall |
| --- | :---: | :---: | :---: |
| `en` | 52 | `100.0%` | `100.0%` |
| `ta` | 30 | `100.0%` | `100.0%` |
| `hi` | 30 | `100.0%` | `100.0%` |
| `te` | 30 | `100.0%` | `100.0%` |
| `ml` | 30 | `100.0%` | `100.0%` |

## 2. Automated Test & Red-Team Coverage
- **Backend (`pytest`):** `24 passed, 0 failed` (`100.00%` line coverage on `kavach/verdict/engine.py` and `kavach/safety/validator.py`, including `test_redteam.py` and `test_commands_guardian_webhook.py`).
- **Frontend (`vitest`):** `37 passed, 0 failed` (light & dark WCAG AA token contrast `>= 4.5:1`, 5-locale key parity, `0` banned words, 25 `VerdictBadge` combinations, `AlertCard` privacy).

## 3. Pilot Status
**Pilot not yet run.** All dashboard time-series figures are explicitly labelled **"Synthetic demo data"**.
