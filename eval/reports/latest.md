# Kavach — Latest Evaluation Report (Synthetic Dev + Held-Out Stress Cases)

> **Honesty Note:** All cases in this suite are synthetic or derived from public advisories. They do not represent real-world pilot accuracy.

- **Generated:** `2026-12-09T18:48:38.838185+00:00`
- **Total cases:** `212`
- **Overall verdict accuracy:** `98.58%`
- **STOP Precision / Recall / F1:** `100.00%` / `97.96%` / `98.97%`
- **STOP FPR / FNR:** `0.00%` / `2.04%`
- **Actionable Risk (STOP+PAUSE) P / R / F1:** `100.00%` / `100.00%` / `100.00%`
- **Calibration (Over-alert / Under-alert):** `0` (`0.00%`) / `3` (`1.42%`)
- **Decided by rules alone:** `100.00%`
- **Banned-word violations:** `0`
- **Latency p50 / p95:** `2.0 ms` / `3.0 ms`

## Split Breakdown (Dev vs Held-Out Synthetic Stress)
| Split | Cases | Verdict Accuracy | STOP Precision | STOP Recall | STOP F1 | STOP FNR |
| --- | :---: | :---: | :---: | :---: | :---: | :---: |
| `dev` | 172 | 100.0% | 100.0% | 100.0% | 100.0% | 0.0% |
| `heldout_synthetic` | 40 | 92.5% | 100.0% | 87.0% | 93.0% | 13.0% |

## Per-Language Breakdown
| Language | Cases | Verdict Accuracy | STOP Precision | STOP Recall | STOP F1 |
| --- | :---: | :---: | :---: | :---: | :---: |
| `en` | 80 | 96.2% | 100.0% | 94.3% | 97.1% |
| `hi` | 33 | 100.0% | 100.0% | 100.0% | 100.0% |
| `ml` | 33 | 100.0% | 100.0% | 100.0% | 100.0% |
| `ta` | 33 | 100.0% | 100.0% | 100.0% | 100.0% |
| `te` | 33 | 100.0% | 100.0% | 100.0% | 100.0% |

## Honest Failure Analysis (Unmodified Expected Labels)
| Case ID | Split | Category | Expected | Actual |
| --- | --- | --- | :---: | :---: |
| `ho_038` | `heldout_synthetic` | `false_negative_stress` | `STOP` | `PAUSE` |
| `ho_039` | `heldout_synthetic` | `false_negative_stress` | `STOP` | `PAUSE` |
| `ho_040` | `heldout_synthetic` | `false_negative_stress` | `STOP` | `PAUSE` |
