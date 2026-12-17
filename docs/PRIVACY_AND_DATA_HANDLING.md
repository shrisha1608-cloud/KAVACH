# KAVACH 3.0 — Privacy & Data Handling Architecture

**Status:** `VERIFIED` (code & unit tests) · `PARTIALLY VERIFIED` (live cloud Postgres/Redis deployment pending)

## 1. Data Minimisation & Retention Policy
| Data Category | Storage & Transformation | Retention | Erasure (`DELETE MY DATA`) |
|---|---|---|---|
| **Phone Numbers** | Normalised to E.164 (`normalise_phone_e164`) and hashed with salted SHA-256 (`KAVACH_HASH_SALT`) before lookup/storage | Until user erasure | Purged across `households`, `protected_users`, `guardians` |
| **Uploaded Screenshots (`POST /check/screenshot`, WhatsApp)** | Stored temporarily in `MEDIA_DIR` after size cap (`MAX_UPLOAD_BYTES`), extension allowlist, and disguised-APK ZIP manifest check | **24 hours max** (`purge_expired_media()` runs on startup, hourly in `lifespan`, and in `worker.py`) | Expired automatically + user records erased |
| **Message Text & Entities** | Entities redacted (`tr***@okaxis`, `******1234`) in operator queue; raw message text hidden from guardians (`Content not shared`) unless user sends `SHARE <check_id>` | Per household check record | Purged across `guardian_alerts`, `operator_queue`, `operator_reviews`, `checks`, `entities`, `check_results` |
| **Application Logs** | Structured JSON logs record `X-Request-ID`, method, path, status, latency (`ms`) — **never** log raw message bodies, OTPs in production, or unredacted phone/UPI values | Ephemeral stdout | N/A (no raw message PII logged) |
| **Ephemeral Auth / Dedup State** | Redis (`KAVACH_REDIS_URL`) with strict TTLs (OTP: 300s; webhook dedup: 24h; revoked JTI: JWT TTL; rate-limit window: 60s) | Auto-expired by Redis TTL | N/A |

## 2. Consent & Guardian Privacy Guarantees
- Guardians **never** receive a live activity feed. They are notified ONLY on `STOP` or `PAID` events when `alerts_enabled=True`.
- Cross-household guardian access returns HTTP `403` (`VERIFIED`).
- `DELETE MY DATA` writes a single anonymised audit entry (`actor = phone_hash[:12]`, `action = DELETE_MY_DATA`) and removes all user rows across memory and SQLAlchemy tables (`VERIFIED` in `test_phase2_persistence_and_webhook.py::test_item11_*`).
