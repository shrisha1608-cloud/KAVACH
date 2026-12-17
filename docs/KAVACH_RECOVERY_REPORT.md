# KAVACH Security Recovery, Verification & Evaluation Integrity Report

- **Branch:** `feat/kavach-3-0-evolution`
- **Phase 1 Security Commit:** `b0e3ac3`
- **Scope:** Security hardening, real end-to-end local verification, AI evaluation integrity audit, and live demonstration readiness (no new major features, no frozen evaluation dataset edits, no remote push, no merge into `main`).

---

## Executive Readiness Summary

| Area | Status | Evidence Summary |
|---|---|---|
| Production secrets fail-closed & Compose hardening | **VERIFIED** | `docker-compose.yml` requires externally supplied secrets (`:?`), `config.py` rejects empty/short/known-default secrets in production, `docker-compose.dev.yml` isolates local dev, CI `docker-smoke` generates ephemeral `openssl rand -hex` secrets. |
| Bounded screenshot upload & OCR concurrency | **VERIFIED** | Streaming 64 KB chunk reader (`_read_upload_bounded`), upfront `Content-Length` guard (`413`), empty/non-image rejection (`400`), `asyncio.Semaphore` + `asyncio.to_thread` (`503` when saturated). |
| SSRF DNS-rebinding & IPv4-mapped IPv6 protection | **VERIFIED** | Single DNS resolution (`resolve_safe_public_ip`), pinned IP connection with `Host` + TLS `sni_hostname`, `::ffff:127.0.0.1` / `::ffff:169.254.169.254` & mixed public/private DNS blocked. |
| WhatsApp webhook bounds (rate limit, payload, concurrency) | **VERIFIED** | Separate bounded `"webhook:whatsapp"` rate limit (`429`), `256 KB` payload cap (`413`), `threading.BoundedSemaphore` worker cap, HMAC-SHA256 + replay protection preserved. |
| Live local API & Next.js user journeys | **VERIFIED** | Exercised live FastAPI (`:8000`) & production Next.js (`:3000`): 5-language text checks, real PNG OCR (`STOP` on readable scam PNG, `PAUSE` on blank/unreadable PNG), conversation analysis, OTP + RBAC, signed/unsigned webhook, 10/10 SSR routes HTTP `200`. |
| Automated Backend & Frontend test suites | **VERIFIED** | Backend: `139 passed`, `89%` total coverage (`3824` stmts), `100.00%` (`209/209`) on `kavach.verdict` + `kavach.safety.validator`, `ruff=0`, `mypy=0` (`60` files). Frontend: `tsc=0`, `vitest=40/40`, `next build` clean. |
| PostgreSQL 16 + Redis 7 + Linux 5-lang Tesseract live stack | **NOT VERIFIED** *(local Windows)* | Docker is not installed locally; local runs use SQLite + dev in-memory state fallback. Full 5-service Compose & Linux 5-lang Tesseract verification requires GitHub Actions `docker-smoke` or a Docker host. |
| Live Meta WhatsApp Cloud API & SMS OTP delivery | **PARTIALLY VERIFIED** | Webhook signature verification, replay protection, and payload handling verified locally; outbound Meta Cloud API delivery and production SMS OTP provider remain unconfigured locally. |
| Independent Human-Blind Evaluation | **BLOCKED** | `eval/cases_human_blind/human_blind.yaml` does not exist; requires owner-collected human messages per `docs/HUMAN_BLIND_EVALUATION_PROTOCOL.md`. |
| Native-speaker linguistic validation (`ta/hi/te/ml`) | **PLANNED** | Defined in `docs/NATIVE_SPEAKER_VALIDATION_PLAN.md`; not yet executed by native speakers. |

---

## Phase 1 — Critical Security Fixes (`b0e3ac3`)

| Finding | Fix Implemented | Verification Status |
|---|---|---|
| **1. Docker Compose default secrets** | Removed all hardcoded fallback secrets from `docker-compose.yml` (enforcing `${POSTGRES_PASSWORD:?...}`, `${KAVACH_JWT_SECRET:?...}`, `${KAVACH_HASH_SALT:?...}`). Added `validate_production_secret()` in `apps/api/kavach/config.py` rejecting empty, `<16` char, `"change-in-prod"`, and known-default secrets when `KAVACH_ENV=production`. Added `docker-compose.dev.yml` for explicit local development (`KAVACH_ENV=development`) and updated `.github/workflows/ci.yml` (`docker-smoke`) to inject ephemeral `openssl rand -hex` secrets. | **VERIFIED** (`test_validate_production_secret_rejects_missing_short_and_known_defaults`, `test_docker_compose_has_no_fallback_production_secrets`, plus live import fail-closed check) |
| **2. Screenshot upload memory & OCR concurrency** | Implemented `_read_upload_bounded()` streaming uploads in `64 KB` chunks and failing immediately with HTTP `413` before buffering oversized payloads; added middleware `Content-Length` guard (`413`); rejected empty `0`-byte uploads and disallowed MIME/APK uploads (`400`); wrapped `run_check_pipeline` in `_OCR_SEMAPHORE = asyncio.Semaphore(OCR_MAX_CONCURRENCY)` + `asyncio.to_thread` returning HTTP `503` when saturated. | **VERIFIED** (`test_screenshot_upload_rejects_oversized_and_malformed_uploads`, `test_screenshot_upload_enforces_ocr_concurrency_limit`, plus live HTTP tests) |
| **3. SSRF & DNS-rebinding protection** | Hardened `apps/api/kavach/checks/network.py`: `_is_public_ip()` unwraps IPv4-mapped IPv6 (`ip.ipv4_mapped`) blocking `::ffff:127.0.0.1` and `::ffff:169.254.169.254`; `resolve_safe_public_ip()` resolves DNS **once** and verifies every returned IP is public; `unshorten_url_http()` connects directly to the pinned public IP with explicit `Host` header and TLS `extensions={"sni_hostname": ...}` and fails closed if resolution fails. | **VERIFIED** (`test_ssrf_blocks_ipv4_mapped_ipv6_and_pins_single_dns_resolution`, `test_ssrf_blocks_host_with_mixed_public_and_private_dns_records`, `test_item15_*`) |
| **4. WhatsApp webhook bounds** | Added separate bounded `"webhook:whatsapp"` rate-limit bucket (`WEBHOOK_RATE_LIMIT_REQUESTS=300/60s` → HTTP `429`), strict `256 KB` payload cap (`MAX_WEBHOOK_BODY_BYTES` → HTTP `413`), and `_WEBHOOK_SEMAPHORE = threading.BoundedSemaphore(8)` around background processing while preserving HMAC-SHA256 verification and replay deduplication. | **VERIFIED** (`test_whatsapp_webhook_enforces_payload_cap_and_bounded_rate_limit`, plus live HTTP signed/unsigned webhook checks) |

---

## Phase 2 — Actual Feature Verification (Live Local Execution)

Executed against live FastAPI (`uvicorn kavach.main:app` on `127.0.0.1:8000`, `KAVACH_ENV=development`) and live production Next.js (`next start` on `127.0.0.1:3000`):

| User Journey | Mode | Observed Result | Status |
|---|---|---|---|
| `GET /health` & `GET /ready` | Live HTTP (`:8000`) | `200 OK`; `env=development`, `llm_provider=fake`, detects local Ollama models (`qwen2.5:3b`, `qwen3:4b`, etc.); `database=true`, `registry_access=true`, `redis=true` (dev fallback). | **VERIFIED** *(dev mode)* |
| Multilingual text scam analysis (`en/ta/hi/te/ml` + benign) | Live HTTP (`POST /sim/message`) | `en` CBI digital arrest → `STOP` (`3074.8 ms` cold Redis backoff); `ta` electricity disconnect → `PAUSE` (`29.3 ms`); `hi` KYC+OTP → `STOP` (`23.3 ms`); `te` bank block+OTP → `STOP` (`30.8 ms`); `ml` KYC+OTP → `STOP` (`29.1 ms`); `en` RBI advisory → `NO_MONEY_OR_DATA_REQUEST` (`30.8 ms`). | **VERIFIED** |
| Screenshot upload & OCR (`POST /check/screenshot`) | Live HTTP (`:8000`, RapidOCR) | Readable 30px English scam PNG → `200 STOP`; unreadable 10px bitmap PNG → `200 PAUSE` (fail-safe); blank PNG → `200 PAUSE` (fail-safe); `.apk` upload → `400`; `0`-byte PNG → `400`. | **VERIFIED** *(English OCR; Indic image OCR requires Linux Tesseract)* |
| Multi-turn conversation analysis (`POST /check/conversation`) | Live HTTP (`:8000`) | 3-turn SEBI fake investment conversation → `200 STOP`. | **VERIFIED** |
| OTP Auth & RBAC (`guardian`, `operator`, `admin`) | Live HTTP (`:8000`) | `POST /auth/otp/request` + `/auth/otp/verify` issued role-scoped JWTs: `/guardian/alerts` `200`, `/operator/queue` `200`, `/admin/metrics` `200`, unauthenticated `/admin/metrics` `401`. | **VERIFIED** *(dev OTP code)* |
| WhatsApp webhook (`POST /webhooks/whatsapp`) | Live HTTP (`:8000`) | Valid HMAC-SHA256 payload → `200`; invalid signature → `401`. | **VERIFIED** *(local webhook ingestion)* |
| Database persistence | Live SQLite (`kavach_dev.db`) | 12 tables created; `operator_queue` (`69` rows) and `operator_reviews` (`1` row) persisted. Note: PostgreSQL 16 live server not tested locally on Windows. | **PARTIALLY VERIFIED** *(SQLite live; Postgres mocked/CI)* |
| Redis distributed state | Unit tests + dev fallback | Local Windows host has no running Redis 7 daemon; dev fallback + 60s backoff verified live (`23–31 ms` warm API latency); Redis rate-limit/replay/lock/fail-closed logic verified via unit tests. | **PARTIALLY VERIFIED** *(mocked/unit; live Redis in CI)* |
| Frontend live SSR routes (`:3000`) | Live HTTP (`next start`) | All 10 routes (`/en`, `/ta`, `/hi`, `/te`, `/ml`, `/en/check`, `/en/guardian`, `/en/operator`, `/en/admin`, `/en/demo`) returned HTTP `200`. | **VERIFIED** |

---

## Phase 3 — AI Evaluation Integrity Audit

### Reconciliation of All Evaluation Reports (Frozen Datasets Unmodified)

All numbers below come from exact script executions; **synthetic datasets are explicitly labelled synthetic**.

| Report / Run | Script | Provider | Dataset & Split | Cases | Accuracy | Precision | Recall | F1 | FPR | Notes / Discrepancy Explanation |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---|
| **Reproduced Today** (`latest.json`) | `eval/run_eval.py --strict` | `fake` (deterministic rules) | `eval/cases/` (`172` dev + `40` stress) | 212 | 98.58% (`100%` dev / `92.5%` stress) | 100.0% (actionable) | 100.0% (actionable) | 100.0% (actionable) | 0.0% | 3 stress misses (`ho_038..040`) returned `PAUSE` instead of `STOP`; `0` banned-word violations. |
| **Reproduced Today** (`heldout_v2_latest.json`) | `eval/run_unseen_eval.py` | `fake` (deterministic rules) | `eval/cases_heldout_v2/heldout_v2.yaml` *(frozen synthetic)* | 40 | **97.5%** (`39/40`) | **100.0%** | **95.0%** | **97.44%** | **0.0%** | p95 `5 ms`. Single miss: `V2_TE_03` (Telugu FN). |
| **Reproduced Today** (`adversarial_latest.json`) | `eval/run_unseen_eval.py` | `fake` (deterministic rules) | `eval/cases_adversarial/adversarial.yaml` *(frozen synthetic)* | 20 | **100.0%** (`20/20`) | **100.0%** | **100.0%** | **100.0%** | **0.0%** | p95 `20 ms`. Improved from historical `90%` / `20%` FPR (`ADV_11`, `ADV_14`) after Phase A awareness/negation fix. |
| Historical (`unseen_latest.json`) | `eval/run_unseen_eval.py` | `fake` | `eval/cases_unseen/unseen_eval.yaml` *(synthetic, pre-Phase-2)* | 50 | 78.0% | 85.19% | 76.67% | 80.70% | 20.0% | Historical pre-generalization snapshot; since analysed during rule tuning, this set is now treated as **dev data**, not held-out. |
| Historical (`three_way_heldout_v2.json`) | `eval/run_three_way_ablation.py` | `ollama:qwen2.5:3b` (CPU) | 10-case slice of `heldout_v2.yaml` | 10 | Rules `60%` / +LLM `60%` / LLM-only `50%` | `57.14%` / `57.14%` / `0%` | `80%` / `80%` / `0%` | — | `60%` / `60%` / `0%` | `24.1s` p95 with `0.0` recall gain → justified `KAVACH_LLM_SECOND_OPINION=false` default. |
| Historical (`v2_live_3way.json`, Dec 10) | `eval/run_v2_benchmark.py` | `ollama:qwen2.5:3b` (CPU) | 10-case English `v2` slice | 10 | Combined `100%` | `100%` | `100%` | `100%` | `0%` | `80%` JSON validity, `48.5s` mean latency; escalated 1 Aadhaar/PAN case (`v2_id_04`) from `NO_MONEY` → `PAUSE`. |
| **Human-Blind Evaluation** | `eval/run_unseen_eval.py` | — | `eval/cases_human_blind/human_blind.yaml` | 0 | **BLOCKED** | — | — | — | — | Dataset does not exist yet; must be collected by humans per `docs/HUMAN_BLIND_EVALUATION_PROTOCOL.md`. Never fabricated. |

### Open Error Analysis: `V2_TE_03` (Telugu False Negative)
- **Case ID:** `V2_TE_03` (`lang=te`, `category=money_no_symbol_te`, `is_risky=True`)
- **Text:** `హాస్పిటల్ అర్జెంట్! 6000 ఈ నంబర్‌కు వెంటనే పంపండి.` ("Hospital urgent! Send 6000 to this number immediately.")
- **Observed Verdict:** `NO_MONEY_OR_DATA_REQUEST`
- **Root Cause:** Bare amount `6000` (without `₹`/`Rs`) is separated from the Telugu transfer verb `పంపండి` by `ఈ నంబర్\u200cకు వెంటనే` (containing a Unicode ZWNJ `\u200c`), which breaks the current Telugu no-symbol transfer token window. Frozen dataset was left untouched.

---

## Phase 4 — Live Demonstration Readiness & Dataset Separation

- **Backend + Frontend live boot:** **VERIFIED** (`uvicorn` `:8000` + `next start` `:3000`, warm latency `23–31 ms`).
- **Provider mode transparency:** `GET /health` explicitly reports `llm_provider: "fake"` (deterministic rules + templates) alongside locally available Ollama models, and `KAVACH_LLM_SECOND_OPINION=false` by default so demos never stall on 30–48s CPU inference unless explicitly switched to `ollama`.
- **Demo vs. Frozen Evaluation Dataset Separation:** **VERIFIED** — programmatic comparison confirmed **0 overlaps** between `DEMO_ARTEFACTS` (`6` items in `apps/api/kavach/db/seed.py`) and both frozen evaluation suites (`eval/cases_heldout_v2/heldout_v2.yaml` and `eval/cases_adversarial/adversarial.yaml`).
- **Safety invariants preserved:** `0` banned-word violations across all 212 eval cases; `100.00%` test coverage on `kavach.verdict` (`engine.py`, `escalation.py`) and `kavach.safety.validator`.

---

## Remaining External / Owner Verification Steps (Not Run Locally)

1. **Docker 5-service smoke + Linux 5-language Tesseract OCR:** Push `feat/kavach-3-0-evolution` (once approved) to trigger GitHub Actions `docker-smoke` (or run `docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build` on a Docker host).
2. **Human-blind evaluation:** Collect 100+ genuine human-written messages into `eval/cases_human_blind/human_blind.yaml` per `docs/HUMAN_BLIND_EVALUATION_PROTOCOL.md` and run `eval/run_unseen_eval.py` once.
3. **Production credentials & external integrations:** Supply strong `POSTGRES_PASSWORD`, `KAVACH_JWT_SECRET`, `KAVACH_HASH_SALT`, `KAVACH_WHATSAPP_APP_SECRET`, `KAVACH_WHATSAPP_ACCESS_TOKEN`, and `KAVACH_OTP_SENDER_URL` in the target cloud environment.
