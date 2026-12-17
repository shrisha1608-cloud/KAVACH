# KAVACH 3.0 — Human-Blind Evaluation Protocol

**Status:** `BLOCKED` (awaiting owner-collected `eval/cases_human_blind/human_blind.yaml`; zero fake human data generated)

## 1. Strict 6-Bucket Dataset Taxonomy (Zero Leakage)
1. **Development (`eval/cases/`, `eval/cases_dev/unseen_v1_now_dev.yaml`)**: used for rule and pipeline iteration.
2. **Synthetic Held-Out (`eval/cases_heldout/`, `eval/cases_heldout_v2/heldout_v2.yaml`)**: frozen synthetic paraphrases; never edited after creation.
3. **Adversarial (`eval/cases_adversarial/adversarial.yaml`)**: zero-width Unicode, spaced acronyms, leetspeak, code-mixing, awareness news, and emergency look-alikes.
4. **Human-Blind (`eval/cases_human_blind/human_blind.yaml`)**: genuine human-written real-world Indian messages — **never read by the coding agent prior to final frozen run, and run ONCE**.
5. **Multilingual (`en`, `ta`, `hi`, `te`, `ml`)**: per-language metrics reported separately on every split.
6. **Real-World Validated (`PLANNED`)**: post-pilot opt-in anonymized household outcomes.

## 2. Human-Blind Collection & Privacy Protocol
- **Sample Target:** 100–200 real messages (`20–40` per language across `en`, `ta`, `hi`, `te`, `ml`), ~50% real scams/coercive forwards and ~50% real benign financial/family/bank/utility messages, including code-mixed (`Tanglish`/`Hinglish`/`Tenglish`/`Manglish`) and multi-stage forwards.
- **PII Removal (Mandatory Before Saving):** Replace all real names, phone numbers, account numbers, and personal UPI IDs with format-preserving synthetic placeholders (e.g. `+919000000101`, `placeholder@okaxis`, `XX1234`). Never store real customer PII in Git.
- **Independent Annotation & Disagreement Handling:** Two independent human annotators label each case (`is_risky: true|false` + `category`) without seeing KAVACH outputs. Disagreements are resolved by a third reviewer or marked `ambiguous` and reported separately; inter-annotator agreement (Cohen's κ) is recorded alongside results.
- **Single-Shot Execution Rule:** After all code and rules are frozen, run `eval/run_unseen_eval.py --cases eval/cases_human_blind/human_blind.yaml --split-label human_blind --out eval/reports/human_blind_latest.json` **once**. Preserve raw per-language metrics, confusion matrix, and every FP/FN without post-hoc tuning.
