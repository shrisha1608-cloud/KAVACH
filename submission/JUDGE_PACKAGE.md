# KAVACH 2.0 — Judge Submission Package & 7-Minute Presentation

## 1. Project Abstract
**KAVACH** is a WhatsApp-first, multilingual financial-fraud pause button designed for Indian senior citizens (55+) and first-time digital payers across **5 languages** (`ta`, `en`, `hi`, `te`, `ml`). Users forward suspicious messages, screenshots, links, QR codes, or multi-turn chats before paying. KAVACH combines fail-safe OCR intake, deterministic entity and linguistic checks (SEBI `@valid` UPI handles, URL brand-boundary matching, SSRF-guarded link expansion/RDAP, coercive-contact and indirect-OTP detectors, and multi-turn contradiction analysis), a 100%-tested verdict engine and safety validator, consent-gated family guardian alerts, and a `1930` / NCRP emergency recovery pack.

## 2. Problem Statement
Senior citizens in India lose life savings to WhatsApp scams — fake SEBI trading groups, "digital arrest" video-call threats, electricity disconnection callbacks, and indirect OTP phishing — often in regional languages and code-mixed scripts. Existing caller-ID apps do not inspect WhatsApp screenshots or multi-turn persuasion, while unguarded LLM chatbots can be prompt-injected to falsely reassure users.

## 3. Proposed Solution & Technical Architecture
See [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md):
- **Fail-safe intake:** Real length-weighted Tesseract OCR confidence + Indic script-mismatch check (<30% Indic share → `PAUSE` + `could_not_read`, never `NO_MONEY_OR_DATA_REQUEST`).
- **Contextual multi-turn intelligence:** `/check/conversation` detects 3-stage social engineering (authority setup → urgency/secrecy → payment/OTP ask) and grounds contradictions (`authority_vs_personal_upi`, `authority_vs_secrecy`) in exact turn indices.
- **Rules-first AI safety:** Pure deterministic verdict engine + 2-layer safety validator (`100.00%` coverage). Gated LLM second opinion can only escalate (`>= 2` grounded spans) and is honestly kept **OFF by default on CPU** based on empirical 3-way benchmarking.
- **Senior-friendly UX:** WhatsApp replies capped at `<= 3` short lines + 1 action with emoji anchors (`🛑`/`⏸️`/`✅`), post-`STOP` `1/2/3` comprehension check (`2` → 1930 recovery pack, `3` → guardian alert), real screenshot upload (`POST /check/screenshot`), and OTP-authenticated Guardian/Operator/Admin portals.

## 4. Measured Evaluation Results (Explicitly Labeled by Split)
- **Human-Blind (`eval/cases_human_blind/human_blind.yaml`):** **BLOCKED / Pending** (owner-collected real-world dataset not yet supplied; never fabricated).
- **Frozen Synthetic Held-Out v2 (`eval/cases_heldout_v2/heldout_v2.yaml`, 40 cases, 8/lang, unmodified):** **95.0% accuracy** (`38/40`), **95.0% recall** (`19/20`), **95.0% precision** (`19/20`), **5.0% FPR** (`1/20`, reduced from 15.0% via general Category A fix), `2 ms` p95 latency.
- **Adversarial Robustness (`eval/cases_adversarial/adversarial.yaml`, 20 cases — zero-width Unicode, spaced OTP, leetspeak, Tanglish/Hinglish/Tenglish/Manglish):** **100.0% recall** (`10/10`), **90.0% accuracy** (`18/20`), **20.0% FPR** (`2/10`).
- **Dev Regression Sets (dev only):** `172/172` (`100.0%`) on `eval/cases/` and `50/50` (`100.0%`) on `eval/cases_dev/unseen_v1_now_dev.yaml`.
- **3-Way Gated LLM Benchmark (`ollama:qwen2.5:3b` CPU, 10-case slice):** `rules_only` (`17 ms` p95) vs `rules+gated_llm` (`24,077 ms` p95, CPU timeouts, `+0.0` recall gain) → `KAVACH_LLM_SECOND_OPINION=false` by default.

## 5. Limitations & Roadmap
- **Pending:** Human-blind real-world evaluation, native-speaker review (`ta`/`hi`/`te`/`ml`), live Meta WhatsApp + SMS OTP credentials, Linux Docker CI verification on push, GPU-accelerated LLM second-opinion re-benchmark, and production Indic voice ASR (`planned`).

---

## 6. Seven-Minute Presentation Structure

| Time | Segment | Key Talking Points & Live Proof |
|---|---|---|
| **0:00–0:50** | **1. Problem Introduction** | Why Indian seniors (55+) fall for WhatsApp screenshots, digital arrest video calls, and regional-language OTP scams — and why existing caller-ID tools and raw chatbots fail them. |
| **0:50–2:30** | **2. Live Product Demo** | (a) Upload a real scam PNG on `/ta/check` (`POST /check/screenshot` → OCR → `🛑 STOP`), (b) upload a blank/garbled image → fail-safe `⏸️ PAUSE (could_not_read)`, (c) show `STOP` `1/2/3` comprehension check (`2` → 1930 recovery pack), (d) OTP login on `/en/guardian` showing `"Content not shared"` default + 1-tap `Call` & `Report 1930`. |
| **2:30–3:45** | **3. System Architecture** | Fail-safe intake → entity/linguistic extraction → parallel deterministic checks (SEBI `@valid`, SSRF-guarded link/RDAP) → 100%-covered verdict engine & safety validator → Redis + PostgreSQL production state. |
| **3:45–4:55** | **4. AI & Contextual Intelligence** | Multi-turn conversation analyser (`/check/conversation`) catching SEBI-authority vs personal-UPI contradictions; gated escalate-only LLM design; honest 3-way CPU benchmark showing why we disabled CPU LLM by default rather than shipping 39s latency. |
| **4:55–5:50** | **5. Evaluation Evidence** | Strict split discipline (`dev` vs frozen `synthetic held-out v2` 95% accuracy / 5% FPR vs `adversarial` 100% recall vs `human blind: pending`), whole-project 88% coverage + 100% safety gate, 0 banned-word violations. |
| **5:50–6:30** | **6. Social Impact & Safety** | DPDP privacy-by-design (`DELETE MY DATA`, salted E.164 hashing, zero surveillance feeds), Grade-5 5-language replies, explicit `"freeze is not guaranteed"` honesty. |
| **6:30–7:00** | **7. Future Vision** | Human-blind field pilot with Indian households, native-speaker review, GPU-hosted Indic ASR for voice notes, and live Meta WhatsApp deployment. |
