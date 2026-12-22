# KAVACH — Independent Project Reality Audit (`KAVACH_TRUTH_REPORT`)

- **Audit Date:** 2026-12-18 (Updated after Round 1 Tasks 1–7 and Round 2 Tasks A–G)
- **Repository:** `D:\kavach`
- **Audited Branch / HEAD:** `feat/kavach-3-0-evolution` (`204e923` + uncommitted Round 1 & Round 2 fixes)
- **Estimated Genuine Product Completion:** **62.5%** (up from **49.5%** initial -> **58.5%** Round 1 -> **62.5%** Round 2; transparently recomputed in Section 24 with strict caps on all UNVERIFIED / MACHINE-DRAFTED / NOT-RUN items).

---

## 1. Executive Summary

KAVACH today is a **well-engineered, deterministic, rule-based scam-triage prototype** with a polished Next.js interface, strict safety invariants (zero "safe" wording, fail-safe `PAUSE` on unreadable inputs, consent-gated guardian privacy), and strong unit-test discipline (`139` backend tests + `40` frontend tests passing).

**However, it is NOT a production-ready AI fraud platform.** Its actual detection engine is **100% deterministic regex + token-window matching by default** (`LLM_PROVIDER=fake`, `KAVACH_LLM_SECOND_OPINION=false`). It contains **no trained machine learning model** and **no training pipeline**. When local Ollama (`qwen2.5:3b`) was tested on CPU, it added `24–48 seconds` of latency and `0.0` recall improvement on a 10-case held-out slice. Several critical production paths are incomplete or mocked: production OTP delivery (`request_otp`) never actually sends an HTTP request to `KAVACH_OTP_SENDER_URL`; the background worker (`worker.py`) is only a 1-hour media-purge loop with no Redis queue consumer; voice input (ASR) is unimplemented (`planned`); TTS defaults to dummy bytes; multi-turn conversation analysis has zero frontend UI; the `/check` page's image/audio mode tabs inject hardcoded fake scam text; and **zero human-blind or real-world scam evaluation data exists**.

---

## 2. What KAVACH Is

In actual running code, KAVACH is a **FastAPI + Next.js web and WhatsApp-webhook prototype** that inspects pasted text, links, and uploaded screenshots against **10 declarative YAML regex rules (44 patterns)**, **hand-written multilingual token-window extractors**, and **URL/UPI structural checks**, then maps the result via a pure deterministic function (`decide_verdict`) to one of five verdicts: `STOP`, `PAUSE`, `PROCEED_AFTER_NAMED_CHECK`, `NO_MONEY_OR_DATA_REQUEST`, or `CANNOT_READ_INPUT`.

---

## 3. The Problem It Solves

KAVACH targets digital financial scams aimed at Indian senior citizens, first-time UPI users, and families (fake SEBI/investment returns, "digital arrest" impersonation, KYC/OTP phishing, malicious `.apk` files, collect-request scams, and utility disconnection threats) by introducing a friction/pause layer before money is transferred, plus consent-gated family guardian alerts and a 1930/NCRP post-payment recovery checklist.

---

## 4. Current Architecture

- **Backend (`apps/api/kavach/`):** Python 3.13 + FastAPI (`main.py`), SQLAlchemy ORM (`db/models.py`, `db/session.py`), Alembic (`alembic/versions/0001_initial_schema.py`), optional Redis client (`state/redis_store.py`) with in-memory dev fallback, RapidOCR/Tesseract adapter (`intake/ocr.py`), optional Ollama/OpenAI-compatible HTTP client (`llm/client.py`).
- **Frontend (`apps/web/`):** Next.js 15.5.29 (App Router, `next/font/local`, 59 statically pre-rendered pages across `ta/en/hi/te/ml`), React 19, Tailwind CSS, Vitest (`40` tests).
- **Infrastructure (`docker-compose.yml`, `docker-compose.dev.yml`, `.github/workflows/ci.yml`):** Configured for 5 containers (`api`, `web`, `worker`, `postgres`, `redis`), **unverified locally** because Docker is not installed on this Windows host.

---

## 5. Complete Technical Workflow (Verified from Source Code)

1. **User opens KAVACH (`apps/web/app/[locale]/page.tsx`):** Loads localized landing page (`ta/en/hi/te/ml` via `lib/messages.ts`). Clicking Check navigates to `/[locale]/check`.
2. **User submits a suspicious message (`apps/web/app/[locale]/check/page.tsx`):**
   - For **Text / Link**: calls `POST /sim/message/stream` (SSE) -> `stream_check_pipeline()` / `run_check_pipeline()` in `apps/api/kavach/channels/simulator.py`.
   - For **Real Screenshot OCR**: the separate `ScreenshotUploadCard` component (`components/kavach/ScreenshotUploadCard.tsx`) submits `FormData` to `POST /check/screenshot` (`main.py:363`). **Defect:** The top mode tabs in `check/page.tsx:271–280` for `image` and `audio` do **not** send file bytes—they substitute hardcoded fake scam text strings and post them to `/sim/message/stream`.
3. **Input normalisation (`kavach/intake/normalise.py`, `kavach/intake/language.py`, `kavach/intake/ocr.py`):**
   - Images go through `read_image_text()` (Tesseract if installed, else RapidOCR Latin-only entity extraction, else fail-safe `low_confidence=True`).
   - Audio goes through `transcribe_audio_bytes()`, which defaults to `KAVACH_ASR_PROVIDER="planned"` and returns `low_confidence=True` (`could_not_read:voice_notes_planned`).
   - Language detection uses Unicode script blocks (`ta/hi/te/ml/en`).
4. **Deterministic extraction (`kavach/extract/entities.py:extract_entities`):** Regex extraction of UPI IDs, URLs, `.apk` filenames, phone numbers, currency amounts, regulator names, guaranteed-return phrases, plus an 8-token window (`INDIRECT_OTP_TOKEN_WINDOW=8`) matching credential/money object stems with verb stems, and negation/awareness guards (`is_awareness_report`).
5. **Parallel deterministic checks (`kavach/checks/runner.py:run_all_checks`):** Runs 5 checks in a `ThreadPoolExecutor`:
   - `check_upi_and_sebi_valid` (`checks/upi.py`) — format + `@valid` SEBI rule.
   - `check_urls` (`checks/url.py`) — brand lookalike/impersonation + SSRF-pinned single-hop HEAD unshortener (`checks/network.py`, enabled by default only in production).
   - `check_domain_age` (`checks/domain_age.py`) — RDAP lookup (`rdap.org`, disabled in dev unless `KAVACH_LIVE_NETWORK_CHECKS=true`).
   - `check_safe_browsing` (`checks/safe_browsing.py`) — Google Safe Browsing API (returns `unavailable` because `KAVACH_SAFE_BROWSING_API_KEY` is unset).
   - `check_scam_rules` (`checks/scam_rules.py`) — evaluates 10 rules / 44 regex patterns from `apps/api/rules/scam_rules.yaml` plus coercive-contact severity.
6. **Verdict decision (`kavach/verdict/engine.py:decide_verdict`):** Pure deterministic function. Any `STOP` rule/check failure -> `STOP`; unreadable/low-confidence -> `PAUSE`; no money/credential intent -> `NO_MONEY_OR_DATA_REQUEST`; otherwise default-safe `PAUSE` (or `PROCEED_AFTER_NAMED_CHECK` if only official deep links remain).
7. **When is an LLM called? (`kavach/channels/simulator.py:43–63`, `_should_run_llm_second_opinion`):**
   - **Never** when `LLM_PROVIDER=fake` (the default).
   - **Never** when `KAVACH_LLM_SECOND_OPINION=false` (the default) unless a caller explicitly passes `llm_provider="ollama"` or `"openai_compat"`.
   - Even when enabled, only called on `NO_MONEY_OR_DATA_REQUEST` or low-coverage `PAUSE`, and `apply_llm_escalation()` (`kavach/verdict/escalation.py`) can only **raise** risk with verbatim-grounded spans.
8. **If LLM is unavailable:** `classify_scam_signals()` / `produce_reply_detailed()` catch upstream errors/timeouts (`12s` default) and fall back to deterministic templates (`kavach/explain/templates.py`).
9. **Safety validation (`kavach/safety/validator.py`, `kavach/safety/judge.py`):** Layer-1 regex validator rejects any banned reassurance word ("safe", "secure", etc. in 5 languages) or verdict-contradicting advice, falling back to deterministic templates. Layer-2 LLM judge is skipped in `fake` mode.
10. **Storage (`kavach/events/log.py`, `kavach/guardian/store.py`, `kavach/db/models.py`):**
    - `InMemoryEventLog.record()` appends to an in-memory list and attempts SQLAlchemy `merge()` into `checks`, `entities`, `check_results` — **silently swallowing `SQLAlchemyError: pass`** (`events/log.py:145–146`).
    - `GuardianStore` persists households, alerts, consent events, operator queue, and reviews via SQLAlchemy (`kavach_dev.db` locally).
11. **Guardian system (`kavach/guardian/store.py`, `apps/web/app/[locale]/guardian/page.tsx`):** On `STOP` or `PAID`, creates a `GuardianAlert` with `content_shared=False`. Guardians only see `"Content not shared"` unless the protected user explicitly sends `SHARE`.
12. **WhatsApp integration (`kavach/main.py`, `kavach/channels/whatsapp.py`):** `GET/POST /webhooks/whatsapp` verifies Meta challenge + HMAC-SHA256 signature + replay IDs, queues `_process_whatsapp_message` in FastAPI `BackgroundTasks` (in-process, NOT Redis/RQ), and calls `send_whatsapp_text` / `send_whatsapp_template` (which no-ops when `KAVACH_WHATSAPP_ACCESS_TOKEN` / `PHONE_NUMBER_ID` are unset).

---

## 6. Feature-by-Feature Implementation Status (Completion Matrix)

| Feature | Classification | Evidence (File / Function) | Honest Notes |
|---|---|---|---|
| Text-based scam detection | **FULLY IMPLEMENTED** *(rule-based)* | `kavach/extract/entities.py`, `kavach/verdict/engine.py` | Works reliably on known patterns; 23–31 ms warm latency. |
| Rule-based detection | **FULLY IMPLEMENTED** | `apps/api/rules/scam_rules.yaml` (10 rules, 44 regexes), `checks/scam_rules.py` | Core engine; deterministic and well-tested. |
| AI / LLM-based analysis | **PROTOTYPE** *(OFF by default)* | `kavach/llm/client.py`, `scam_classifier.py`, `verdict/escalation.py` | Defaults to `fake`; `KAVACH_LLM_SECOND_OPINION=false`; 0% recall gain on CPU `qwen2.5:3b` ablation. |
| Multilingual scam detection | **PARTIALLY IMPLEMENTED** | `intake/language.py`, `extract/entities.py`, `explain/templates.py` | Works on synthetic `en/ta/hi/te/ml`; zero native-speaker review; misses Telugu `V2_TE_03`. |
| Tamil & Indic language support | **PARTIALLY IMPLEMENTED** | `apps/web/messages/{ta,hi,te,ml}.json`, `rules/scam_rules.yaml` | Inner UI pages (`/check`, `/guardian`, `/operator`, `/admin`) still have extensive hardcoded English text. |
| Code-mixed language handling | **PROTOTYPE** | `extract/entities.py`, `eval/cases_adversarial/` | Limited to hand-crafted Latin/Indic stems; no semantic code-mix model. |
| Screenshot upload | **PARTIALLY IMPLEMENTED** | `main.py:/check/screenshot`, `ScreenshotUploadCard.tsx` | Real binary upload works in `ScreenshotUploadCard`, **but** `/check` top `image` tab injects hardcoded fake scam text! |
| OCR extraction | **PARTIALLY IMPLEMENTED** | `kavach/intake/ocr.py` (`read_image_text`) | English PNG works via RapidOCR; Indic OCR requires Linux Tesseract (**UNVERIFIED** locally). |
| Conversation intelligence | **PARTIALLY IMPLEMENTED** | `kavach/extract/conversation.py`, `main.py:/check/conversation` | Backend deterministic 3-stage/3-contradiction engine works; **zero frontend UI** calls it. |
| Contextual scam detection | **PROTOTYPE** | `extract/conversation.py`, `extract/entities.py` (`is_awareness_report`) | Heuristic regex/turn-order checks, not semantic NLU. |
| OTP-related detection | **FULLY IMPLEMENTED** *(rule-based)* | `extract/entities.py` (`INDIRECT_OTP_TOKEN_WINDOW=8`, negation guard) | Detects direct/indirect OTP asks and ignores "never share OTP" tips. |
| Financial fraud detection | **PARTIALLY IMPLEMENTED** | `checks/upi.py`, `checks/url.py`, `checks/scam_rules.py` | Catches scripted scams; cannot verify real bank accounts, live SEBI registry, or novel social engineering. |
| Impersonation detection | **PARTIALLY IMPLEMENTED** | `extract/entities.py` (`_REGULATOR_RE`), `checks/url.py` | Catches 12 named agencies + domain lookalikes; regex-bound. |
| WhatsApp integration | **PARTIALLY IMPLEMENTED** | `channels/whatsapp.py`, `main.py:/webhooks/whatsapp` | Webhook signature/replay/command logic works locally; live Meta Cloud API delivery is **UNVERIFIED / not configured**. |
| Guardian dashboard | **FULLY IMPLEMENTED** *(local API)* | `apps/web/app/[locale]/guardian/page.tsx`, `guardian/store.py` | Real OTP-gated API wiring; enforces `"Content not shared"` until `SHARE`. |
| User authentication | **PARTIALLY IMPLEMENTED** | `kavach/auth/__init__.py` (`request_otp`, `verify_otp`, JWT) | Dev OTP (`123456`) + JWT work; **CRITICAL/HIGH gap:** production `request_otp` never calls `OTP_SENDER_URL`! |
| Role-based access control | **FULLY IMPLEMENTED** | `kavach/auth/__init__.py` (`resolve_role_for_phone`, `require_role`) | Server-side allowlist prevents privilege escalation. |
| Database persistence | **PARTIALLY IMPLEMENTED** | `db/models.py`, `db/session.py`, `events/log.py`, `guardian/store.py` | SQLite works locally for `GuardianStore`; `InMemoryEventLog.record` silently swallows `SQLAlchemyError`. |
| Redis caching / state | **PARTIALLY IMPLEMENTED** | `state/redis_store.py`, `worker.py` | Unit-tested with mocks; **UNVERIFIED** against live Redis 7; `worker.py` does not consume any Redis queue. |
| PostgreSQL integration | **UNVERIFIED** | `db/session.py`, `alembic/versions/0001_initial_schema.py`, `docker-compose.yml` | Code & migrations exist, but never executed against live PostgreSQL 16 on this machine. |
| Risk scoring | **SIMULATED / MOCKED** *(tier mapping only)* | `channels/simulator.py:_map_risk_tier` | No calibrated numeric risk score; only a 3-label map (`STOP`->`HIGH RISK`, `PAUSE`->`NEEDS VERIFICATION`, etc.). |
| Evidence-based explanations | **FULLY IMPLEMENTED** *(template-based)* | `explain/explainer.py`, `explain/templates.py`, `safety/validator.py` | Deterministic evidence lists + 5-language templates + zero-banned-word gate. |
| Voice input / Speech-to-Text | **NOT IMPLEMENTED** *(planned)* | `intake/ocr.py:transcribe_audio_bytes` | Defaults to `provider="planned"` -> fail-safe `PAUSE`. `faster_whisper` not in `requirements.txt`. |
| Text-to-Speech | **SIMULATED / MOCKED** | `speech/tts.py`, `main.py:/tts/speak` | Defaults to `FakeSpeaker` dummy bytes; `IndicF5Speaker` has no hosted service; zero frontend wiring. |
| Accessibility features | **PARTIALLY IMPLEMENTED** | `tests/token-contrast.test.ts`, `VerdictBadge.tsx`, `globals.css` | Good contrast tokens & icon+text+colour verdicts, but no screen-reader/senior-citizen usability testing and untranslated English copy. |
| Notifications | **PARTIALLY IMPLEMENTED** | `guardian/store.py`, `channels/whatsapp.py` | Stored in DB and shown in Guardian UI; outbound WhatsApp push/SMS unconfigured. |
| Real-time monitoring | **PROTOTYPE** | `observability/metrics.py`, `main.py:/admin/metrics`, `admin/page.tsx` | Basic in-memory/DB counters on manual refresh; no Prometheus/Grafana/alerting stack. |
| Production deployment | **NOT IMPLEMENTED** | `docker-compose.yml`, `.env.production.example` | No live cloud deployment, no TLS/reverse proxy, no production DB/Redis, no verified Docker boot locally. |

---

## 7. Actual AI/ML Capabilities (Brutal Honesty)

1. **Trained ML model?** **No.** Zero scikit-learn, PyTorch, HuggingFace, or fine-tuned classifiers exist anywhere in `D:\kavach`.
2. **Training pipeline?** **No.**
3. **Primary detection engine?** **100% deterministic rule-based** (`entities.py` + `scam_rules.yaml` + `verdict/engine.py`).
4. **Configured LLM provider?** `KAVACH_LLM_PROVIDER` defaults to `"fake"`, and `KAVACH_LLM_SECOND_OPINION` defaults to `"false"`. Real HTTP adapters exist for `ollama` and `openai_compat` (`kavach/llm/client.py`).
5. **What happens with `fake` provider?** Zero LLM inference runs. `models_used["intelligence"] = "not_executed"`, `decide_verdict` sets the verdict, deterministic templates render the reply, and Layer-2 safety judge is skipped.
6. **Semantic understanding vs keyword/pattern matching?** Primarily **keyword/regex/token-window matching**. Semantic LLM reasoning only runs if explicitly opted in with a live LLM endpoint, and on local CPU `qwen2.5:3b` it took `24–48s` per message with `0.0` recall gain (`eval/reports/three_way_heldout_v2.json`).
7. **Risk scoring & confidence scores?** **Not statistically calibrated.** `confidence` values from the LLM are raw self-reported floats; OCR confidence is length-weighted Tesseract word confidence (or RapidOCR mean score); there is no calibrated fraud probability model.
8. **Generalization to unseen scams?** Limited to structural invariants (e.g., unknown UPI + money intent -> default `PAUSE`, lookalike URL -> `STOP`). Novel social engineering phrased without currency/OTP/agency patterns (like Telugu `V2_TE_03`) will be missed (`NO_MONEY_OR_DATA_REQUEST`).

**Clear Verdict — What type of AI system is KAVACH today?**
> KAVACH today is a **deterministic rule-based expert system with an optional, disabled-by-default LLM wrapper (prompt-engineered JSON classifier + explainer) and a fail-safe verification architecture.** It is **not** a machine-learning-trained fraud detector.

---

## 8. Detection Engine Explanation

- **Layer 1 (`kavach/extract/entities.py`):** Extracts structured artefacts (UPI, URL, `.apk`, phone, currency amount, 12 agencies, guaranteed-return phrases), runs 8-token verb+object windows for indirect OTP/money requests, detects awareness/news reports (`is_awareness_report`) and negation ("never share OTP" / "मत बताएं").
- **Layer 2 (`kavach/checks/`):** Runs 5 checks in parallel: SEBI `@valid` UPI rule, URL lookalike/brand impersonation + SSRF-safe HEAD unshortener, RDAP domain age (`<90 days`), Google Safe Browsing (stubbed `unavailable` without key), and 10 YAML scam rules (44 regexes).
- **Layer 3 (`kavach/verdict/engine.py`):** Deterministic priority tree (`CANNOT_READ_INPUT` -> `STOP` -> low-confidence `PAUSE` -> `NO_MONEY_OR_DATA_REQUEST` -> default `PAUSE`).
- **Layer 4 (`kavach/verdict/escalation.py`):** Optional monotonic risk-raiser (`PAUSE->STOP` requires confidence >= `0.80` + 2 verbatim spans; `NO_MONEY->PAUSE` requires confidence >= `0.65` + 1 verbatim span). Never downgrades risk.

---

## 9. Multilingual Capabilities

- **Supported locales:** `ta` (Tamil), `en` (English), `hi` (Hindi), `te` (Telugu), `ml` (Malayalam).
- **What works:** Unicode block detection (`intake/language.py`), 5-language verdict templates (`explain/templates.py`), 5-language banned-word lists (`safety/validator.py`, `lib/banned-words.ts`), and Indic stems in `entities.py` / `scam_rules.yaml`.
- **Weaknesses:** Zero native-speaker linguistic validation; brittle to Indic morphology and Unicode ZWNJ (`\u200c`, directly causing the `V2_TE_03` miss); romanized/code-mixed Indic (Tanglish/Hinglish/Tenglish/Manglish) coverage is minimal; inner web pages still display hardcoded English headings, labels, and sample buttons regardless of active locale.

---

## 10. OCR and Screenshot Processing

- **Backend (`kavach/intake/ocr.py`):** Checks image magic bytes -> tries Tesseract (`eng+tam+hin+tel+mal`) with length-weighted word confidence -> falls back to RapidOCR (`rapidocr-onnxruntime`) restricted to Latin entities only (`extract_latin_entities_only`) -> if Indic expected with `<30%` Indic script share or garbled text, forces `low_confidence=True` -> fail-safe `PAUSE`.
- **Reality on this machine:** Tesseract is not installed on Windows; RapidOCR works on clear English PNGs (`STOP` verified live), while Indic screenshots cannot be read locally and safely fall back to `PAUSE`.
- **Frontend defect:** `ScreenshotUploadCard.tsx` calls real `POST /check/screenshot`, **but** `check/page.tsx:271–275` (`mode === "image"`) ignores the uploaded image bytes and sends a hardcoded fake SEBI scam string to `/sim/message/stream`.

---

## 11. Multi-Turn Conversation Intelligence

- **Backend (`kavach/extract/conversation.py`):** Deterministic loop calling `extract_entities` + `run_all_checks` + `decide_verdict` per turn, tracking 3 heuristic stages (`authority_setup`, `urgency_threat`, `action_extraction`) and 3 hardcoded cross-turn contradictions (`authority_vs_personal_upi`, `authority_vs_secrecy`, `contradictory_identities` between Bank and Enforcement agencies).
- **Reality:** Works via API (`POST /check/conversation`), but is **completely disconnected from the frontend** (zero UI components call it) and uses zero LLM contextual reasoning.

---

## 12. Frontend Implementation Status

- **Pages inspected (`apps/web/app/[locale]/`):** `/`, `/check`, `/demo`, `/guardian`, `/operator`, `/admin`, `/help/paid`, `/how-it-works`, `/consent`, `/privacy`, `/design-system`.
- **Connected to real API:** `/check` (text/link SSE stream + `ScreenshotUploadCard`), `/demo`, `/guardian` (alerts/consent/actions), `/operator` (queue/review), `/admin` (metrics/registries/eval).
- **Simulated / Placeholder / Incomplete:**
  - `/check` `image` and `audio` tabs inject hardcoded fake scam text (`check/page.tsx:271–280`).
  - `/help/paid` is a static 5-step checklist with copyable templates (no backend submission).
  - `/check/conversation` and `/tts/speak` have **no UI**.
  - Inner pages (`/check`, `/guardian`, `/operator`, `/admin`, `/help/paid`) hardcode most headings/labels in English even under `/ta`, `/hi`, `/te`, `/ml`.
- **Senior-citizen UX reality:** Large touch targets (`min-h-[54px]`) and clear `STOP`/`PAUSE` badges are positive, but `/check` is cluttered with developer/judge telemetry (`PipelineStrip`, `ThreeWayComparison`, `TemplateVsLlmComparison`, `KavachIntelligenceEngine`), which would overwhelm an actual senior citizen or first-time smartphone user.

---

## 13. Backend Implementation Status

- **Solid:** Modular FastAPI app (`main.py`), strict deterministic verdict/safety core (`100%` coverage on `verdict` + `safety/validator`), structured JSON logging, SSRF IP pinning, bounded chunked upload reader, OCR/webhook concurrency semaphores, Alembic initial migration.
- **Broken / Incomplete:**
  - `auth/__init__.py:request_otp()` never calls `OTP_SENDER_URL` to deliver OTPs in production.
  - `worker.py` is only a 32-line media-purge sleep loop (no Redis job queue consumer).
  - `events/log.py:InMemoryEventLog.record()` silently swallows `SQLAlchemyError`.
  - `main.py` WhatsApp webhook runs processing in in-process `BackgroundTasks` (lost on crash/restart).

---

## 14. Database and Infrastructure Status

| Component | Local Reality | Status |
|---|---|---|
| FastAPI (`uvicorn`) | Runs locally (`:8000`), `23–31 ms` warm latency | **LOCALLY FUNCTIONAL** |
| Next.js (`next start`) | Builds cleanly (`59/59` pages), serves `:3000` | **LOCALLY FUNCTIONAL** |
| SQLite (`kavach_dev.db`) | 12 tables created; `GuardianStore` persists | **LOCALLY FUNCTIONAL** *(dev only)* |
| PostgreSQL 16 | SQLAlchemy/Alembic configured; no local server | **ONLY CONFIGURED / UNVERIFIED** |
| Redis 7 | Client + fallback coded; no local server | **MOCKED IN TESTS / UNVERIFIED LIVE** |
| Docker Compose (5 services) | `docker` binary not installed locally | **ONLY CONFIGURED / UNVERIFIED** |
| Cloud Deployment | None exists | **NOT CONFIGURED** |

---

## 15. External Integration Status

| Integration | Status | Evidence |
|---|---|---|
| Local Ollama (`qwen2.5:3b`, `qwen3:4b`) | **LOCALLY FUNCTIONAL** *(slow on CPU, OFF by default)* | Detected on `/health`; 24–48s/call in `eval/reports/three_way_heldout_v2.json`. |
| OpenAI-compatible API | **ONLY CONFIGURED** | `KAVACH_OPENAI_BASE_URL` unset; mocked in unit tests only. |
| Meta WhatsApp Cloud API | **NOT CONFIGURED / UNVERIFIED** | Webhook receiver tested locally with synthetic HMAC; outbound Meta API never tested with real tokens. |
| SMS / OTP Delivery Gateway | **NOT IMPLEMENTED** | `OTP_SENDER_URL` is checked for truthiness in `auth/__init__.py:153`, but **zero HTTP call** exists to send the OTP. |
| Google Safe Browsing API | **NOT CONFIGURED** | `KAVACH_SAFE_BROWSING_API_KEY` unset; returns `unavailable`. |
| RDAP Domain Age (`rdap.org`) | **ONLY CONFIGURED** | Disabled in dev (`KAVACH_LIVE_NETWORK_CHECKS`); mocked in tests. |
| IndicF5 TTS Microservice | **NOT CONFIGURED** | `KAVACH_INDICF5_URL` unset; defaults to `FakeSpeaker`. |
| Local File Storage (`.kavach_media/`) | **LOCALLY FUNCTIONAL** | Writes temp media with 24h TTL purge; local disk only (no S3/MinIO wired in code despite MinIO mentions in early docs). |

---

## 16. Test Results (Executed Read-Only During This Audit)

| Command | Result | Passed | Failed | Skipped | Notes |
|---|---|---:|---:|---:|---|
| `python -m ruff check kavach tests` | **PASS** | All | 0 | 0 | Zero lint errors. |
| `python -m mypy kavach` | **PASS** | 60 files | 0 | 0 | Strict type checks clean. |
| `python -m pytest -p no:cacheprovider -q` | **PASS** | 139 | 0 | 0 | Unit + FastAPI TestClient + SQLite + mocked network/Redis/LLM tests. |
| `npx tsc --noEmit` (`apps/web`) | **PASS** | All | 0 | 0 | Zero TypeScript errors. |
| `npm test` (`vitest run`, `apps/web`) | **PASS** | 40 | 0 | 0 | 5 test files (verdict badges, banned words, contrast, formatters, API page smoke). |
| `docker compose up` / live Postgres / live Redis / Linux 5-lang Tesseract | **NOT EXECUTED** | — | — | — | Docker, Postgres 16, Redis 7, and Tesseract are not installed on this Windows host. |

---

## 17. Evaluation and Benchmark Credibility

**CRITICAL HONESTY FINDING: 100% of reported accuracy metrics come from synthetic or advisory-derived datasets. Zero real-world scam data and zero human-blind data have been evaluated.**

| Dataset | Origin | Cases | Provider | Accuracy | Precision | Recall | F1 | FPR | Credibility / Limitations |
|---|---|---:|---|---:|---:|---:|---:|---:|---|
| `eval/cases/` (`latest.json`) | Synthetic dev (172) + stress (40) | 212 | `fake` (rules) | 98.58% (`100%` dev / `92.5%` stress) | 100.0% (actionable) | 100.0% (actionable) | 100.0% | 0.0% | In-sample development suite; not independent. |
| `eval/cases_unseen/unseen_eval.yaml` (`unseen_latest.json`) | Synthetic (pre-Phase-2) | 50 | `fake` (rules) | 78.0% | 85.19% | 76.67% | 80.70% | 20.0% | Later used for tuning -> now **dev data**, not unseen. |
| `eval/cases_heldout_v2/heldout_v2.yaml` (`heldout_v2_latest.json`) | Frozen synthetic (author-written) | 40 | `fake` (rules) | 97.5% (39/40) | 100.0% | 95.0% | 97.44% | 0.0% | Author-written synthetic; 1 Telugu FN (`V2_TE_03`); small sample (`8`/lang). |
| `eval/cases_adversarial/adversarial.yaml` (`adversarial_latest.json`) | Frozen synthetic adversarial | 20 | `fake` (rules) | 100.0% (20/20) | 100.0% | 100.0% | 100.0% | 0.0% | Author-written; only 2 cases per Indic language. |
| `heldout_v2` 10-case slice (`three_way_heldout_v2.json`) | Frozen synthetic slice | 10 | `ollama:qwen2.5:3b` (CPU) | Rules `60%` / +LLM `60%` / LLM `50%` | `57.1%` / `57.1%` / `0%` | `80%` / `80%` / `0%` | — | `60%` / `60%` / `0%` | Proves local 3B LLM added `0.0` recall gain at `24s` p95 latency. |
| `eval/cases_human_blind/human_blind.yaml` | Human-blind | **0** | — | **NOT MEASURED** | — | — | — | — | File does not exist (`BLOCKED`). |

---

## 18. Security Findings

| Severity | Finding | Location | Impact |
|---|---|---|---|
| **HIGH** | **Production OTP delivery is unimplemented** — `request_otp()` checks `OTP_SENDER_CONFIGURED` but never sends an HTTP request to `OTP_SENDER_URL`. | `apps/api/kavach/auth/__init__.py:149–163` | Production login is completely non-functional even when `KAVACH_OTP_SENDER_URL` is configured. |
| **HIGH** | **No durable background job queue for WhatsApp webhooks** — webhook processing runs in FastAPI `BackgroundTasks` in-process; `worker.py` only purges media. | `apps/api/kavach/main.py`, `apps/api/kavach/worker.py` | Process restarts drop in-flight WhatsApp messages silently. |
| **MEDIUM** | **Silent DB write failures in `InMemoryEventLog.record()`** (`except SQLAlchemyError: pass`). | `apps/api/kavach/events/log.py:145–146` | Audit/check records can silently vanish from Postgres/SQLite without alerting. |
| **MEDIUM** | **Frontend `/check` image/audio tabs fabricate scam inputs** instead of uploading file bytes. | `apps/web/app/[locale]/check/page.tsx:271–280` | Misleads users and judges into thinking OCR/voice analysis ran on their uploaded file. |
| **MEDIUM** | **Live Postgres, Redis, and Docker security boundaries unverified** on local host; no TLS/reverse-proxy config in repo. | `docker-compose.yml` | Deployment-time misconfiguration risk. |
| **LOW** | **Local `.kavach_media/` disk storage** without S3/encryption-at-rest and **per-process `_OCR_SEMAPHORE`** (not cluster-wide across multiple replicas). | `kavach/intake/media.py`, `kavach/main.py` | Horizontal scaling needs shared object storage + distributed concurrency control. |
| **INFO** | Strong baseline controls already verified: fail-closed prod secrets, SSRF single-DNS IP pinning + IPv4-mapped IPv6 blocking, bounded 64 KB chunked upload reader (`413`), HMAC-SHA256 webhook verification + replay dedup, server-side RBAC allowlist, salted E.164 phone hashing. | `config.py`, `checks/network.py`, `main.py`, `auth/__init__.py` | Solid security foundation for a prototype. |

---

## 19. Current Limitations

- Rule-based detection only by default; brittle to novel wording, Indic morphology, and ZWNJ (`V2_TE_03`).
- Local CPU LLM inference (`24–48s`) is too slow for real-time senior-citizen chat and yielded zero recall gain in ablation.
- No real-world or human-blind evaluation data.
- No live Meta WhatsApp, SMS OTP, Safe Browsing, Postgres, or Redis verification.
- No voice note transcription (ASR) or real spoken audio (TTS).
- Heavy developer telemetry on `/check` compromises senior-citizen simplicity.

---

## 20. Missing Features (Promised or Expected for Real-World Use)

1. Real production OTP sender HTTP integration (`KAVACH_OTP_SENDER_URL` client).
2. Real Redis/RQ worker consumer for durable WhatsApp webhook processing.
3. Frontend UI for `/check/conversation` (multi-turn conversation analysis).
4. Removal/replacement of fake hardcoded text in `/check` image/audio tabs.
5. Real Indic ASR (e.g., `faster-whisper` or IndicConformer) and hosted IndicF5 TTS.
6. Human-blind evaluation dataset (`eval/cases_human_blind/human_blind.yaml`) + native-speaker review (`ta/hi/te/ml`).
7. Full i18n translation of inner pages (`/check`, `/guardian`, `/operator`, `/admin`, `/help/paid`).
8. Production deployment manifests (TLS, reverse proxy, managed Postgres/Redis, object storage, observability/alerting).

---

## 21. Production Readiness Assessment

| Readiness Level | Verdict | Reason |
|---|---|---|
| **Local development** | **READY** | Backend (`:8000`) + Frontend (`:3000`) + SQLite + 179 automated tests run cleanly. |
| **Local demonstration** | **READY** *(with caveats)* | Fast (`23–31 ms`), clear UI, real English OCR via `ScreenshotUploadCard`; must avoid broken `/check` image/audio tabs and disclose `fake` LLM mode. |
| **Hackathon demonstration** | **READY** *(if honestly framed)* | Strong safety invariants, clean architecture, honest documentation; judges will challenge rule-based-only default and synthetic-only evals. |
| **Controlled testing** | **NOT READY** | Needs real OTP sender, fixed `/check` image/audio tabs, live Postgres + Redis + Docker verification, and logged DB errors. |
| **Supervised pilot** | **NOT READY** | Needs live Meta WhatsApp integration, durable Redis worker, Linux 5-lang Tesseract verification, native-speaker review, and simplified senior UI. |
| **Public beta** | **NOT READY** | Needs human-blind evaluation, GPU-backed LLM/ML model with proven recall gain, voice support, and full security pentest. |
| **Production deployment** | **NOT READY** | No cloud deployment, no SMS OTP, no durable queue, no real-world accuracy evidence. |

---

## 22. Technical Debt

- **Documentation sprawl:** `docs/` contains 30+ markdown reports across multiple historical phases with overlapping/superseded narratives.
- **Dual screenshot paths on `/check`:** Working `ScreenshotUploadCard` sits alongside a legacy fake `mode === "image"` tab in `check/page.tsx`.
- **Silent exception swallowing** in `events/log.py` (`except SQLAlchemyError: pass`).
- **Stale `.kavach_media/` test files** left in local working directory (`60+` files on disk until purge runs).
- **Hardcoded English UI strings** scattered across 5 inner Next.js pages despite having `messages/*.json`.

---

## 23. Priority-Wise Development Roadmap

- **P0 (Before any controlled test):** Wire real HTTP OTP delivery in `auth/__init__.py`; remove fake hardcoded strings in `check/page.tsx` image/audio tabs (route image tab to `POST /check/screenshot`, label audio tab honestly as unavailable); stop swallowing `SQLAlchemyError` in `events/log.py`; run full `docker-smoke` on Linux CI (Postgres 16 + Redis 7 + 5-lang Tesseract).
- **P1 (Before supervised pilot):** Implement real Redis/RQ worker in `worker.py`; connect live Meta WhatsApp Cloud API sandbox; wire `/check/conversation` UI; complete full `ta/hi/te/ml` UI translations; build a simplified "Senior Mode" `/check` view without developer telemetry; collect and run the human-blind evaluation (`100+` real messages) + native-speaker review.
- **P2 (Real AI depth & scale):** Train or fine-tune a lightweight multilingual scam classifier (or host a GPU-accelerated LLM with measured recall gain on human-blind data); integrate real Indic ASR + TTS; deploy with TLS, managed Postgres/Redis, S3-compatible media storage, and Prometheus/alerting.

---

## 24. Final Honest Verdict & Transparent Completion Percentage

### Post-Fix Gap Remediation Status (Tasks 1–6)

| Gap | Status | Evidence (Files & Tests) | Live / External Verification |
|---|---|---|---|
| **Task 1 — Real OTP delivery** | **FIXED** *(mock-verified)* | `apps/api/kavach/auth/__init__.py` (`_deliver_otp_http`, `request_otp`), `apps/api/tests/test_task1_otp_delivery.py` (4 tests using `httpx.MockTransport`) | Real SMS gateway: **UNVERIFIED** |
| **Task 2 — Fake image/audio tabs on `/check`** | **FIXED** | `apps/web/app/[locale]/check/page.tsx` (uploads real `File` via `FormData` to `POST /check/screenshot`; `audio` tab disabled as "Coming soon"), `apps/web/tests/task2-check-no-fake-tabs.test.tsx` (2 tests); zero `SEBI-registered advisor\|digital arrest` hits in non-test `.tsx` | Indic OCR (Linux Tesseract): **UNVERIFIED** |
| **Task 3 — Wire `/check/conversation` into frontend** | **FIXED** | `apps/web/components/kavach/ConversationChecker.tsx`, `apps/web/lib/api.ts` (`checkConversation`), mounted on `/check`, `apps/web/tests/task3-conversation-checker.test.tsx` (2 tests) | Deterministic backend only |
| **Task 4 — Wire `/tts/speak` into frontend** | **FIXED** | `apps/web/components/kavach/TtsListenButton.tsx`, `apps/web/lib/api.ts` (`synthesizeSpeech`), `apps/api/kavach/speech/tts.py` (`is_playable_audio`), `apps/web/tests/task4-tts-listen-button.test.tsx` (2 tests) | Hosted IndicF5 TTS: **UNVERIFIED** |
| **Task 5 — Stop silently swallowing DB errors** | **FIXED** | `apps/api/kavach/events/log.py` (`logger.exception`, `db_write_failures`, `last_db_error_at`), `apps/api/kavach/main.py` (`/health` fields), `apps/api/tests/test_task5_db_error_logging.py` (1 test) | Live PostgreSQL 16: **UNVERIFIED** |
| **Task 6 — Real Redis background worker** | **FIXED** *(Option a, mock-verified)* | `apps/api/kavach/worker.py` (`enqueue_whatsapp_job`, `consume_one_whatsapp_job`, DLQ + scheduled media purge), `apps/api/kavach/main.py` (`USE_REDIS_QUEUE`), `apps/api/tests/test_task6_redis_worker.py` (3 tests) | Live Redis 7 & Meta Cloud API: **UNVERIFIED** |

### Round 2 Remediation Status (Tasks A–G)

| Task | Status | Evidence (Files & Tests) | Honesty / UNVERIFIED Notes |
|---|---|---|---|
| **Task A — Real `fakeredis` worker, idempotency, retries, SIGTERM, fallback** | **DONE** *(mock-verified)* | `apps/api/requirements-dev.txt`, `apps/api/kavach/worker.py`, `apps/api/kavach/main.py`, `apps/api/tests/test_round2_task_a_worker.py` (5 tests against `fakeredis 2.41.0`) | Live Redis 7: **UNVERIFIED** |
| **Task B — Linux CI (`integration` + `docker-smoke`) & integration tests** | **DONE** *(CI UNVERIFIED)* | `.github/workflows/ci.yml`, `pytest.ini`, `apps/api/tests/test_round2_task_b_integration.py`, `apps/api/tests/fixtures/ocr_{en,hi}_sample.png` (`3 skipped` locally) | GitHub Actions Linux CI & Docker: **UNVERIFIED** until pushed |
| **Task C — Alembic lint & migration upgrade/downgrade** | **DONE** | `apps/api/alembic/env.py`, `apps/api/alembic/versions/0001_initial_schema.py`; `ruff check .` = 0 errors across whole `apps/api`, `alembic upgrade head` + `downgrade base` verified on throwaway SQLite | Live PostgreSQL 16 migration: **UNVERIFIED** |
| **Task D — Real-socket local mock OTP sender + rate limits + lockout** | **DONE** *(local socket)* | `tools/mock_otp_sender/server.py`, `apps/api/kavach/auth/__init__.py` (per-phone/per-IP rate limits), `apps/api/tests/test_round2_task_d_otp_socket.py` (2 tests) | Real production SMS gateway: **UNVERIFIED** |
| **Task E — Security findings verification & hardening** | **DONE** | `apps/api/kavach/main.py` (`Cache-Control: no-store` on `/auth/*` + verified baseline security headers), `apps/api/tests/test_round2_task_e_security_headers.py` | Live Postgres/Redis/TLS proxy: **UNVERIFIED** |
| **Task F — i18n completeness across 5 locales** | **DONE** *(MACHINE-DRAFTED)* | `apps/web/messages/{en,ta,hi,te,ml}.json`, `ConversationChecker.tsx`, `TtsListenButton.tsx`, `check/page.tsx`, `apps/web/tests/round2-task-f-i18n.test.ts` (2 tests) | Non-English (`ta/hi/te/ml`) translations are **MACHINE-DRAFTED** — require native-speaker review |
| **Task G — Human-blind evaluation tooling (no fabricated data)** | **DONE** *(eval NOT RUN)* | `tools/human_blind/{schema.json,collection_template.csv,README.md,validator.py,runner.py}`, `apps/api/tests/test_round2_task_g_human_blind_tooling.py` (3 tests using synthetic fixture) | Human-blind evaluation is **NOT RUN** (0 credit until real `N>=200`, `>=3` labelers data exists) |

### Recomputed Weighted Score (Same Formula as Original Section 24)

| Category | Weight | Original | Round 1 | Round 2 | Earned | Honest Justification & Caps |
|---|---:|---:|---:|---:|---:|---|
| 1. Core Deterministic Detection & Safety Invariants | 15 | 80% | 80% | 80% | 12.0 | Unchanged; regex-based, no real-world eval |
| 2. AI / LLM Intelligence & ML Depth | 15 | 30% | 30% | 30% | 4.5 | Out of scope; unchanged |
| 3. Multilingual & Code-Mixed Support | 10 | 55% | 55% | 65% | 6.5 | 100% 5-locale key parity + zero banned words (`round2-task-f-i18n.test.ts`); capped because `ta/hi/te/ml` are **MACHINE-DRAFTED** |
| 4. Screenshot OCR & Voice (ASR / TTS) | 10 | 30% | 45% | 45% | 4.5 | Unchanged locally (Tesseract Linux CI still UNVERIFIED) |
| 5. Multi-Turn Conversation Intelligence | 5 | 40% | 70% | 70% | 3.5 | Unchanged |
| 6. WhatsApp & Family Guardian Flow | 10 | 50% | 60% | 70% | 7.0 | `fakeredis` SET NX idempotency, 3-attempt retry+backoff->DLQ, SIGTERM, Redis-down 200 fallback; capped (live Meta/Redis UNVERIFIED) |
| 7. Auth, RBAC, Security & Privacy | 10 | 60% | 80% | 85% | 8.5 | Real-socket OTP test, per-phone/per-IP rate limits, 5-attempt lockout, `Cache-Control: no-store` on `/auth/*`; capped (live SMS UNVERIFIED) |
| 8. Database, Redis & Infrastructure | 10 | 45% | 60% | 70% | 7.0 | Full-tree `ruff`/`mypy`, `alembic upgrade/downgrade`, Linux CI + integration tests written; capped at partial credit (CI **UNVERIFIED**) |
| 9. Frontend UX & Senior Accessibility | 10 | 55% | 70% | 75% | 7.5 | Localized `ConversationChecker`/`TtsListenButton`/`/check` title + `48/48` Vitest pass; needs senior testing & full inner-page i18n |
| 10. Independent Evaluation & Production Deployment | 5 | 30% | 30% | 30% | 1.5 | Human-blind eval gets **0 credit** until real data exists (tooling only; **NOT RUN**); live cloud deploy = 0 |
| **TOTAL** | **100** | **49.5%** | **58.5%** | — | **62.5%** | **62.5% (strictly capped on all UNVERIFIED / MACHINE-DRAFTED / NOT-RUN items)** |

> **Synthetic DEV_ONLY Stress-Testing Note (2026-12-18):** Additional rule and obfuscation-normalizer improvements were tested against 304 synthetic `DEV_ONLY` seed rows (`70%` TUNE / `30%` HOLDOUT, see `reports/dev_seed_baseline_tune.md`, `reports/dev_seed_after_tune.md`, `reports/dev_seed_holdout_final.md`) and mapped to `data/threat_catalog/threats.yaml`. **The weighted completion score (`62.5%`) was intentionally NOT increased from synthetic dev results.**

**What remains to cross 60%+:** Live Linux CI `docker-smoke` verification (PostgreSQL 16 + Redis 7 + 5-language Tesseract), human-blind evaluation dataset (`eval/cases_human_blind/human_blind.yaml`), live Meta WhatsApp + SMS OTP credentials, full 5-language inner-page translation, and a genuinely effective ML/GPU-LLM layer.

---

## Phase 10 — Direct Answers to the 15 Questions

1. **What exactly is KAVACH today in one paragraph?**
   KAVACH today is a locally runnable FastAPI + Next.js deterministic scam-triage prototype for Indian families that checks pasted text, links, and English screenshots against 10 YAML regex rules (44 patterns), hand-written multilingual token-window extractors, and URL/UPI checks, enforces strict fail-safe `PAUSE` and zero-"safe"-wording guarantees, and demonstrates consent-gated family guardian alerts—while keeping its optional LLM layer disabled by default (`fake` provider) and lacking live WhatsApp, SMS OTP, voice, PostgreSQL/Redis verification, and real-world evaluation.
2. **How does KAVACH detect a scam from beginning to end?**
   Input is normalised (and optionally OCR'd via RapidOCR/Tesseract) -> `extract_entities()` pulls UPIs, URLs, `.apk`s, amounts, agencies, and 8-token credential/money verb-object pairs -> `run_all_checks()` runs 5 deterministic/adapter checks in parallel -> `decide_verdict()` maps failures deterministically to `STOP`/`PAUSE`/`NO_MONEY_OR_DATA_REQUEST` -> (only if explicitly enabled with a live LLM) `classify_scam_signals()` + `apply_llm_escalation()` may raise risk with verbatim spans -> deterministic 5-language templates render the reply -> `safety/validator.py` blocks any banned reassurance words.
3. **Is it genuinely an AI-powered system or primarily a rule-based prototype?**
   **Primarily a rule-based prototype** with an optional, disabled-by-default LLM prompt wrapper. It has no trained ML model, no training pipeline, and runs 100% on deterministic rules in its default configuration.
4. **Which features are genuinely working?**
   Deterministic text/link scam rules (`en/ta/hi/te/ml`), fail-safe `PAUSE` & zero-banned-word safety validator, English PNG OCR via `ScreenshotUploadCard` -> `POST /check/screenshot`, backend multi-turn conversation endpoint, consent-gated Guardian alerts (`Content not shared`), Operator queue/review, RBAC allowlist + dev OTP + JWT revocation, SSRF IP-pinned unshortener, bounded upload/OCR/webhook controls, and 179 automated tests.
5. **Which features are only partially working?**
   Multilingual UI & detection (English strings on inner pages, Telugu `V2_TE_03` miss, no native review), OCR (English works; Indic requires unverified Linux Tesseract), WhatsApp integration (local webhook receiver works; outbound Meta API unconfigured), Database persistence (SQLite works; `InMemoryEventLog` swallows DB errors; Postgres unverified), Redis state (mocked in tests; no live Redis or RQ worker), and `/check` screenshot flow (real card works, legacy tab is fake).
6. **Which features are simulated or mocked?**
   Default LLM provider (`fake`), TTS (`FakeSpeaker` dummy bytes), `/check` top `image` and `audio` mode tabs (hardcoded fake scam text strings), risk tier labels (no statistical risk score), Google Safe Browsing (returns `unavailable`), and dev OTP (`123456`).
7. **Which features exist only in documentation (or planned)?**
   Voice note transcription / ASR (`planned`), live hosted IndicF5 TTS, real production SMS OTP delivery, Redis/RQ background job queue processing, MinIO/S3 object storage, human-blind evaluation dataset, native-speaker linguistic validation, and live cloud deployment.
8. **What percentage of the planned product is genuinely implemented?**
   **49.5%** (~50%) of a real-world production product (transparent 10-category weighted breakdown in Section 24).
9. **What are the five biggest technical weaknesses?**
   (1) Production `request_otp()` never sends an OTP over HTTP; (2) zero trained ML model and disabled/unhelpful CPU LLM (`0.0` recall gain at `24–48s`); (3) `/check` image/audio tabs fabricate scam text while `/check/conversation` has no UI; (4) zero human-blind or real-world scam evaluation data; (5) unverified Postgres/Redis/Docker/Linux-Tesseract stack + non-durable in-process WhatsApp `BackgroundTasks` (`worker.py` has no queue).
10. **What are the five strongest aspects of the project?**
    (1) Non-negotiable safety architecture (never says "safe", fail-safe `PAUSE`, `100%` coverage on `verdict` + `safety/validator`); (2) privacy-first guardian consent (`Content not shared` until `SHARE`); (3) disciplined security hardening (fail-closed prod secrets, anti-DNS-rebinding SSRF IP pinning, bounded chunked uploads, HMAC webhook verification); (4) strong automated test & static-analysis hygiene (`139` backend + `40` frontend tests, `0` ruff/mypy/tsc errors); (5) honest separation of synthetic datasets and explicit provenance labelling.
11. **Can it genuinely protect a real user today? Under what limitations?**
    Only in a narrow, supervised local demo for English/basic Indic pasted text or clear English screenshots of common scripted scams. It **cannot** reliably protect a real user in the wild today because it has no live WhatsApp/SMS delivery, no voice support, misses novel phrasing, has not been tested on real-world scams, and overwhelms seniors with developer UI.
12. **Is it ready for a hackathon demonstration?**
    **Yes, with strict honesty**—provided you demo the real text/link flow and `ScreenshotUploadCard`, avoid the broken `/check` image/audio tabs, and explicitly frame the system as a deterministic-first safety architecture with an optional LLM escalation layer rather than claiming a trained AI model.
13. **Is it ready for real users?**
    **No.** Do not onboard real senior citizens or families until P0 and P1 items (real OTP delivery, durable queue, live WhatsApp, fixed UI tabs, simplified Senior Mode, Linux 5-lang OCR, and human-blind validation) are completed.
14. **What must be completed before calling it a production-ready application?**
    Wire real SMS/WhatsApp OTP delivery; implement durable Redis/RQ workers; verify live PostgreSQL 16 + Redis 7 + 5-language Tesseract in Docker; fix `/check` fake tabs and wire `/check/conversation`; complete full 5-language UI translation and senior usability testing; collect and pass a real human-blind evaluation (`100+` real messages); add a genuinely effective GPU-hosted LLM or trained multilingual classifier; and deploy with TLS, object storage, and monitoring.
15. **If you were judging this project, what would you criticize?**
    (1) Calling it "AI-powered" when the default engine is 100% regex/rules and the LLM is off by default; (2) 100% synthetic evaluation with zero human-blind or real-world data; (3) the `/check` image/audio tabs silently injecting hardcoded scam strings (a red flag if a judge uploads a benign photo there!); (4) `request_otp()` never actually sending OTPs in production; and (5) `/check` looking like an engineer's debug panel rather than an interface built for a 70-year-old senior citizen.
