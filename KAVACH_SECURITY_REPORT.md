> **SUPERSEDED** by [`KAVACH_REPORT.md`](./KAVACH_REPORT.md) and [`KAVACH_TEST_RESULTS.md`](./KAVACH_TEST_RESULTS.md). Kept for historical record only.

# KAVACH Security & Privacy Report (`KAVACH_SECURITY_REPORT.md`)

- **Date:** 2026-12-18

## 1. Verified Security Controls (Code + Automated Tests)
- **Secrets management:** `docker-compose.yml` requires externally supplied `POSTGRES_PASSWORD`, `KAVACH_JWT_SECRET`, `KAVACH_HASH_SALT` (`:?` syntax); `config.py:validate_production_secret()` fails closed on missing, `<16`-char, or known-default secrets in production.
- **Authentication & RBAC:** Server-side phone allowlist (`resolve_role_for_phone`), HS256 JWT with `jti` revocation, real outbound HTTP OTP delivery (`_deliver_otp_http` via `httpx`, verified over real localhost TCP socket), per-phone & per-IP rate limiting (`429`), 5-attempt verify lockout (`429`), zero OTP logging in production, `Cache-Control: no-store` on `/auth/*`.
- **SSRF & DNS-rebinding protection:** `checks/network.py:resolve_safe_public_ip()` resolves DNS once, blocks loopback/private/link-local/IPv4-mapped IPv6 (`::ffff:127.0.0.1`, `::ffff:169.254.169.254`) and mixed public/private records, and pins the verified IP with `Host` + TLS `sni_hostname`.
- **Upload & OCR resource bounds:** Streaming 64 KB chunked upload reader (`_read_upload_bounded`, HTTP `413`), upfront `Content-Length` middleware guard, MIME/magic-byte validation (`400`), `_OCR_SEMAPHORE` concurrency limit (`503` when saturated).
- **Webhook & HTTP headers:** HMAC-SHA256 Meta signature verification, Redis `SET NX` idempotency with TTL, 256 KB body limit (`413`), bounded `"webhook:whatsapp"` rate limit (`429`), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy`.
- **Privacy implementation:** Protected-user phone numbers & UPI IDs stored as salted SHA-256 hashes / redacted masks; linked guardian `phone_e164` is encrypted at rest (`enc:v1:...` authenticated encryption) because outbound WhatsApp delivery requires the destination number; temporary screenshots in `.kavach_media/` and `GuardianAlert.private_content` expire automatically after 24h (`KAVACH_MEDIA_TTL_HOURS=24`, `KAVACH_PRIVATE_CONTENT_TTL_HOURS=24`); Guardian alerts show `"Content not shared"` until explicit `SHARE`; "Share with Family" excludes raw suspicious message text and requires explicit confirmation; zero API secrets exposed in frontend code. See `KAVACH_REPORT.md`.

## 2. Unverified / Remaining Security Items
- Live PostgreSQL 16, Redis 7, TLS reverse proxy, and Docker container boundaries are **BLOCKED / UNVERIFIED** locally on Windows (pending Linux CI `integration` + `docker-smoke`).
- Live production SMS OTP gateway and Meta WhatsApp Cloud API credentials are **BLOCKED / UNVERIFIED**.
- `.kavach_media/` uses local disk storage without encryption-at-rest (needs S3/object storage with SSE for multi-replica production).
