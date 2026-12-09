# Kavach — Responsible AI & Safety (`submission/RESPONSIBLE_AI.md`)

1. **Zero False Reassurance ("Never Say Safe"):**
   - Banned words (`safe`, `genuine`, `legit`, `legitimate`, `100%`, `பாதுகாப்பானது`, `உண்மையானது`, `सुरक्षित`, `असली है`, `సురక్షితం`, `నిజమైనది`, `സുരക്ഷിതം`, `യഥാർത്ഥമാണ്`) are blocked across `safety/validator.py` (100% coverage), `llm/intelligence.py`, frontend `lib/banned-words.ts`, Vitest, pytest, and CI (`eval/run_eval.py --strict`).
   - Phrase-aware allowlist preserves *"A freeze is not guaranteed"* and its 4 Indic translations.
   - Green is **never** used as a verdict colour.
2. **Independent Verification & Source Distinction:**
   - Every UI finding clearly distinguishes **Model Inference**, **Deterministic Finding**, **Verified External**, and **Unverified** information.
   - Unverified LLM claims can never become verified external evidence and can never override deterministic safety rules.
   - Every LLM-cited `evidence_span` is verified verbatim against the raw input text; fabricated spans are rejected (`span_found: false`).
   - Zero scraping of government/regulator portals; all sources declared in `rules/registry_access.yaml`.
3. **Consent-First Anti-Surveillance Privacy (DPDP-Aligned):**
   - Guardians are alerted **only on `STOP`** (or `PAID`) and **only when `alerts_enabled = True`**.
   - Default alerts omit screenshots and message text (`content_shared = False`). Cross-household guardian access returns `403`.
   - Consent transitions (`GUARDIAN_ADD`, `GUARDIAN_REMOVE`, `ALERTS_ON/OFF`, `SHARE`, `DELETE_MY_DATA`) are logged in `GET /guardian/consent-history`.
   - Phone numbers and UPI IDs are stored as salted SHA-256 hashes with redacted display forms; media auto-deletes after 24 hours; disguised `.apk` uploads are rejected by magic bytes.
4. **Security & Adversarial Resistance (`test_redteam.py`, `test_security_hardening.py`):**
   - `<untrusted_input>` delimiter isolation neutralises prompt-injection breakouts; live interactive **"TRY TO BREAK KAVACH"** playground tests 8 adversarial scenarios against the real FastAPI backend.
   - HTTP rate limiting (`429`), security headers, fail-closed production WhatsApp HMAC signature, `300s` replay window, OTP 5-attempt lockout, and production `/sim` guard (`403`).
5. **Honest Limitations & Human Oversight:**
   - All evaluation datasets are synthetic or public-advisory-derived (pilot not yet run).
   - Non-English strings carry `needs_native_review: true` pending human review (`docs/TRANSLATION_REVIEW_WORKFLOW.md`).
