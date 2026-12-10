# KAVACH — Multilingual Validation & Native-Speaker Review (`docs/MULTILINGUAL_VALIDATION.md`)

**Status:** `IMPLEMENTED` and `AUTOMATED-TESTED` across all 5 locales (`ta`, `en`, `hi`, `te`, `ml`).  
**Human Native-Speaker Validation Status:** `PENDING HUMAN REVIEW` — **native-speaker linguistic sign-off has NOT been completed yet.**

---

## 1. Automated Locale & Safety Audit (Verified)

| Locale | Script | UI Bundle (`apps/web/messages/`) | Backend Templates (`explain/templates.py`) | Banned-Word Violations | Code-Mix Support (`intake/language.py`) | Native Reviewer Sign-Off |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `en` | Latin | Complete (`en.json`) | Complete | `0` | English + Indian SMS abbreviations | Source language |
| `ta` | Tamil | Complete (`ta.json`, `needs_native_review: true`) | Complete (`needs_native_review: true`) | `0` | Tamil + **Tanglish** Latin lexicon | **Pending** |
| `hi` | Devanagari | Complete (`hi.json`, `needs_native_review: true`) | Complete (`needs_native_review: true`) | `0` | Hindi + **Hinglish** Latin lexicon | **Pending** |
| `te` | Telugu | Complete (`te.json`, `needs_native_review: true`) | Complete (`needs_native_review: true`) | `0` | Telugu + **Tenglish** Latin lexicon | **Pending** |
| `ml` | Malayalam | Complete (`ml.json`, `needs_native_review: true`) | Complete (`needs_native_review: true`) | `0` | Malayalam + **Manglish** Latin lexicon | **Pending** |

---

## 2. Review Dimensions Required From Human Native Reviewers

Before removing `needs_native_review: true` from any locale, one native speaker per language must evaluate every string against:

1. **Grammatical Quality & Senior Readability:** Short, calm sentences suited for 55+ first-time UPI users (no bureaucratic or legalistic phrasing).
2. **Meaning Preservation & Zero Safety Reassurance:** Confirm no idiom inadvertently implies "safe", "guaranteed recovery", or "genuine".
3. **Financial Terminology Accuracy:** Accurate everyday equivalents for UPI PIN, collect request, KYC, SEBI `@valid`, NCRP, and 1930 helpline.
4. **Fraud-Warning Clarity:** Verdict headers (`STOP`, `PAUSE`, `PROCEED_AFTER_NAMED_CHECK`, `NO_MONEY_OR_DATA_REQUEST`, `CANNOT_READ_INPUT`) must remain distinct and unambiguous.
5. **Cultural Context & Regional Expressions:** Natural household phrasing for family guardian escalation and "already paid" emergency steps.
6. **Mixed-Language & Transliteration Coverage:** Validate Tanglish, Hinglish, Tenglish, and Manglish scam scripts plus common voice-transcription errors.
7. **Layout & Expansion Verification:** Verify 30–60% text expansion in Tamil/Malayalam renders without clipping on 360 px mobile screens.

---

## 3. Sign-Off Rubric (To Be Completed by Reviewers)

| Locale | Reviewer Name / Initials | Date | Templates Reviewed | Frontend JSON Reviewed | Recovery Pack Reviewed | Comprehension Test (>=80% on 5 seniors) | Status |
| :---: | --- | --- | :---: | :---: | :---: | :---: | :---: |
| `ta` | _Unassigned_ | — | `[ ]` | `[ ]` | `[ ]` | `[ ]` | Pending |
| `hi` | _Unassigned_ | — | `[ ]` | `[ ]` | `[ ]` | `[ ]` | Pending |
| `te` | _Unassigned_ | — | `[ ]` | `[ ]` | `[ ]` | `[ ]` | Pending |
| `ml` | _Unassigned_ | — | `[ ]` | `[ ]` | `[ ]` | `[ ]` | Pending |

See `docs/TRANSLATION_REVIEW_WORKFLOW.md` for the exact PR and CI sign-off procedure.
