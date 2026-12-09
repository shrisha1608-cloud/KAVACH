# Kavach — Production Backlog (`docs/BACKLOG.md`)

Items intentionally deferred past the local production-readiness hardening sprint (requires external cloud infrastructure, third-party approval, or human pilot operations):

1. **Redis-Backed Distributed State:** Migrate in-process rate-limit buckets, webhook dedup cache, OTP store, and revoked JWT JTIs from process memory to Redis (`KAVACH_REDIS_URL`) for multi-worker deployments.
2. **PostgreSQL Runtime Persistence:** Wire runtime routes (`GuardianStore`, `EventLog`, `operator_queue`) directly to the existing SQLAlchemy 2.0 Postgres models (`kavach/db/models.py`) with Alembic migrations and automated backups.
3. **Meta WhatsApp Business Cloud API Verification:** Register a production WhatsApp Business number, verify display name, configure HTTPS webhook + `KAVACH_WHATSAPP_APP_SECRET`, and wire live SMS/WhatsApp OTP delivery.
4. **GPU Cloud Deployment:** Provision a dedicated GPU VM (T4/L4) for interactive LLM phrasing (`qwen2.5:3b` / `gemma4:e4b` / `Sarvam-30B`), `IndicConformer` ASR, and `IndicF5` TTS behind HTTPS + WAF + 24h S3 lifecycle rules.
5. **Native-Speaker Linguistic Sign-Off:** Complete human native-speaker review of all `needs_native_review: true` strings in `ta`, `hi`, `te`, `ml` following `docs/TRANSLATION_REVIEW_WORKFLOW.md`.
6. **Live Family Pilot (30 Households):** Execute Wizard-of-Oz → Assisted → Automated rollout with real comprehension checks (`Reply 1/2/3`) per `docs/02-pilot-protocol.md` and collect non-synthetic real-world evaluation cases.
7. **SEBI Check Programmatic Access Verification:** Confirm with SEBI whether an official API exists; keep strictly `deep_link_only` (`https://siportal.sebi.gov.in/intermediary/sebi-check`) until verified.
8. **Commercial Model Licence Audit:** Confirm commercial licence terms directly from model cards for `Sarvam-30B`, `EmbeddingGemma`, and `Gemma 4` before commercial launch.
9. **LLM-Assisted Subtle Paraphrase Classification:** Add an optional bounded LLM scam-signal classifier (gated by deterministic verdict rules) to improve recall on subtle paraphrased scams like `ho_038`–`ho_040` without increasing false positives.
