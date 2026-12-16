# KAVACH — Authoritative Technical & Evaluation Report

**Branch:** `fix/review-blockers`  
**Scope:** Single source of truth replacing earlier fragmented reports (`FINAL_REPORT.md`, `FINAL_HARDENING_REPORT.md`, `FINAL_COMPLETION_REPORT.md`, `TEST_REPORT.md`).  
**Honesty Standard:** Every metric below comes from a command executed on this branch. Unverified capabilities and missing credentials/binaries are listed explicitly.

---

## 1. Architecture Summary

- **Rules decide the verdict (`apps/api/kavach/verdict/engine.py`)**: pure deterministic engine producing `STOP`, `PAUSE`, `PROCEED_AFTER_NAMED_CHECK`, `NO_MONEY_OR_DATA_REQUEST`, or `CANNOT_READ_INPUT`.
- **Bounded LLM escalation (`apps/api/kavach/verdict/escalation.py`)**: an LLM can only raise risk (`PAUSE` → `STOP`) when grounded in an exact quote and corroborated signals; it can never downgrade a `STOP` or `PAUSE`.
- **Two-layer safety validator (`apps/api/kavach/safety/validator.py`)**: rejects banned reassurance words ("safe" and equivalents across `en`, `ta`, `hi`, `te`, `ml`), rejects replies that contradict `STOP`/`PAUSE` verdicts (e.g. advising to proceed with payment), and falls back to deterministic templates.
- **Persistence (`apps/api/kavach/db/models.py` + `apps/api/alembic/`)**: SQLAlchemy 2.0 models with Alembic migration `0001_initial_schema` persisting households, consent history, alerts, checks, operator queue, operator reviews, and audit log (Postgres via `psycopg[binary]` in production, SQLite in offline tests).
- **WhatsApp Cloud API (`apps/api/kavach/channels/whatsapp.py`, `apps/api/kavach/main.py`)**: HMAC-SHA256 signature verification (fail-closed in production), timestamp replay protection, bounded message-ID idempotency, fast `200` acknowledgement with `BackgroundTasks` dispatch, outbound `send_whatsapp_text` + guardian `send_whatsapp_template` (required outside Meta's 24-hour window), per-IP rate-limit exemption for signed webhooks, image download + 24-hour TTL temp storage, and an explicit unsupported notice for voice notes instead of silent dropping.
- **Frontend (`apps/web`)**: Next.js 15 App Router with 5 locales (`ta`, `en`, `hi`, `te`, `ml`). Guardian (`/guardian`), Operator (`/operator`), and Admin (`/admin`) pages authenticate via OTP (`/auth/otp/request`, `/auth/otp/verify`) and load live API data using Bearer tokens.

---

## 2. Verified Automated Checks (Measured on This Branch)

| Check | Command | Result |
|---|---|---|
| Backend Lint | `python -m ruff check apps/api/kavach apps/api/tests eval tools scripts` | **0 errors** |
| Backend Typecheck | `python -m mypy apps/api/kavach` | **0 issues (57 source files)** |
| Backend Tests & 100% Safety Gate | `python -m pytest -p no:cacheprovider --cov=kavach.verdict --cov=kavach.safety.validator --cov-fail-under=100 -q` | **103 passed · 100.00% coverage** (`200/200` stmts) |
| Whole-Project Backend Coverage | `python -m pytest -p no:cacheprovider --cov=kavach --cov-report=term -q` | **86%** (`3159` statements, `442` missed) |
| Alembic Migration | `python -m alembic -c apps/api/alembic.ini upgrade head` (via pytest `test_item8_alembic_migration_upgrade_head`) | **Passed** on fresh SQLite DB |
| Frontend Typecheck | `cd apps/web && npx tsc --noEmit` | **0 errors** |
| Frontend Tests | `cd apps/web && npm test` | **5 files, 40 passed** |
| Frontend Production Build | `cd apps/web && npm run build` | **Passed** (`59/59` static pages, self-hosted `next/font/local`, zero network calls) |
| Live Browser E2E | `next start` (`:3000`) + `uvicorn` (`:8000`) | **Passed**: OTP sign-in, Guardian alerts (`Content not shared` default), Operator queue + approve review, Admin live KPIs/registries/eval |

---

## 3. Evaluation Results (Synthetic — Clearly Separated by Split)

All datasets currently in this repository are **synthetic** (authored for engineering testing). **A human-written real-world dataset from Indian households is still required** before claiming real-world detection performance.

### 3.1 Existing Eval Harness (`python eval/run_eval.py --strict`, `KAVACH_LLM_PROVIDER=fake`)

- **Dev split (172 synthetic cases, used during development):**
  - Verdict accuracy: **100.0%**
  - `STOP` precision: **100.0%** · `STOP` recall: **100.0%**
  - Banned-word violations: **0**
- **Synthetic held-out stress split (40 cases):**
  - Verdict accuracy: **92.5%** (37/40)
  - `STOP` precision: **100.0%** · `STOP` recall: **86.96%** (3 `false_negative_stress` cases returned `PAUSE` instead of `STOP`)
  - Actionable risk (`STOP` or `PAUSE`) recall: **100.0%**

### 3.2 Separate Unseen 50-Case Paraphrase Set (`python eval/run_unseen_eval.py`, `eval/cases_unseen/unseen_eval.yaml`)

This 50-case set (30 risky + 20 benign look-alikes across `en`, `ta`, `hi`, `te`, `ml`) was written **after** Phase 1–3 rules were frozen and was **not used to tune any rules**. Raw results reported as-is:

| Metric | Value | Notes |
|---|---:|---|
| Overall Accuracy | **78.0%** (39/50) | `en`: 16/18 · `ta`: 5/8 · `hi`: 6/8 · `te`: 6/8 · `ml`: 6/8 |
| Risky Precision (`STOP`/`PAUSE`) | **85.19%** (23/27) | 4 false positives |
| Risky Recall (`STOP`/`PAUSE`) | **76.67%** (23/30) | 7 false negatives |
| Risky F1 | **80.70%** | |
| False Positive Rate | **20.0%** (4/20) | All 4 FPs were Indic `"do not share your OTP"` warnings (`ta`, `hi`, `te`, `ml`) |

**Honest takeaways from the unseen run:**
1. The 4 false positives (`U24`, `U32`, `U40`, `U48`) show that Indic-language `"do not share your OTP"` benign reminders still need negative-guard patterns (only English reminders are currently guarded in `official_billers.yaml`).
2. The 7 false negatives (`U04`, `U05`, `U19`, `U22`, `U27`, `U35`, `U43`) show that deterministic regex rules alone miss unseen word-order paraphrases for Indic indirect OTP requests and call-this-number utility/digital-arrest threats that omit explicit payment amounts.

---

## 4. Known Limitations & Items Requiring Credentials, Binaries, or Human Input

1. **Docker container boot**: `apps/api/Dockerfile` and `.github/workflows/ci.yml` (`docker-smoke` job calling `/ready`) are updated, and `apps/api/kavach/config.py` no longer crashes on shallow container paths, but **Docker is not installed on this local Windows machine**; container boot is verified in GitHub Actions CI.
2. **PostgreSQL live connection**: `psycopg[binary]>=3.2.0` is added to `apps/api/requirements.txt` and Alembic migrations are verified on SQLite; live Postgres execution requires a running PostgreSQL instance (`KAVACH_DATABASE_URL`).
3. **Production OTP SMS delivery**: Production defaults to `KAVACH_ENV=production` and fails closed with HTTP `503` unless `KAVACH_OTP_SENDER_URL` (an SMS/WhatsApp OTP provider) is configured.
4. **Live Meta WhatsApp Cloud API**: Requires `KAVACH_WHATSAPP_APP_SECRET`, `KAVACH_WHATSAPP_VERIFY_TOKEN`, `KAVACH_WHATSAPP_ACCESS_TOKEN`, `KAVACH_WHATSAPP_PHONE_NUMBER_ID`, and a Meta-approved `KAVACH_WHATSAPP_GUARDIAN_TEMPLATE` for out-of-window guardian alerts.
5. **Screenshot OCR & Voice Notes**: `apps/api/requirements.txt` includes `Pillow` and `pytesseract`, and `apps/api/Dockerfile` installs `tesseract-ocr` with `eng`, `tam`, `hin`, `tel`, and `mal` traineddata (`docker-smoke` CI verifies all 5 languages + real PNG OCR). On this local Windows machine (where Tesseract installation was blocked by UAC and `rapidocr-onnxruntime` was tested instead), **English PNG OCR works accurately** (`conf=0.80`), while **Tamil/Hindi/Telugu/Malayalam PNGs read Latin/UPI/number tokens (`SEBI`, `3%`, `20000`, `fast@okaxis`) accurately but garble Indic script glyphs** under RapidOCR's default Latin/CJK model. Voice notes currently receive an explicit unsupported-media reply in the user's language until a production ASR service is wired.
6. **Google Safe Browsing / Web Risk**: `lookup_safe_browsing()` is implemented with SSRF protection and timeouts, returning `unavailable` until `KAVACH_SAFE_BROWSING_API_KEY` is supplied.
7. **Human-authored evaluation & native-speaker review**: A real-world, human-written Indian scam/benign dataset and native-speaker linguistic review of `ta`, `hi`, `te`, and `ml` copy are still required.
