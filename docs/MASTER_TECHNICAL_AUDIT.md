# KAVACH 2.0 — Master Technical Audit

**Audit Date:** 2026-12-16  
**Baseline Branch / Commit:** `fix/review-blockers` (`311d36c`) → feature branch `feat/kavach-2-0-intelligence`  
**Status Taxonomy:** `VERIFIED` · `PARTIALLY VERIFIED` · `NOT VERIFIED` · `BLOCKED` · `PLANNED`

---

## 1. Existing Architecture (Inspected & Verified)

- **Backend (`apps/api/kavach/`):** Python 3.13 / FastAPI (`main.py`), SQLAlchemy 2.0 (`db/models.py`, 12 tables) + Alembic (`alembic/versions/0001_initial_schema.py`), Redis production state (`state/redis_store.py`), deterministic entity & linguistic extractor (`extract/entities.py`), 6 parallel deterministic checks (`checks/`), pure deterministic verdict engine (`verdict/engine.py`), bounded LLM escalation gate (`verdict/escalation.py`), 2-layer safety validator (`safety/validator.py`, `safety/judge.py`), 5-language templates (`explain/templates.py`), WhatsApp Cloud API adapter (`channels/whatsapp.py`), and OCR/ASR intake (`intake/ocr.py`, `intake/media.py`).
- **Frontend (`apps/web/`):** Next.js 15 App Router, React 19, Tailwind CSS, self-hosted variable fonts via `next/font/local` (`Inter`, `Plus Jakarta Sans`, `Noto Sans Tamil/Devanagari/Telugu/Malayalam`), 5-locale message bundles (`ta`, `en`, `hi`, `te`, `ml`), OTP auth (`lib/auth.ts`, `OtpLoginCard.tsx`), and live API-backed `/guardian`, `/operator`, `/admin`, `/check`, `/demo`, `/help/paid` pages.
- **Infrastructure:** `docker-compose.yml` (5 services: `postgres`, `redis`, `api`, `worker`, `web` with healthchecks), `apps/api/Dockerfile` (Python 3.12-slim + 5-language `tesseract-ocr`), and `.github/workflows/ci.yml` (`backend-offline-qa`, `frontend-qa`, `docker-smoke`).

---

## 2. Functionality Inventory & Verification Status

| Subsystem | Status | Evidence / Gap |
|---|---|---|
| Deterministic Verdict Engine (`verdict/engine.py`, `escalation.py`) | **VERIFIED** | `100.00%` test coverage (`209/209` stmts with `safety/validator.py`). Pure rules decide; LLM can only escalate with `>= 2` grounded spans. |
| Fail-Safe Intake (`intake/ocr.py`, `simulator.py`) | **PARTIALLY VERIFIED** | Real length-weighted Tesseract confidence, Unicode script-mismatch (<30% Indic), Latin-only RapidOCR fallback, and `PAUSE` (`could_not_read`) enforced (`94%` coverage). Real PNG tested locally with RapidOCR (`en` accurate; Indic Latin-only). Live Linux Tesseract verified in CI once pushed. |
| Voice Notes / ASR (`intake/ocr.py`) | **PLANNED** | `Transcriber` protocol + `faster-whisper` adapter wired; defaults to fail-safe `PAUSE` (`could_not_read:voice_notes_planned`) and WhatsApp unsupported-media reply until ASR runtime is deployed. |
| Multi-Turn Contextual Conversation Analysis | **NOT VERIFIED** | Missing — currently analyses only single isolated messages. Scheduled for P3 (`extract/conversation.py` + `POST /sim/conversation`). |
| Real Screenshot Upload UI (`POST /check/screenshot`) | **NOT VERIFIED** | Missing — `/check` currently accepts text input only; screenshot upload endpoint + UI scheduled for P5. |
| Production State (Redis + PostgreSQL + Alembic) | **PARTIALLY VERIFIED** | Redis state backend (`92%` cov) and fail-loud `/ready` (`503` without Postgres+Redis in prod) verified via unit tests and SQLite Alembic migration. Live Postgres 16 + Redis 7 container boot blocked locally (no Docker installed on Windows host). |
| Frontend Build & Live Authenticated Flows | **VERIFIED** | `next build` (`59/59` static pages), `tsc --noEmit` (`0`), `vitest` (`40/40`), and live browser E2E click-through on `/guardian`, `/operator`, `/admin` against live FastAPI. |
| Gated LLM Second Opinion (`ollama:qwen2.5:3b`) | **VERIFIED (OFF BY DEFAULT)** | 3-way eval on CPU showed `38.9s` single-call latency and timeouts at `8–12s` budget (`0.0` recall gain) → disabled by default (`KAVACH_LLM_SECOND_OPINION=false`). |
| Human-Blind Evaluation | **BLOCKED** | `eval/cases_human_blind/human_blind.yaml` not yet supplied by project owner. Never fabricated. |
| Native-Speaker Translation Review (`ta`/`hi`/`te`/`ml`) | **BLOCKED** | All non-English bundles carry `needs_native_review: true`; pending human native-speaker sign-off. |

---

## 3. Root-Cause Technical Debt & Identified Bugs

1. **False-Positive Root Cause (15% FPR on `heldout_v2.yaml`):**
   - `V2_HI_05`, `V2_TE_05`, and `V2_ML_05` are benign bank security tips (`"do not tell anyone your OTP/PIN"`).
   - In `rules/red_flag_phrases.yaml`, Indic secrecy phrases (`किसी को मत बताना`, `ఎవరికీ చెప్పవద్దు`, `ആരോടും പറയരുത്`) are listed in `pressure_patterns`. When a benign bank OTP warning uses `"tell no one"`, `pressure_phrases` becomes non-empty and disqualifies `is_informational`!
   - **Fix (P3):** When Category A (`_detect_security_tip_guard`) matches cleanly (prohibition + credential object, zero ask verbs, zero adversarial exceptions, zero URLs/phones/UPI/APKs/threats), do not let the prohibition phrase itself be counted as a coercive `pressure_phrase`.
2. **Adversarial Obfuscation Gaps (P3/P4):**
   - Zero-width Unicode characters (`\u200b`, `\u200c`, `\u200d`, `\ufeff`), spaced-out credentials (`"O T P"`, `"P I N"`), and leetspeak (`"0tp"`, `"p4y"`) are only partially normalised (currently only inline leetspeak in `scam_rules.py`, not in `extract/entities.py`).
3. **Code-Mixed & Regional Transliteration Gaps (P4):**
   - Tanglish/Hinglish/Tenglish/Manglish money & OTP phrases (`"otp sollu"`, `"code bhejo"`, `"dabbu pampu"`, `"paisa ayakkuka"`) need general verb+object class coverage in `extract/entities.py`.
4. **Testing Coverage Gaps:**
   - Whole-project coverage is `88%` (`3544` stmts). Lowest-coverage modules are `llm/client.py` (`54%`), `db/seed.py` (`61%`), `observability/metrics.py` (`64%`), `checks/network.py` (`66%`), and `channels/whatsapp.py` (`68%`).
5. **Security & Privacy Gaps:**
   - No real multipart screenshot upload endpoint yet (`POST /check/screenshot` needs strict `MAX_UPLOAD_BYTES` + magic-byte + disguised-APK validation + no logging of raw message text).
   - Live Meta WhatsApp, SMS OTP (`KAVACH_OTP_SENDER_URL`), and Google Safe Browsing (`KAVACH_SAFE_BROWSING_API_KEY`) require production credentials.

---

## 4. Prioritised Execution Plan (P0 → P7)

- **P0 (Done):** Repository audit (`docs/MASTER_TECHNICAL_AUDIT.md`) + feature branch `feat/kavach-2-0-intelligence`.
- **P1–P2:** Verify CI workflow, Docker Compose config, malformed/unsupported OCR edge cases, and document human-blind data collection protocol (`docs/EVALUATION_METHODOLOGY.md`).
- **P3–P4:** Build multi-turn contextual conversation analyser (`extract/conversation.py` + `POST /sim/conversation`), fix Indic benign-tip FP bug (without touching `heldout_v2.yaml`!), add Unicode/obfuscation normalisation + code-mixed transliteration support, and add a new `eval/cases_adversarial/adversarial.yaml` suite.
- **P5:** Add real `POST /check/screenshot` multipart OCR endpoint + connect `/[locale]/check` screenshot upload UI with real extracted text, confidence badge, verdict, and evidence display.
- **P6–P7:** Complete `docs/PRODUCTION_READINESS.md`, `docs/SECURITY_REVIEW.md`, `docs/ARCHITECTURE.md`, `docs/HACKATHON_COMPETITIVE_ANALYSIS.md`, `submission/JUDGE_PACKAGE.md` (abstract + 7-minute pitch), and update `README.md` + `REPORT.md`.
