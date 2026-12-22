# KAVACH Initial Codebase Audit (`KAVACH_INITIAL_AUDIT.md`)

- **Audit Date:** 2026-12-18
- **Repository:** `D:\kavach` (`feat/kavach-3-0-evolution`)
- **Mode:** Pre-modification read-only inspection of the entire codebase.

---

## 1. Existing Architecture Overview

- **Backend (`apps/api/kavach/`):** Python 3.13 + FastAPI (`main.py`), deterministic rule-based detection (`extract/entities.py`, `rules/scam_rules.yaml`, `checks/`, `verdict/engine.py`), safety validator (`safety/validator.py`), multi-turn conversation analyser (`extract/conversation.py`), OCR adapter (`intake/ocr.py`: Tesseract + RapidOCR Latin fallback), optional Ollama/OpenAI-compat LLM wrapper (`llm/client.py`, default `fake`), Redis list worker (`worker.py`), SQLAlchemy ORM (`db/models.py`, Alembic `0001_initial_schema.py`), HTTP OTP delivery + RBAC (`auth/__init__.py`).
- **Frontend (`apps/web/`):** Next.js 15.5.29 App Router (59 statically pre-rendered pages across `ta`, `en`, `hi`, `te`, `ml`), React 19, Tailwind CSS, local self-hosted fonts (`next/font/local`), Vitest (`48` tests).
- **Threat Catalog & Synthetic Seed Tooling:** `data/threat_catalog/threats.yaml` (16 threats), `tools/dev_seed/` (304 synthetic `DEV_ONLY` rows), `tools/human_blind/` (strict `N>=200` / `>=3` labelers gate; real dataset not yet collected).

---

## 2. Feature-by-Feature Baseline Status

| Feature | Status | Evidence & Findings |
|---|---|---|
| Deterministic text scam detection | **PASS** | `kavach/extract/entities.py`, `rules/scam_rules.yaml`, `verdict/engine.py`; 223 backend tests passing. |
| Obfuscation normalization | **PASS** | `normalise_obfuscation()` collapses spaced letters (`K Y C`) and leetspeak (`FR33`, `L0AN`) while preserving URLs/UPIs. |
| Screenshot checking (English PNG) | **PASS** | `POST /check/screenshot`, `ScreenshotUploadCard.tsx`, bounded 64 KB chunk reader (`413`), OCR semaphore (`503`), fail-safe `PAUSE` on blank/unreadable images. |
| Screenshot checking (Indic PNG) | **BLOCKED** | Requires Linux Tesseract language packs (`tam/hin/tel/mal`); Tesseract binary not installed on Windows host. |
| Conversation / transcript checking | **PASS** | `POST /check/conversation` + `ConversationChecker.tsx` mounted on `/check`. |
| Senior-first simplified homepage | **FAIL** | `apps/web/app/[locale]/page.tsx` is a 388-line marketing/editorial landing page; users cannot paste and check a message directly on the home screen. |
| Accessible font-size controls (`A+`/`A-` persisted) | **MISSING** | `globals.css` sets default `18px`, `:focus-visible`, and `prefers-reduced-motion`, but no one-tap persistent font-size enlargement/reduction control exists. |
| Trusted-contact sharing ("Share with Family") | **MISSING** | No WhatsApp prefilled summary + confirmation + copy-summary workflow on verdict results. |
| Voice accessibility (TTS Listen) | **PARTIAL** | `TtsListenButton.tsx` calls `POST /tts/speak` and blocks `FakeSpeaker` junk bytes, but lacks browser-native `window.speechSynthesis` fallback. |
| Voice / audio scam detection (ASR) | **MISSING** | `transcribe_audio_bytes()` defaults to `provider="planned"`; audio tab is honestly disabled. |
| Cybercrime Help (1930 + `cybercrime.gov.in`) | **PARTIAL** | Slim top bar and `/help/paid` exist, but no dedicated plain-language Help card on the simplified home screen. |
| Plain-language Privacy Notice | **PARTIAL** | `apps/web/app/[locale]/privacy/page.tsx` is only a 4-bullet summary; does not document exact DB tables, `.kavach_media/` 24h TTL, external adapters, or hashing. |
| Multilingual UI (`en/ta/hi/te/ml`) | **PARTIAL** | 5 locale JSONs have 100% key parity (`48` Vitest tests), but non-English strings are `MACHINE-DRAFTED` (unreviewed by native speakers) and some inner labels remain English. |
| Detection quality (synthetic holdout) | **PARTIAL** | Synthetic `DEV_ONLY` HOLDOUT (`N=90`): `68.89%` SCAM recall, `15.56%` GENUINE FPR (`7/45` — 2 ordinary family money requests + 5 benign receipts/refunds/appointment reminders). Real-world accuracy is **BLOCKED** (no human-blind dataset). |
| Live WhatsApp Cloud API / SMS OTP / Postgres 16 / Redis 7 / Docker | **BLOCKED** | Local Windows host lacks Docker, live Postgres 16, live Redis 7, Meta Cloud API tokens, and SMS gateway credentials; mock/unit-verified only. |
| Lighthouse & axe automated accessibility audit | **MISSING** | Not yet executed against running build. |
| Real senior-citizen usability testing | **MISSING** | No usability test plan or sessions conducted yet. |

---

## 3. Existing Test Baseline (Before Phase 2 Modifications)
- **Backend (`apps/api`):** `223 passed, 3 skipped, 0 failed`; `ruff check .` = 0 errors; `mypy .` = 0 issues (`99` files).
- **Frontend (`apps/web`):** `48 passed, 0 failed` (`9` test files); `npx tsc --noEmit` = 0 errors.
- **Security Controls Verified:** Fail-closed prod secrets, SSRF single-DNS IP pinning + IPv4-mapped IPv6 blocking, bounded upload/OCR/webhook caps, HMAC-SHA256 webhook verification, server-side RBAC allowlist, per-phone/per-IP OTP rate limits, `Cache-Control: no-store` on `/auth/*`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`.
