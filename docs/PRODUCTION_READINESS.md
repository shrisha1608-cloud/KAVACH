# KAVACH 2.0 — Production Readiness Review

**Branch:** `feat/kavach-2-0-intelligence`  
**Status Taxonomy:** `VERIFIED` · `PARTIALLY VERIFIED` · `NOT VERIFIED` · `BLOCKED` · `PLANNED`

| Area | Control / Implementation | Status | Evidence / Blocker |
|---|---|---|---|
| **Environment Default** | `KAVACH_ENV` defaults to `production` (`config.py`); dev shortcuts (`DEV_OTP_CODE`, unsigned webhooks, simulator) disabled in prod | **VERIFIED** | `test_phase1_review_blockers.py::test_item4_*`, `test_security_hardening.py` |
| **Authentication & RBAC** | OTP + HS256 JWT + server-side phone allowlists (`KAVACH_ADMIN_PHONES`, `KAVACH_OPERATOR_PHONES`), 5-attempt brute-force lockout, JTI revocation | **VERIFIED** | `test_phase1_review_blockers.py::test_item3_*`, `test_security_hardening.py` |
| **Production OTP Delivery** | Fails closed (`503`) in production unless `KAVACH_OTP_SENDER_URL` is configured | **PARTIALLY VERIFIED** | Fail-closed tested locally; live SMS/WhatsApp OTP provider credentials **BLOCKED** |
| **WhatsApp Webhook Security** | HMAC-SHA256 signature (`verify_meta_signature`, fail-closed in prod), 5-min timestamp replay protection, Redis `SET NX` dedup, fast `200` + `BackgroundTasks`, IP rate-limit exemption | **PARTIALLY VERIFIED** | Verified via unit/integration tests; live Meta Cloud API credentials + approved guardian template **BLOCKED** |
| **File Upload & Screenshot Security** | `MAX_UPLOAD_BYTES`, extension allowlist, disguised-APK ZIP manifest detection (`PK\x03\x04` + `AndroidManifest.xml`), 24h TTL temp media purge in `lifespan` + `worker.py` | **VERIFIED** | `test_screenshot_endpoint.py`, `test_ocr_and_infra_verification.py`, `test_phase3_deployment_ocr_ssrf.py::test_item17_*` |
| **SSRF Protection** | `is_safe_public_url()` blocks loopback, RFC1918 private, link-local/metadata (`169.254.169.254`), `::1`, non-HTTP(S) schemes before HEAD unshorten / Safe Browsing | **VERIFIED** | `test_phase3_deployment_ocr_ssrf.py::test_item15_*` |
| **Database Persistence** | SQLAlchemy 2.0 (12 tables) + Alembic `0001_initial_schema` + `psycopg[binary]` driver; `/ready` fails loud (`503`) if Postgres missing in prod | **PARTIALLY VERIFIED** | Verified on SQLite + mocked prod `/ready`; live PostgreSQL 16 container **BLOCKED** locally (no Docker on Windows host; runs in CI `docker-smoke`) |
| **Redis Production State** | Rate limits, webhook dedup, OTP store, revoked JTIs in `state/redis_store.py`; in-memory fallback allowed ONLY when `KAVACH_ENV=development`; `/ready` fails loud (`503`) if Redis missing in prod | **PARTIALLY VERIFIED** | Verified with fake Redis (`92%` cov) + prod fail-loud test; live Redis 7 container runs in CI `docker-smoke` |
| **DPDP Privacy & Erasure** | E.164 phone normalisation before salted SHA-256 hashing; guardian sees `"Content not shared"` unless user sends `SHARE`; `DELETE MY DATA` purges households, alerts, queue, reviews, events, and DB rows | **VERIFIED** | `test_phase2_persistence_and_webhook.py::test_item10_*`, `test_item11_*`, `test_commands_guardian_webhook.py` |
| **Logging & Secrets Hygiene** | Structured JSON logs with `X-Request-ID`, redacted phone/UPI helpers, `.env` gitignored, zero secrets in repo | **VERIFIED** | `main.py`, `auth/__init__.py`, `.gitignore` |
| **Backup & Recovery Strategy** | Alembic versioned schema; Postgres `pg_dump` / managed point-in-time recovery + Redis AOF recommended for production deployment | **NOT VERIFIED** | No managed cloud deployment provisioned yet |
| **Voice Notes (ASR)** | `Transcriber` protocol + `faster-whisper` adapter; fails safe to `PAUSE` (`could_not_read:voice_notes_planned`) | **PLANNED** | Production ASR model/runtime not deployed |
