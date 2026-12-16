# KAVACH 2.0 — Security Review

## 1. Threat Model & Implemented Defences

| Threat | Implemented Defence | File | Verification |
|---|---|---|---|
| **Privilege Escalation via OTP** | Caller-supplied `role` ignored; roles assigned strictly from `KAVACH_ADMIN_PHONES` / `KAVACH_OPERATOR_PHONES` SHA-256 allowlists; default `"guardian"` | `apps/api/kavach/auth/__init__.py` | `VERIFIED` (`test_phase1_review_blockers.py`) |
| **Cross-Household Guardian Snooping** | Guardian endpoints filter strictly by `actor["sub"]`; cross-household access returns HTTP `403`; message content hidden (`Content not shared`) until explicit `SHARE <check_id>` | `apps/api/kavach/guardian/store.py`, `main.py` | `VERIFIED` (`test_commands_guardian_webhook.py`) |
| **Prompt Injection via Text or Screenshot OCR** | Rules decide verdicts; LLM can only escalate with `>= 2` verbatim grounded spans; two-layer safety validator rejects banned reassurance words and verdict contradictions | `apps/api/kavach/verdict/engine.py`, `escalation.py`, `safety/validator.py` | `VERIFIED` (`test_phase3_gated_llm_and_injection.py`, `100%` cov) |
| **Malicious File Upload / Disguised APK** | Extension allowlist, size cap (`MAX_UPLOAD_BYTES`), ZIP/APK manifest inspection rejecting `.apk` renamed to `.png`/`.pdf`, automatic 24-hour TTL media purge | `apps/api/kavach/intake/media.py`, `main.py` | `VERIFIED` (`test_screenshot_endpoint.py`, `test_security_hardening.py`) |
| **SSRF via Shortened Links** | `is_safe_public_url()` resolves DNS and rejects private, loopback, link-local/cloud-metadata (`169.254.169.254`), and non-HTTP(S) targets before any outbound HEAD/POST | `apps/api/kavach/checks/network.py` | `VERIFIED` (`test_phase3_deployment_ocr_ssrf.py`) |
| **Webhook Spoofing & Replay** | Mandatory `X-Hub-Signature-256` HMAC verification (fail-closed in prod), 300s timestamp freshness window, Redis `SET NX` message-ID deduplication | `apps/api/kavach/channels/whatsapp.py`, `state/redis_store.py` | `VERIFIED` (`test_security_hardening.py`, `test_phase4_production_state.py`) |
| **PII & Financial Data Minimisation** | Phone numbers normalised to E.164 and salted SHA-256 hashed; entities redacted in operator queue; `DELETE MY DATA` erases all user records across memory and DB tables | `apps/api/kavach/auth/__init__.py`, `guardian/store.py`, `events/log.py` | `VERIFIED` (`test_phase2_persistence_and_webhook.py`) |

## 2. Residual Security Risks (Honest Disclosure)
- **Live Cloud Secrets:** Production deployment requires rotating `KAVACH_JWT_SECRET`, `KAVACH_HASH_SALT`, Meta WhatsApp tokens, and Postgres/Redis credentials via a secrets manager.
- **No TLS Termination in Container:** `uvicorn` serves plain HTTP on port `8000`; production must sit behind a TLS-terminating reverse proxy (Nginx/Caddy/Cloud LB).
- **DNS Rebinding Edge Case:** `is_safe_public_url()` resolves DNS before `httpx` connects; high-security production deployments should pair this with an egress firewall blocking RFC1918/link-local CIDRs at the network layer.
