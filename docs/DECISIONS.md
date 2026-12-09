# Kavach — Engineering Decisions Log (`docs/DECISIONS.md`)

> Built on patterns proven in PRAGYA (centralized typed env config, structured JSON logging, Ollama HTTP client with `temperature=0` / `think=False` / concurrency caps, strict `<think>`-stripping JSON parser, deterministic safety-first validation, and offline mocked pytest + CI). Zero code or data was modified in the read-only reference repo.

## Autonomous Decisions Made During Build

1. **Frontend Framework Retained (Next.js 15.5 App Router + TypeScript + Tailwind + Vitest):** Because a tested, 5-locale statically prerendered Next.js 15.5 frontend (`37` passing Vitest tests, WCAG AA token-contrast tests, `< 120 kB` First Load JS) was already built in `D:\kavach\apps\web`, we extended it with `/demo`, `/guardian`, `/operator`, `/admin`, and `/help/paid` rather than rewriting in Vite.
2. **Offline-First Database Default:** SQLAlchemy 2.0 models in `apps/api/kavach/db/models.py` are Postgres-16 compatible (`docker-compose.yml` ships Postgres 16 + Redis + MinIO) while defaulting to SQLite + in-memory stores in local dev/pytest so `pytest` and `eval` run in `< 2 s` without requiring Docker.
3. **Zero-Banned-Word Source Naming:** Renamed user-facing check source from `"Google Safe Browsing"` to `"URL Threat Check (Web Risk)"` so the word `"safe"` can never leak into `I could not check:` replies.
4. **Prompt-Injection & Homoglyph Hardening:** Stripped trailing punctuation (`?!`) from extracted UPI handles so legitimate questions (`pay to shop@ybl?`) do not false-positive as malformed VPAs; added explicit Unicode/confusable homoglyph detection (`@vaIid`, `@va1id`, `@valid.fake`, Cyrillic `@vаlid`) for SEBI `@valid` spoofing.
5. **Scope Cuts Logged (per §15):**
   - TTS voice audio synthesis: kept as `FakeSpeaker` stub + UI voice-note pill (real IndicF5 TTS deferred to post-24h).
   - Vision LLM & live Tesseract binary: wrapped behind `intake/ocr.py` adapter with low-confidence guard (`< 0.45` → `CANNOT_READ_INPUT`); live Tesseract binary not required in CI.
   - Playwright browser E2E: covered by 24 FastAPI integration/red-team tests + 37 Vitest DOM/contrast/banned-word tests + Next.js SSG build across all 5 locales.
