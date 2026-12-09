# KAVACH — Phase 1 Architecture Audit & Prioritised Implementation Plan

**Repository:** `D:\kavach`  
**Baseline Commit:** `d6bbd24` (`main`)  
**Audit Date:** 2026-12-09  
**Scope:** End-to-end read-only architecture, security, detection, evidence, LLM reliability, multilingual, observability, and evaluation audit prior to production-readiness hardening.

---

## 1. Current Architecture Map

```
WhatsApp Cloud API / Web Simulator / /check UI
        │
        ▼
[1] HTTP Ingress (`apps/api/kavach/main.py`)
    ├── CORS Middleware (CORS_ORIGINS)
    ├── Auth & RBAC (`auth/__init__.py`: HS256 JWT, Dev OTP, salted SHA-256)
    ├── WhatsApp Webhook (`channels/whatsapp.py`: GET challenge, HMAC-SHA256, dedup)
    └── Simulator / Check API (`POST /sim/message`, `POST /simulate/message`)
        │
        ▼
[2] Intake & Language (`intake/`)
    ├── Command Parser (`commands/parser.py`: HELP, LANG, GUARDIAN, ALERTS, SHARE, PAID, DELETE MY DATA, STOP)
    ├── Media & OCR/ASR (`intake/media.py` 24h TTL, `intake/ocr.py` low-confidence <0.45 guard)
    └── Normaliser & Script Detector (`intake/normalise.py`, `intake/language.py`: ta/en/hi/te/ml + Tanglish/Hinglish)
        │
        ▼
[3] Deterministic Extraction (`extract/entities.py`)
    └── Regex/Unicode extractor: UPI (incl. homoglyphs), phone, URL/domain, APK (incl. .apk.pdf),
        5-lang amounts, claimed regulators, promised returns, pressure phrases, money_credential_intent
        │
        ▼
[4] Parallel Deterministic Checks (`checks/runner.py`, 2.0s per-check timeout)
    ├── `checks/upi.py` (VPA format, SEBI `@valid` rule, homoglyph spoofing, SEBI deep link)
    ├── `checks/url.py` (shortener unshortening, punycode `xn--`, protected brand impersonation)
    ├── `checks/domain_age.py` (RDAP lookup adapter, <30d flag)
    ├── `checks/safe_browsing.py` (URL Threat Check / Web Risk adapter)
    └── `checks/scam_rules.py` (`rules/scam_rules.yaml`: 5 core rules across 5 languages)
        │
        ▼
[5] Pure Deterministic Verdict Engine (`verdict/engine.py`, 100% test coverage)
    └── `decide_verdict()` → STOP | PAUSE | PROCEED_AFTER_NAMED_CHECK | NO_MONEY_OR_DATA_REQUEST | CANNOT_READ_INPUT
        (Rules ALWAYS decide; money/credential intent without full verification defaults to PAUSE)
        │
        ▼
[6] Explanation & Two-Layer Safety Gate (`explain/`, `safety/`, `llm/`)
    ├── `explain/explainer.py` + `explain/templates.py` (5 languages, `needs_native_review` tracked)
    ├── `safety/validator.py` (100% coverage: 5-lang banned words, verdict/URL/number/length grounding, template fallback)
    └── `safety/judge.py` (optional Layer-2 LLM judge — currently hardcoded `provider="fake"` in `simulator.py:167`)
        │
        ▼
[7] Family Escalation, Emergency Recovery & Telemetry (`guardian/`, `recover/`, `events/`)
    ├── `guardian/store.py` (STOP/PAID-only alerts, per-incident `content_shared`, cross-household 403, DPDP erasure)
    ├── `recover/pack.py` (1930 script, bank steps, NCRP draft, mandatory "A freeze is not guaranteed")
    └── `events/log.py` (`InMemoryEventLog`, redacted entities)
        │
        ▼
[8] Next.js 15 Frontend (`apps/web/`, 59 prerendered static pages across 5 locales)
    └── `/`, `/check`, `/how-it-works`, `/guardian`, `/help/paid`, `/demo`, `/operator`, `/admin`, `/consent`, `/privacy`
```

---

## 2. Concrete Weaknesses Identified (Baseline `d6bbd24`)

### 2.1 Reliability & Failure-Handling Gaps
1. **Unwired LLM Explainer & Judge Fallback (`explain/explainer.py:9-18`, `channels/simulator.py:166-169`):**
   - `produce_reply()` always defaults to `FakeExplainer()` even when `KAVACH_LLM_PROVIDER` is set to `ollama` or `openai_compat`.
   - `run_safety_judge()` is hardcoded to `provider="fake"` at `simulator.py:167`, and if a real judge returned `violation=True`, `simulator.py` does not currently replace `validation.final_text` with the deterministic fallback template.
   - `llm/client.py` has no bounded retry (`max_retries=1`), no structured error classification (timeout vs malformed JSON vs HTTP error), and no `<untrusted_input>` prompt-isolation helper.
2. **Unbounded Exception Handling in Check Runner (`checks/runner.py:45-56`):**
   - `run_all_checks()` catches `FuturesTimeoutError` but does not catch unexpected runtime exceptions raised by individual check adapters (e.g., malformed URL or adapter crash), which would abort the entire check pipeline instead of degrading that check to `unavailable`.
3. **Single-Hop URL Unshortening (`checks/url.py:48-61`):**
   - Chained shorteners (e.g., `bit.ly` → `tinyurl.com` → `sbi-kyc-update.xyz`) only expand 1 hop; a 3-hop bounded resolver loop with cycle detection is needed.
4. **In-Memory State Volatility (`guardian/store.py`, `events/log.py`, `auth/__init__.py`, `channels/whatsapp.py`):**
   - Runtime endpoints use in-memory stores (`DEFAULT_GUARDIAN_STORE`, `DEFAULT_EVENT_LOG`, `_OTP_STORE`, `_REVOKED_JTIS`, `_SEEN_MESSAGE_IDS`). `db/models.py` defines 11 Postgres-compatible tables, but full DB migration of all runtime routes is a tracked backlog item; meanwhile, in-memory sets (`_SEEN_MESSAGE_IDS`, `operator_queue`) have no size cap, risking unbounded memory growth under sustained load.

### 2.2 Security Gaps
1. **Rate Limiting Defined but Not Enforced (`config.py:86-87`, `main.py`):**
   - `RATE_LIMIT_REQUESTS` (60) and `RATE_LIMIT_WINDOW_SECONDS` (60) are loaded in `config.py`, but no rate-limiting middleware is registered in `main.py`.
2. **Fail-Open WhatsApp Signature Verification in Production (`channels/whatsapp.py:21-25`):**
   - `if not secret: return True` allows unsigned POST requests to `/webhooks/whatsapp` even if `KAVACH_ENV=production` and `KAVACH_WHATSAPP_APP_SECRET` was accidentally omitted.
3. **Production Exposure of Simulator Endpoints (`main.py:143-153`):**
   - `POST /sim/message` and `POST /simulate/message` remain open even when `KAVACH_ENV=production` (no production guard or explicit opt-in flag).
4. **No Webhook Timestamp Replay Window (`channels/whatsapp.py:33-59`):**
   - Message-ID deduplication prevents exact replays within process lifetime, but stale webhook payloads (e.g., >5 minutes old) are not rejected, and `_SEEN_MESSAGE_IDS` grows without bound.
5. **Upload Content Validation (`intake/media.py:22-40`):**
   - `save_temp_media()` checks `MAX_UPLOAD_BYTES`, but does not enforce an extension allowlist, path-traversal sanitisation on `extension`, or magic-byte inspection (e.g., rejecting an `.apk` renamed to `.pdf` or `.png`).
6. **OTP Brute-Force Protection (`auth/__init__.py:115-125`):**
   - `verify_otp()` does not cap failed verification attempts per phone hash before invalidating the OTP.
7. **Missing Security Headers (`main.py`):**
   - Responses do not include baseline security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`).

### 2.3 Fraud Detection & Evidence Model Gaps
1. **Limited Modular Fraud Categories (`rules/scam_rules.yaml`):**
   - Only 5 rules exist (`guaranteed_returns`, `digital_arrest_impersonation`, `kyc_phishing`, `apk_or_screenshare`, `withdrawal_fee_or_collect_refund`).
   - Missing dedicated modular rules for:
     - **Fake customer support** (fake helpline/toll-free refund/cancellation scams)
     - **Government scheme/subsidy impersonation** (PM-KISAN / PM-Awas / Aadhaar subsidy registration scams)
     - **Payment-link fraud** (QR scan to "receive" money, fake courier/customs payment links)
     - **Job and internship scams** (YouTube/Telegram like-task prepaid scams, fake WFH/internship deposits)
     - **Suspicious payment requests** (friend/boss emergency impersonation asking urgent UPI transfer to unknown handle)
2. **Incomplete Evidence Provenance (`checks/base.py:11-16`):**
   - `CheckResult` records only `{name, status, source, evidence}`. It lacks standardized fields for `source_type`, `verified_at`, `verification_status` (`verified | not_verified | unavailable | conflicting | stale`), `availability`, `evidence_ref`, and `failure_reason`.
   - Pipeline output lacks explicit `missing_information` and `recommended_next_action` structured fields alongside `reply`.

### 2.4 Evaluation Limitations
1. **Templated In-Sample Saturation (`eval/cases/suite_150.yaml`, `eval/run_eval.py`):**
   - The baseline 172/172 (100%) score comes from synthetic templates written alongside the rules. It does not separate development cases from held-out cases and does not test hard false-positive scenarios (legitimate bank alerts, legitimate SEBI `@valid` handles, family reminders), OCR corruption, ASR noise, or ambiguous requests.
2. **Incomplete Metrics (`eval/run_eval.py:103-133`):**
   - Computes verdict accuracy and STOP precision/recall, but omits **F1 score**, **False Positive Rate (FPR)**, **False Negative Rate (FNR)**, **per-risk-category Precision/Recall/F1**, **split-wise (dev vs held-out) breakdown**, and **confidence/severity calibration**.

### 2.5 Multilingual Robustness Gaps
1. **Code-Mixing Coverage (`intake/language.py:16-23`):**
   - Handles Tanglish and Hinglish, but lacks Tenglish (Telugu-English) and Manglish (Malayalam-English) lexicons and common Indian SMS/WhatsApp abbreviations (`plz`, `urgnt`, `amt`, `ac`, `kyc`, `otp`, `trf`).
2. **Transliteration & Typo Resilience:**
   - OCR/ASR noise (e.g., `kyc exp1red`, `d1gital arr3st`, `up1 p1n`, `guarenteed`) can bypass strict regexes if not normalised in a read-only matching view.
3. **Formal Native-Speaker Review Workflow:**
   - Non-English strings carry `needs_native_review` flags, but there is no documented review/sign-off protocol (`docs/TRANSLATION_REVIEW_WORKFLOW.md`).

### 2.6 Observability & Performance Gaps
1. **No Live Operational Telemetry (`main.py:264-280`):**
   - `/admin/metrics` reports basic event counts and static synthetic timeseries, without live latency percentiles (`p50/p95/p99`), model failure counts, fallback frequency, verification failures, processing errors, media expiry count, or estimated cost.
2. **No Concurrent Load Test:**
   - Only sequential eval latency (`4.0/5.0 ms`) has been measured; no concurrent HTTP load test under realistic mixed workloads exists.

---

## 3. Prioritised Implementation Plan

| Priority | Phase | Scope | Acceptance Criteria |
| :---: | :---: | :--- | :--- |
| **P0** | **Phase 2 & 3** | Modular fraud detection (8 categories) + standardized `EvidenceItem` provenance + 3-hop URL unshortening + `missing_information` / `recommended_next_action` | Backward-compatible API; `verdict/engine.py` 100% coverage; new unit tests for all 8 categories & 5 evidence states |
| **P0** | **Phase 4 & 5** | Split `eval/cases/dev` vs `eval/cases/heldout_synthetic`, add adversarial/FP/FN/OCR/ASR/code-mixed/legitimate cases, add P/R/F1/FPR/FNR/calibration metrics, Tenglish/Manglish + typo-resilient matching, `docs/TRANSLATION_REVIEW_WORKFLOW.md` | Honest, non-inflated split metrics; zero banned words; no expected labels altered to game accuracy |
| **P0** | **Phase 6** | Harden `llm/client.py` (retry=1, structured errors, `<untrusted_input>`), wire `explain/explainer.py` + `safety/judge.py` fallback, benchmark local Ollama models | Zero crashes on LLM timeout/malformed JSON; deterministic fallback verified by tests |
| **P0** | **Phase 7 & 8** | Rate-limiting middleware, security headers, fail-closed prod webhook & `/sim` guard, webhook timestamp replay + bounded dedup, upload magic-byte validation, OTP attempt cap, consent history & alert acknowledgement | Dedicated `test_security_hardening.py` + `docs/SECURITY_ASSESSMENT.md` |
| **P1** | **Phase 9** | `kavach/observability/metrics.py` wired into `/admin/metrics` + `tools/load_test.py` concurrent benchmark | Real measured p50/p95/p99, error rate, throughput in `docs/PERFORMANCE_REPORT.md` |
| **P1** | **Phase 10** | Frontend `/check` & `/guardian` alignment with upgraded evidence states, loading/error polish, Vitest + `next build` | All 59 pages build cleanly; all Vitest tests pass; zero banned words |
| **P0** | **Phase 11** | Full validation suite (`ruff`, `mypy`, `pytest --cov=100%`, `eval/run_eval.py`, `vitest`, `next build`), update `docs/BACKLOG.md`, write `FINAL_HARDENING_REPORT.md` | All gates green; honest baseline vs hardened comparison |
