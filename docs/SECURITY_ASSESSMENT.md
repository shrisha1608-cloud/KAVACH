# Kavach — Security & Privacy Assessment (`docs/SECURITY_ASSESSMENT.md`)

**Assessment Date:** 2026-12-09  
**Scope:** API ingress, WhatsApp webhook verification, authentication/RBAC, media uploads, prompt-injection isolation, guardian consent & DPDP privacy controls.

---

## 1. Security Controls Implemented & Verified

| Control Area | Implementation | Verification |
| :--- | :--- | :--- |
| **HTTP Rate Limiting** | Sliding-window per-IP rate limiter (`RATE_LIMIT_REQUESTS` / `RATE_LIMIT_WINDOW_SECONDS`) in `kavach/main.py`, returning HTTP `429` + `Retry-After` | `test_security_headers_and_rate_limiting` |
| **Security Headers** | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy` on all responses | `test_security_headers_and_rate_limiting` |
| **Fail-Closed Webhook Signature** | `verify_meta_signature()` enforces HMAC-SHA256 via `hmac.compare_digest` and fails closed (`False`) in `KAVACH_ENV=production` when `WHATSAPP_APP_SECRET` is unset | `test_whatsapp_signature_fails_closed_in_production` |
| **Webhook Replay & Memory DoS** | `is_fresh_timestamp()` rejects webhooks older than `300s`; `OrderedDict` bounds dedup cache to `10,000` message IDs | `test_webhook_timestamp_replay_protection` |
| **Production Simulator Guard** | `POST /sim/message` and `/simulate/message` return HTTP `403` when `KAVACH_ENV=production` unless `KAVACH_ALLOW_SIMULATOR_IN_PROD=true` | `test_simulator_endpoint_blocked_in_production` |
| **OTP Brute-Force Lockout** | `verify_otp()` invalidates OTP and returns HTTP `429` after 5 failed attempts per phone hash | `test_otp_bruteforce_locks_out_after_five_failed_attempts` |
| **Upload Hardening** | `save_temp_media()` enforces `MAX_UPLOAD_BYTES` (16 MB), extension allowlist, path-traversal rejection, 24h TTL purge, and magic-byte detection rejecting disguised `.apk` renamed to `.pdf`/`.png` | `test_upload_rejects_disguised_apk_and_path_traversal` |
| **Prompt Injection Isolation** | `wrap_untrusted_input()` neutralises delimiter breakouts; rules ALWAYS decide verdicts; Layer-1 `safety/validator.py` (100% coverage) + Layer-2 `safety/judge.py` fall back to deterministic templates | `test_wrap_untrusted_input_neutralises_delimiter_breakout`, `test_layer2_judge_violation_forces_deterministic_template_fallback` |
| **Guardian Privacy & Consent** | STOP/PAID-only alerts; private message content never returned unless user sends `SHARE`; cross-household `403`; DPDP `DELETE MY DATA`; consent history (`GET /guardian/consent-history`) | `test_guardian_consent_history_and_alert_acknowledgement`, `test_commands_guardian_webhook.py` |
| **Startup Production Guards** | `validate_startup_config()` rejects missing `KAVACH_JWT_SECRET`, missing `KAVACH_HASH_SALT`, wildcard `*` CORS, or `localhost` CORS in `production` | `kavach/config.py` |

---

## 2. Known Remaining Security Risks (Pre-Public-Deployment Backlog)
1. **In-Process Rate Limiter & Dedup Store:** Currently stored in process memory; multi-worker production deployments must back rate-limit buckets, revoked JTIs, OTPs, and webhook dedup keys with Redis (`KAVACH_REDIS_URL`).
2. **Database Persistence of Runtime State:** `db/models.py` defines Postgres tables, while runtime endpoints still default to in-memory `GuardianStore` / `InMemoryEventLog` for zero-config local execution. Production deployment requires migrating runtime routes to SQLAlchemy sessions + Alembic migrations.
3. **Live SMS/WhatsApp OTP Delivery:** Development mode logs `DEV_OTP_CODE` to stdout; production requires wiring a real SMS/WhatsApp OTP provider and disabling `DEV_OTP_CODE`.
4. **TLS Termination & WAF:** Must be deployed behind HTTPS (reverse proxy / load balancer) with request body size caps at the ingress layer.
