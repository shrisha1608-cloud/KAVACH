# KAVACH — Final Production-Readiness Hardening Report

**Repository:** `D:\kavach` (`main`)  
**Baseline Commit:** `d6bbd24`  
**Hardening Date:** 2026-12-09  
**Host Hardware:** Intel Core i5-1334U (10C/12T), 15.65 GB RAM, Intel Iris Xe integrated GPU (CPU-only LLM host), Python 3.13.15

---

## 1. Honest Baseline vs Hardened Comparison

| Dimension | Baseline (`d6bbd24`) | Hardened (`main`) | Notes / Honesty Caveats |
| :--- | :---: | :---: | :--- |
| **Backend Tests (`pytest`)** | `24 passed` | **`40 passed`** | `+16` new regression tests (detection, provenance, LLM fallback, security) |
| **Critical Safety Coverage (`verdict/engine.py` + `safety/validator.py`)** | `100.00%` (111/111) | **`100.00%`** (119/119) | Zero assertions weakened; zero tests deleted |
| **Static Analysis (`ruff` / `mypy`)** | `0` / `0` (49 files) | **`0` / `0`** (51 files) | Includes `eval/` and `tools/` |
| **Frontend Tests (`vitest`)** | `37 passed` (4 files) | **`37 passed`** (4 files) | All 5-locale banned-word & WCAG AA contrast checks intact |
| **Frontend Production Build (`next build`)** | `59/59` static pages | **`59/59` static pages** | `/check` upgraded with 5-language toggle + evidence provenance view |
| **Modular Fraud Categories (`rules/scam_rules.yaml`)** | `5` rules | **`10` rules** (`enabled` toggleable) | Added fake customer support, govt impersonation, payment-link QR fraud, job/internship scams, suspicious payment requests (`severity: pause`) |
| **Evidence Provenance Model (`checks/base.py`)** | `{name, status, source, evidence}` | **Standardized `EvidenceItem`** | Records `source_identity`, `source_type`, `verified_at`, `verification_status` (`verified\|not_verified\|unavailable\|conflicting\|stale`), `source_availability`, `evidence_ref`, `failure_reason` |
| **Evaluation Suite (`eval/run_eval.py`)** | `172` dev-only cases (`100%`) | **`212` cases** (`172` dev + `40` `heldout_synthetic`) | Added P/R/F1/FPR/FNR, per-split, per-lang, per-category & calibration metrics |
| **Dev Split (`172` synthetic cases)** | `100.0%` acc, `100%` STOP R | **`100.0%` acc, `100.0%` STOP P/R/F1** | `0` banned-word violations; `100%` decided by rules |
| **Held-Out Synthetic Stress Split (`40` cases)** | Not measured | **`92.5%` acc, `100%` STOP P, `87.0%` STOP R, `93.0%` STOP F1** | **Honest finding:** `3` subtle paraphrased scams (`ho_038`–`ho_040`) did not hit a `STOP` regex and fell back safely to `PAUSE` (`100%` Actionable Risk `STOP+PAUSE` recall; expected labels NOT modified) |
| **Concurrent Load Test (`tools/load_test.py`)** | Not measured | **`200.9 req/s`**, `0%` errors, p50 `28.43ms`, p95 `38.50ms`, p99 `124.58ms` | `200` requests, `8` threads, 5-language mixed workload (`KAVACH_LLM_PROVIDER=fake`) |
| **Security Hardening** | Unwired rate limit; fail-open prod webhook; unguarded `/sim` | **Rate limit (`429`), security headers, fail-closed prod webhook, 300s replay window, APK magic-byte rejection, OTP 5-attempt cap, prod `/sim` `403`** | See `docs/SECURITY_ASSESSMENT.md` |

---

## 2. Key Bugs Caught & Fixed During Hardening
1. **`PAID` Command Hijacking Fraud Messages (`kavach/commands/parser.py`):** Previously `^PAID\b` matched any pasted message starting with `"Paid ..."` (e.g., `"Paid software internship confirmed! Pay security deposit ₹2,500..."`), routing it to the emergency recovery pack instead of fraud analysis. Tightened `_PAID_RE` so `PAID` only triggers on `PAID`, `PAID <amount>`, or `I ALREADY PAID ...`.
2. **Unwired Layer-2 Safety Judge & LLM Explainer (`kavach/channels/simulator.py`, `kavach/explain/explainer.py`):** `run_safety_judge()` was hardcoded to `provider="fake"` and did not override `final_reply` on `violation=True`. Wired `LLMExplainer` with `max_retries=1`, strict JSON schema validation, `<untrusted_input>` delimiter isolation, and deterministic template fallback on both Layer-1 and Layer-2 rejections.
3. **Check Adapter Exception Isolation (`kavach/checks/runner.py`):** Unexpected adapter crashes now degrade only that check to `status="unavailable"` (`source_availability="degraded"`) instead of aborting the pipeline.
4. **3-Hop URL Redirect Chain Support (`kavach/checks/url.py`):** Chained shorteners now expand up to `MAX_UNSHORTEN_HOPS = 3` with loop detection and safe `PAUSE` degradation if exceeded.

---

## 3. Deliverables Index
1. **Architecture Audit & Plan:** `docs/ARCHITECTURE_AUDIT.md`
2. **Modular Fraud Detection & Evidence Engine:** `apps/api/kavach/checks/{base,runner,url,scam_rules}.py`, `apps/api/rules/scam_rules.yaml`, `apps/api/kavach/verdict/engine.py`
3. **Expanded Evaluation Framework:** `eval/run_eval.py`, `eval/cases/heldout_synthetic.yaml`, `eval/reports/{latest.json,latest.md}`
4. **Multilingual Robustness & Review Protocol:** `apps/api/kavach/intake/language.py`, `docs/TRANSLATION_REVIEW_WORKFLOW.md`
5. **LLM & Fallback Reliability:** `apps/api/kavach/llm/client.py`, `apps/api/kavach/explain/explainer.py`, `apps/api/kavach/channels/simulator.py`
6. **Security & Guardian Hardening:** `apps/api/kavach/main.py`, `apps/api/kavach/channels/whatsapp.py`, `apps/api/kavach/intake/media.py`, `apps/api/kavach/auth/__init__.py`, `apps/api/kavach/guardian/store.py`, `docs/SECURITY_ASSESSMENT.md`
7. **Operational Telemetry & Load Testing:** `apps/api/kavach/observability/metrics.py`, `tools/load_test.py`, `docs/PERFORMANCE_REPORT.md`
8. **New Automated Tests:** `apps/api/tests/{test_detection_and_evidence,test_llm_reliability,test_security_hardening}.py`
9. **Frontend Alignment:** `apps/web/app/[locale]/check/page.tsx`
10. **Updated Production Backlog:** `docs/BACKLOG.md`

---

## 4. Honest Limitations & Non-Claims
- **Not Real-World Pilot Accuracy:** All 212 evaluation cases are synthetic or derived from public advisories. Real-world precision/recall requires the 30-household pilot (`docs/02-pilot-protocol.md`).
- **No Guaranteed Detection or Recovery:** KAVACH is a pause-and-verify first-responder; it never guarantees fraud detection, safety, or bank fund recovery.
- **Native-Speaker Sign-Off Pending:** Non-English strings (`ta`, `hi`, `te`, `ml`) remain flagged `needs_native_review: true`.
- **Single-Node In-Process State:** Multi-worker production deployment requires migrating rate limiting, OTPs, revoked JTIs, webhook dedup, and runtime stores to Redis + PostgreSQL (`docs/BACKLOG.md`).
- **PRAGYA Untouched:** `D:\PRAGYAF\work` was not modified, and `"PRAGYA"` does not appear in Kavach application code.
