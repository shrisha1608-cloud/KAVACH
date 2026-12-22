# KAVACH Real-World Data Evaluation Plan (`REAL_DATA_EVALUATION_PLAN.md`)

- **Status:** **NOT YET CONDUCTED** (`eval/cases_human_blind/human_blind.yaml` does not exist; zero synthetic samples have been disguised as real messages.)

## 1. Collection Target & Independence Rules
- **Minimum Size:** `N >= 200` genuine, appropriately consented messages (target `>= 40` per language across `en`, `ta`, `hi`, `te`, `ml`, including code-mixed Hinglish/Tanglish).
- **Minimum Reviewers:** At least **3 distinct human labelers** (`labeler_id`), with double-annotation on a 20% overlap slice to compute inter-annotator agreement (Cohen's kappa >= 0.80).
- **Strict Blindness:** Engineering/rule authors must **never** view the messages before the one-shot evaluation run. Once evaluated, the dataset is frozen.

## 2. Schema, Privacy & Tooling (Already Built)
- **Template:** `tools/human_blind/collection_template.csv`
- **Schema:** `tools/human_blind/schema.json` (`id`, `text`, `language`, `channel`, `label` in `{scam, legit, unsure}`, `labeler_id`, `source_type`)
- **Mandatory PII Redaction (before saving):** Strip all personal names (`[NAME]`), 10-digit phone numbers (`[PHONE]`), bank/card/Aadhaar numbers (`[ACCOUNT]`/`[AADHAAR]`), personal UPIs/emails, and real OTPs/UTRs.
- **Automated Gate:** `python -m tools.human_blind.validator` rejects unredacted 10-digit Indian phone numbers and 12-digit Aadhaar-like numbers; `python -m tools.human_blind.runner` refuses to run unless `N >= 200` and `>= 3` distinct labelers.

## 3. Reported Metrics (Once Real Data Exists)
- Overall & per-language Precision, Recall, F1, False-Positive Rate (FPR), False-Negative Rate (FNR), and full confusion matrix (`TP`, `FP`, `TN`, `FN`), plus separate reporting for `unsure` items and hard-negative legitimate bank/OTP messages.
- All results will be reported separately from synthetic `DEV_ONLY` stress results.
