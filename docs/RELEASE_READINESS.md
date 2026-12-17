# KAVACH 2.0 — Validation & Release Readiness Report

**Audit Date:** 2026-12-17  
**Branch:** `feat/kavach-2-0-intelligence` (branched from `fix/review-blockers` at `311d36c`)  
**Remote:** `origin` → `https://github.com/shrisha1608-cloud/KAVACH.git` (currently only `audit/completion-and-tests` at `5584af7` exists on remote; `feat/kavach-2-0-intelligence` is ready to push cleanly with owner approval).

---

## 1. Release Verdict

- **Independently Verifiable Hackathon Demonstration:** **READY (Conditional on pushing branch to verify `docker-smoke` CI)**  
  All offline backend (`126` pytest, `88%` whole-project, `100.00%` safety gate, `0` ruff, `0` mypy) and frontend (`40` vitest, `0` tsc, `59/59` production `next build`, live browser E2E) gates are verified, and every metric is honestly labeled by split with zero fabricated claims.
- **Real-World Senior Pilot / Production Launch:** **NOT READY (`BLOCKED`)**  
  Blocked by missing human-blind field evaluation, native-speaker review of `ta`/`hi`/`te`/`ml` copy, live Meta WhatsApp + SMS OTP credentials, TLS reverse proxy, and live Docker/Postgres/Redis deployment verification.

---

## 2. Component Readiness Matrix

| Area | Status | Evidence / Blocker |
|---|---|---|
| **Git Hygiene & Branch History** | **VERIFIED** | Clean working tree on `feat/kavach-2-0-intelligence`; 5 logically separated commits from `311d36c` (`0d2a545`..`61f1f24`) plus CI/release fixes. |
| **Backend Lint, Types, Tests & Coverage** | **VERIFIED** | `ruff=0`, `mypy=0` (`60` files), `126 passed`, `88%` whole-project coverage (`3690` stmts), `100.00%` on `kavach.verdict` + `kavach.safety.validator` (`209/209`). |
| **Frontend Types, Tests, Build & E2E** | **VERIFIED** | `tsc=0`, `vitest=40/40`, `next build=59/59` (self-hosted `next/font/local`), live browser E2E verified on `/guardian`, `/operator`, `/admin`. |
| **Screenshot Upload End-to-End (`POST /check/screenshot` + `ScreenshotUploadCard`)** | **VERIFIED (Local RapidOCR) / PARTIALLY VERIFIED (5-Lang Tesseract)** | API validates magic bytes/size/disguised APK (`400`), runs real OCR (`STOP` on scam PNG, `PAUSE` on blank/malformed PNG), mounted in `/[locale]/check`. Full Linux 5-language Tesseract runs in GitHub CI upon push. |
| **GitHub Actions CI & 5-Service Docker Compose** | **PARTIALLY VERIFIED** | Audited and fixed 3 real CI blockers prior to push: (1) added `tesseract-ocr` + 5 language packs to `backend-offline-qa`, (2) upgraded PNG fallback font to `ImageFont.load_default(size=32..34)` for crisp Linux OCR, (3) switched `apps/web/Dockerfile` to `package-lock.json` + `npm ci`. Live Docker boot requires pushing to GitHub Actions (no Docker on local Windows host). |
| **40-Case Synthetic Held-Out (`heldout_v2.yaml`, frozen)** | **VERIFIED** | `95.0%` accuracy (`38/40`), `95.0%` recall (`19/20`), `95.0%` precision (`19/20`), `5.0%` FPR (`1/20`, down from `15.0%`), `2 ms` p95. Never modified after freezing. |
| **20-Case Adversarial Suite (`adversarial.yaml`)** | **VERIFIED** | `90.0%` accuracy (`18/20`), `100.0%` recall (`10/10`), `83.33%` precision, `20.0%` FPR (`2/10`). |
| **3-Way Gated LLM Second Opinion (`ollama:qwen2.5:3b` CPU)** | **VERIFIED (OFF BY DEFAULT)** | CPU latency `24,077 ms` p95 (`38.9s` single call) vs `17 ms` rules-only (`+0.0` recall gain) → `KAVACH_LLM_SECOND_OPINION=false` by default until GPU inference is provisioned. |
| **Human-Blind Evaluation (`eval/cases_human_blind/human_blind.yaml`)** | **BLOCKED** | File not yet supplied by project owner; specification in `docs/EVALUATION_METHODOLOGY.md`. Never fabricated. |
| **Native-Speaker Linguistic Validation (`ta`/`hi`/`te`/`ml`)** | **BLOCKED** | All non-English bundles carry `needs_native_review: true`; validation plan in §4 below. |
| **Production Credentials & Cloud Deployment** | **NOT VERIFIED / BLOCKED** | Requires live PostgreSQL 16, Redis 7, TLS proxy, `KAVACH_OTP_SENDER_URL`, `KAVACH_WHATSAPP_*` + approved guardian template, `KAVACH_SAFE_BROWSING_API_KEY`. |

---

## 3. Root-Cause Diagnosis of Remaining 20% Adversarial False Positives

Two benign cases out of 10 in `eval/cases_adversarial/adversarial.yaml` produced false positives (0 false negatives):

1. **`ADV_11` (`en`, `benign_news_scam_vocab` → `STOP`):**
   - *Input:* `"News update: RBI and SEBI issued an awareness circular warning citizens about digital arrest scams."`
   - *Root Cause:* `rules/scam_rules.yaml` (`digital_arrest`) triggers unconditionally on the literal substring `"digital arrest"`, without distinguishing third-person news/awareness framing (`"issued an awareness circular warning citizens about..."`) when there is zero money/credential intent, zero phone/URL/UPI, and zero coercive call/secrecy demand.
   - *Recommended Post-Release Fix:* Add a passive-reporting / awareness-circular context check before firing high-severity lexical rules when no entity or contact channel is present.
2. **`ADV_14` (`hi`, `benign_tip_hi_secrecy_wording` → `PAUSE`)** *(same root cause as `V2_HI_05` in `heldout_v2.yaml`)*:
   - *Input:* `"बैंक सुरक्षा संदेश: अपना ओटीपी या पिन किसी को मत बताएं।"`
   - *Root Cause:* `"बताएं"` (tell) is in `_IMPERATIVE_ASK_VERBS` (`extract/entities.py`). Inside `"मत बताएं"` ("do NOT tell"), `_detect_security_tip_guard()` saw `"बताएं"` as a standalone ask verb and disqualified the benign security tip!
   - *Recommended Post-Release Fix:* Ignore ask-verb tokens immediately preceded by a negation particle (`मत`, `न`, `never`, `not`, `don't`) when evaluating `_detect_security_tip_guard()`.

---

## 4. Native-Speaker Linguistic Validation Plan (`ta`, `hi`, `te`, `ml`)

Before removing `needs_native_review: true` or launching a senior pilot, recruit **2 native speakers per language** (ideally 1 age 55+ senior and 1 younger family guardian) to review:

| Artifact to Review | Scope | Pass Criteria |
|---|---|---|
| **WhatsApp Verdict Templates** (`apps/api/kavach/explain/templates.py`) | 5 verdicts + `STOP` `1/2/3` comprehension prompt + no-guarantee line | Grade-5 readability; zero false-reassurance ("safe"/"guaranteed") nuance; unambiguous action on `STOP` and `PAUSE` |
| **Web UI Message Bundles** (`apps/web/messages/{ta,hi,te,ml}.json`) | All UI labels, guardian consent copy, 1930 recovery pack | No clipped glyphs, natural phrasing, zero untranslated English leakage |
| **Indic Detection Lexicons** (`apps/api/kavach/extract/entities.py`, `rules/*.yaml`) | Prohibition verbs, indirect-OTP terms, regional scam slang, transliteration | Confirm zero polite-register false positives (like Hindi `"मत बताएं"`) and capture dialectal scam phrasing |

**Sign-off Gate:** Only flip `needs_native_review: false` for a locale after both reviewers sign off in writing and any copy edits pass `apps/web/tests/banned-words.test.ts` and `test_verdict_and_safety.py`.

---

## 5. Critical Security Release Blockers (Before Real-World Pilot)

1. **Production Secrets & TLS:** Must provision unique `KAVACH_JWT_SECRET`, `KAVACH_HASH_SALT`, and terminate TLS at a reverse proxy (container serves HTTP on `:8000`).
2. **Live OTP Delivery (`KAVACH_OTP_SENDER_URL`):** Production intentionally fails closed (`503`) until an SMS/WhatsApp OTP provider is wired.
3. **Live Meta WhatsApp Cloud API:** Requires `KAVACH_WHATSAPP_APP_SECRET`, `KAVACH_WHATSAPP_VERIFY_TOKEN`, `KAVACH_WHATSAPP_ACCESS_TOKEN`, `KAVACH_WHATSAPP_PHONE_NUMBER_ID`, and Meta template approval for `KAVACH_WHATSAPP_GUARDIAN_TEMPLATE` (out-of-window alerts).
4. **Egress Firewall for SSRF Defence-in-Depth:** Pair `is_safe_public_url()` with network-level egress blocking of RFC1918 and `169.254.169.254` to mitigate DNS rebinding.
5. **Managed Backups:** Configure automated PostgreSQL point-in-time backups and Redis persistence before storing real household consent records.

---

## 6. Exact Commands for the Project Owner (External Verification Steps)

### Step 1: Push `feat/kavach-2-0-intelligence` to trigger GitHub Actions CI & `docker-smoke`
```powershell
cd D:\kavach
git status --short
git push -u origin feat/kavach-2-0-intelligence
```
Then open **GitHub → Actions → KAVACH CI** and verify all 3 jobs pass:
- `Backend Lint, Typecheck, Tests & Completion` (with Linux 5-language Tesseract)
- `Frontend Typecheck, Vitest & Production Build`
- `Docker Build & /ready Smoke Test` (5-service `postgres + redis + api + worker + web` + `tesseract --list-langs` + real PNG OCR + `/ready`)

### Step 2: Run the Single-Shot Human-Blind Evaluation (Once You Supply `human_blind.yaml`)
Place your PII-scrubbed human-written dataset at `D:\kavach\eval\cases_human_blind\human_blind.yaml` (schema in `docs/EVALUATION_METHODOLOGY.md`), then run **once**:
```powershell
cd D:\kavach
python eval/run_unseen_eval.py `
  --cases eval/cases_human_blind/human_blind.yaml `
  --split-label human_blind `
  --out eval/reports/human_blind_latest.json
```

### Step 3: Local Full-Stack Demo Smoke (Optional, No Docker Required)
```powershell
# Terminal 1 — Backend API (dev mode)
cd D:\kavach
$env:KAVACH_ENV="development"
$env:KAVACH_ADMIN_PHONES="+919000000001"
$env:KAVACH_OPERATOR_PHONES="+919444444444"
python -m uvicorn kavach.main:app --app-dir apps/api --host 127.0.0.1 --port 8000

# Terminal 2 — Frontend Production Server
cd D:\kavach\apps\web
$env:NEXT_PUBLIC_API_BASE_URL="http://127.0.0.1:8000"
npm run build
npm run start -- -H 127.0.0.1 -p 3000
```
