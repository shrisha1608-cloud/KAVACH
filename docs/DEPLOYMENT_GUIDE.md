# KAVACH — Production Deployment Guide (`docs/DEPLOYMENT_GUIDE.md`)

**Deployment Status:** `IMPLEMENTED` and `LOCAL-VERIFIED`. **NOT YET DEPLOYED TO PUBLIC CLOUD.**

---

## 1. Architecture & Components
- **Backend API (`apps/api/Dockerfile`):** FastAPI + Uvicorn (`python:3.12-slim`, non-root `kavach` user, `/health` Docker healthcheck, `/ready` readiness probe, `X-Request-ID` tracing, rate-limiting middleware, security headers).
- **Frontend (`apps/web/Dockerfile`):** Next.js 15 App Router (`node:22-alpine`, 59 prerendered static pages across 5 locales). Uses `apps/web/lib/api.ts:getApiBaseUrl()` so production builds never fall back to `127.0.0.1:8000`.
- **Stateful Backing Services (`docker-compose.yml`):** PostgreSQL 16, Redis 7, S3/MinIO object storage with 24-hour lifecycle expiry.
- **LLM & Optional Speech Hosts:** GPU VM (T4/L4) running Ollama or vLLM (`KAVACH_OPENAI_BASE_URL`) + optional AI4Bharat IndicF5 TTS microservice (`KAVACH_INDICF5_URL`).

---

## 2. Production Environment Setup
1. Copy `.env.production.example` to `.env` on your server (never commit `.env`):
   - Generate strong 64-char random values for `KAVACH_JWT_SECRET` and `KAVACH_HASH_SALT`.
   - Set `KAVACH_ENV=production`.
   - Set `KAVACH_CORS_ORIGINS=https://your-domain.org` (startup fails closed on `*` or `localhost`).
   - Set `KAVACH_ALLOW_SIMULATOR_IN_PROD=false` (`/sim/message` returns HTTP `403` in production).
   - Set `KAVACH_WHATSAPP_APP_SECRET` (webhook fails closed with HTTP `401` if unset in production).
   - Set `NEXT_PUBLIC_API_BASE_URL=https://api.your-domain.org` at frontend build time.

---

## 3. Build, Migrate & Run Commands
```bash
# 1. Build backend & frontend containers
docker compose build api web

# 2. Run database migrations (once Alembic migration scripts are generated against Postgres)
alembic upgrade head

# 3. Verify health & readiness probes
curl -f https://api.your-domain.org/health
curl -f https://api.your-domain.org/ready
```

---

## 4. Operational Readiness Checklist (Owner Actions Required Before Public Launch)
- [ ] Provision HTTPS reverse proxy (Nginx / Caddy / Cloud Load Balancer) with TLS 1.3 and request-size limits (16 MB).
- [ ] Configure S3 bucket 24-hour object expiration rule for `kavach-prod-temp-media`.
- [ ] Back rate-limiting, OTP store, revoked JWTs, and webhook deduplication with Redis (`docs/BACKLOG.md`).
- [ ] Wire runtime routes (`GuardianStore`, `EventLog`) to PostgreSQL sessions (`kavach/db/models.py`).
- [ ] Provision GPU VM (T4/L4) for interactive `<2s` LLM inference; until then, set `KAVACH_LLM_PROVIDER=fake` or accept CPU latency with SSE staged fallback.
