# Kavach — Structure Map & Reuse Plan (Step 1)

> **Product:** *Kavach — a WhatsApp-first pause button for household money decisions.*
> **Reference inspected (read-only):** `D:\PRAGYAF\work` (never modified).
> **Target repository:** `D:\PRAGYAF\kavach` (`kavach` package, `KAVACH_` env prefix, `kavach` logs/Docker image; zero references to the old project in Kavach code).

---

## 1. Existing Reference Project Engineering Profile

| Dimension | Observed Convention in Reference Project (`D:\PRAGYAF\work`) | Planned Convention for **Kavach** (`D:\PRAGYAF\kavach`) |
| --- | --- | --- |
| **Top-level layout** | Flat Python packages at repo root (`backend/`, `rag/`, `reasoning/`, `llm/`, `eval/`, `tests/`, `docs/`, `tools/`) + `frontend/` SPA | Clean `kavach/` Python package (`kavach/config.py`, `kavach/api/`, `kavach/channels/`, `kavach/intake/`, `kavach/providers/`, `kavach/extract/`, `kavach/checks/`, `kavach/verdict/`, `kavach/explain/`, `kavach/safety_validator/`, `kavach/reply_templates/`, `kavach/guardian/`, `kavach/recover/`, `kavach/events/`, `kavach/guardian_panel/`) + top-level `rules/`, `eval/`, `tests/`, `docs/` |
| **Language & Runtime** | Python 3.12 (CI) / 3.13 (local & Docker `python:3.13-slim`) | Python 3.11+ (CI on 3.12, Docker `python:3.12-slim`) |
| **Web Framework** | FastAPI `0.141.1` + Uvicorn `0.52.4` + Pydantic models | FastAPI + Uvicorn + Pydantic v2 typed models |
| **Package Manager** | `pip` + `requirements.txt` / `requirements-dev.txt` (frontend: `npm` + `package-lock.json`) | `pip` + `requirements.txt` & `requirements-dev.txt` (matching reference simplicity; `Makefile` targets `setup`, `lint`, `test`, `eval`, `run`) |
| **Lint / Format / Type** | `ruff==0.9.10` (`ruff check ...`); no `mypy` or `black` configured | `ruff` (lint + format check) + typed Pydantic/dataclass interfaces throughout |
| **Test Setup** | `pytest==8.3.5` + `httpx==0.28.1`, `pytest.ini` (`testpaths = tests`, `pythonpath = .`), fully offline mocked unit/API tests | `pytest` + `httpx` (`fastapi.testclient`), `pytest.ini`, 100% offline with mocked external APIs/providers |
| **CI** | `.github/workflows/ci.yml` (`actions/checkout@v7`, `setup-python@v7`, `ruff check`, `pytest -q`) | `.github/workflows/ci.yml` (`actions/checkout@v7`, `setup-python@v7`, runs `ruff check`, `pytest -q`, and `eval` harness on every push/PR) |
| **Docker / Compose** | Single-stage `Dockerfile` (`python:3.13-slim`, non-root user, `HEALTHCHECK`, `--workers 1`), `render.yaml`; **no `docker-compose.yml`** | `Dockerfile` (non-root `kavach` user, `HEALTHCHECK`) + `docker-compose.yml` (Kavach API + Postgres + Redis) |
| **Env & Config Handling** | Centralized `backend/config.py` using `python-dotenv` (`override=False`), typed `_get_bool` / `_get_int` / `_get_float` / `_get_csv` helpers, `validate_startup_config()`, `.env.example` with placeholders | Centralized `kavach/config.py` with `KAVACH_` prefix, same typed env-loader helpers + startup validation + `.env.example` with placeholder values only |
| **Logging** | Structured JSON `StreamHandler` in `configure_logging()` (`{"time", "level", "logger", "message"}`) | Same structured JSON logger under `"kavach"` namespace |
| **LLM / Provider Wrapping** | `llm/qwen.py` with provider switch (`ollama` vs `openai_compat`), `BoundedSemaphore` concurrency cap, timeout, and typed `UpstreamLLMError` | Model-independent `kavach/providers/` interfaces (`transcribe()`, `extract()`, `classify()`, `explain()`, `speak()`) with config-selected stub adapters (no model locked in) |

---

## 2. Module-by-Module Disposition Table

| Reference Module | Disposition | Reason / How Kavach Handles It |
| --- | :---: | --- |
| `backend/config.py` | **REUSE AS PATTERN** | Adopt typed env getters (`_get_bool`, `_get_int`, `_get_float`, `_get_csv`), `.env` loading (`override=False`), structured JSON logging, and `validate_startup_config()` under `KAVACH_` prefix in `kavach/config.py`. |
| `backend/main.py` | **ADAPT** | Reuse FastAPI lifespan, `/health`, proxy-aware rate limiting, CORS guard, and neutral public error helper; replace all RAG endpoints with WhatsApp webhook, check pipeline, guardian consent/panel, and recover endpoints. |
| `backend/auth.py` | **ADAPT** | Reuse `scrypt`/token hygiene pattern only for lightweight guardian panel auth/session tokens where needed; drop general analyst registration flows. |
| `backend/metrics_store.py` | **DROP** | Replaced by Kavach's structured `events` module (full fraud-check audit schema with `household_id`, `age_band`, `user_action`, `guardian_alert_opened_at`, etc.). |
| `backend/document_registry.py` | **DROP** | Domain-specific to policy PDFs; Kavach uses `rules/registry_access.yaml` for fraud-check data sources instead. |
| `backend/seed_bootstrap.py` | **DROP** | Specific to FAISS seed-directory bootstrapping; not needed for Kavach. |
| `backend/upload_store.py` | **DROP** | Specific to PDF corpus indexing status; Kavach uses temporary 24h TTL media storage in `channels/whatsapp`. |
| `llm/qwen.py` | **ADAPT** | Reuse concurrency semaphore, timeout, and `UpstreamProviderError` pattern; generalize into model-independent `kavach/providers/` interfaces (`transcribe`, `extract`, `classify`, `explain`, `speak`) with config-selected stub adapters. |
| `reasoning/pragya_engine.py` | **ADAPT (PATTERN ONLY)** | Reuse the core safety philosophy (*deterministic server-side rules decide; LLM only explains verified evidence; graceful template fallback*), rewritten cleanly as `extract -> checks -> verdict -> explain -> safety_validator -> reply_templates`. |
| `rag/evidence_validator.py` | **REUSE AS PATTERN** | Reuse the post-generation deterministic verification mindset for `kavach/safety_validator/` (rejecting `"safe"`, uncited checks, verdict contradictions, or ungrounded facts, with fixed-template fallback). |
| `rag/language_utils.py` | **ADAPT** | Reuse Unicode script detection pattern (`en` + `ta` Tamil `U+0B80–0BFF` for v1) inside `kavach/intake/`. |
| `rag/text_quality.py` | **DROP** | Specific to PDF garble/heading filtering for RAG sentence packaging. |
| `rag/pdf_loader.py` & `rag/loader.py` | **DROP** | Policy PDF extraction / `+29` font-shift decoding is not needed for Kavach v1 (WhatsApp screenshots, voice notes, links, QR, APK filenames). |
| `rag/pdf_chunker.py` & `rag/chunker.py` | **DROP** | Policy document chunking is not part of Kavach. |
| `rag/embedding_model.py` & `rag/embeddings.py` | **DROP** | No vector embeddings or semantic corpus search in Kavach v1. |
| `rag/pdf_vector_store.py` & `rag/vector_store.py` | **DROP** | No FAISS vector store in Kavach. |
| `rag/pdf_retriever.py` & `rag/retriever.py` | **DROP** | No document RAG retrieval in Kavach. |
| `frontend/` (React/Vite SPA) | **DROP** | Kavach is WhatsApp-first; only a minimal HTML/JSON `guardian_panel` endpoint is needed in v1 (no React SPA). |
| `eval/` harnesses | **REUSE AS PATTERN** | Reuse clean offline CLI evaluation structure for `eval/run_eval.py` over labelled `eval/cases/*.yaml` (STOP precision/recall, rules-only share, p95 latency, cost per check). |
| `tests/` & `pytest.ini` | **REUSE AS PATTERN** | Reuse offline mocked `pytest` conventions and `pytest.ini` structure. |
| `.github/workflows/ci.yml` | **REUSE AS PATTERN** | Reuse `@v7` actions (`checkout`, `setup-python`), `ruff check`, `pytest`, and add `eval` step; drop frontend Node build job. |
| `Dockerfile` & `.gitignore` | **REUSE AS PATTERN** | Reuse slim Python non-root container + `HEALTHCHECK` + strict `.gitignore` (protecting `.env`, temp media, local DBs), branded for `kavach`. |
| `tools/` (`rollback_index.py`, `record_demo_answers.py`, etc.) | **DROP** | Specific to FAISS index generations and RAG demos. |

---

## 3. New Capabilities Kavach Needs (Not Present in Reference Project)

1. **WhatsApp Cloud API Channel (`kavach/channels/whatsapp`):** Webhook verification (`GET /webhooks/whatsapp`), signed payload receipt (`POST /webhooks/whatsapp`), outbound message sender (test-number mode), and temporary media storage with strict **24-hour TTL expiry**.
2. **Multi-Artefact Intake (`kavach/intake`):** Normalises text, screenshot/image, voice note, URL/link, QR payload, and APK filename into a single typed `IntakeArtefact` model with Tamil/English language detection.
3. **Model-Independent Provider Layer (`kavach/providers`):** Abstract interfaces `transcribe()`, `extract()`, `classify()`, `explain()`, `speak()` with config-selected stub adapters (`KAVACH_PROVIDER_*`); no model locked in (Gemma 4, Sarvam, Qwen, Phi are only benchmark candidates).
4. **Fraud Entity Extractor (`kavach/extract`):** Extracts UPI IDs, phone numbers, URLs/domains, APK names, claimed organisation/regulator, promised returns, deadline/pressure wording, and boolean `money_credential_intent`.
5. **Deterministic Checks & Registry Access Declarations (`kavach/checks`, `rules/scam_rules.yaml`, `rules/registry_access.yaml`):**
   - Uniform `CheckResult {name, status: passed|failed|unavailable, source, evidence}`.
   - Initial checks: UPI handle pattern + SEBI `@valid` rule, URL unshortening, domain age, Safe Browsing, and declarative scam-script rules (`rules/scam_rules.yaml`).
   - Zero scraping; every registry declared in `rules/registry_access.yaml` as `api | official_list | deep_link_only | none` (with **SEBI Check** explicitly `deep_link_only` / status `UNKNOWN` until verified).
6. **Deterministic Verdict Engine (`kavach/verdict`):** Rules decide, never the LLM. Five verdicts (`STOP`, `PAUSE`, `PROCEED_AFTER_NAMED_CHECK`, `NO_MONEY_OR_DATA_REQUEST`, `CANNOT_VERIFY_INPUT`). Default rule: any `money_credential_intent=True` without full verification → `PAUSE`. Hard ban on the word `"safe"`.
7. **Grounded Explanation + Post-Generation Safety Validator (`kavach/explain`, `kavach/safety_validator`, `kavach/reply_templates`):**
   - `explain` renders Tamil or English replies strictly from the evidence record.
   - `safety_validator` rejects any output containing `"safe"` (case-insensitive / Tamil equivalents), citing an unrun check, contradicting the verdict, or introducing facts outside the evidence record — falling back deterministically to `reply_templates` (`Verdict: X / I checked: … / I could not check: … / What to do now: …` in English & Tamil).
8. **Consent-Gated Family Guardian (`kavach/guardian`):** Alerts guardian **only on `STOP`** and **only with explicit user consent**. Default payload contains **only** verdict level, risk category, timestamp, and action taken; artefact content is shared per incident only on explicit user opt-in. Zero activity feed, location, contacts, or message history access.
9. **Thin Recovery Action Pack (`kavach/recover`):** Static/templated 1930 call script, bank fraud line list, pre-filled NCRP draft, "next 15 minutes" checklist, and mandatory line *"A freeze is not guaranteed."* (no workflow state, tracking, bank integration, or automated filing).
10. **Structured Event Logging (`kavach/events`):** Typed event schema (`household_id`, `age_band`, `guardian_relationship`, `timestamp`, `artefact_type`, `input_language`, `money_credential_intent`, `entities`, `checks`, `verdict`, `advice_text`, `response_time_ms`, `user_action`, `guardian_alert_opened_at`, `content_shared`, `notes`) with Postgres-ready store interface + in-memory/SQLite stub for tests.
11. **Minimal Guardian Panel (`kavach/guardian_panel`):** Plain server-rendered HTML + JSON endpoints for linked guardians to view STOP alerts and consent status.
12. **Postgres + Redis Queue Infrastructure (`docker-compose.yml`):** Async job queue boundary for WhatsApp media download/processing + persistent Postgres store for households, consent, and events.
13. **Synthetic Fraud Evaluation Harness (`eval/run_eval.py`, `eval/cases/*.yaml`):** Labelled synthetic & public-advisory cases (zero real personal data) reporting `STOP` precision/recall, share of verdicts decided by rules alone, p95 latency, and estimated cost per check — wired directly into CI.
