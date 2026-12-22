# KAVACH Human-Blind Evaluation — Volunteer Collection Guide

**Status:** Human-blind evaluation is **NOT RUN** until real volunteer-collected messages are placed in `eval/cases_human_blind/human_blind.yaml` (or `.csv`). Never use LLM-generated or synthetic messages here.

## Minimum Requirements (Enforced by `runner.py`)
- At least **N = 200** real messages.
- Collected and independently labelled by at least **3 distinct human labelers** (`labeler_id`).
- Balanced across languages (`en`, `ta`, `hi`, `te`, `ml`) and across `scam` and `legit` messages.

## Mandatory Privacy & PII Redaction Rules (Before Submitting)
Before saving ANY message into `collection_template.csv` or `human_blind.yaml`, you **MUST** strip all personal identifying information:
1. Replace real person names with `[NAME]`.
2. Replace 10-digit personal phone numbers with `[PHONE]`.
3. Replace bank account numbers, card numbers, and 12-digit Aadhaar numbers with `[ACCOUNT]` / `[AADHAAR]`.
4. Replace personal email addresses and personal UPI IDs with `[EMAIL]` / `[UPI_ID]` (keep only generic scammer handles like `verify@okaxis` if non-personal, or redact the prefix).
5. Never include real OTPs, passwords, or transaction UTRs.

`validator.py` automatically rejects rows containing unredacted 10-digit Indian mobile numbers or 12-digit Aadhaar-like numbers.

## Workflow
1. Copy `tools/human_blind/collection_template.csv` and fill rows (`label` must be `scam`, `legit`, or `unsure`).
2. Validate: `python -m tools.human_blind.validator path/to/human_blind.yaml`
3. Run once (frozen): `python -m tools.human_blind.runner eval/cases_human_blind/human_blind.yaml`
