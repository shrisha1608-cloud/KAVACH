# KAVACH Technical Audit & Implementation Report (`KAVACH_REPORT.md`)

> **Canonical consolidated report** superseding `KAVACH_INITIAL_AUDIT.md`, `KAVACH_IMPLEMENTATION_REPORT.md`, `KAVACH_ACCESSIBILITY_REPORT.md`, `KAVACH_SECURITY_REPORT.md`, and `KAVACH_PERFORMANCE_REPORT.md`. Updated through **Round A Follow-Up 2**.

- **Date:** 2026-12-18
- **Repository / Branch:** `D:\kavach` (`feat/kavach-3-0-evolution`)
- **Evaluation Integrity:** `eval/` directory untouched (`git diff --stat -- eval/` empty). Zero existing tests edited or deleted.

---

## 1. Consolidated Audit & Implementation Summary

| Area | Baseline / Gap | Implemented Fix | Status |
|---|---|---|---|
| **Senior-First Home & Quick Check (`/[locale]`)** | Called dev-only `/sim/message` (`403` in prod); new copy was English-only | Added production `POST /check/text` (`apps/api/kavach/main.py:377-396`) with empty (`422`), max-length `10,000` (`422`), non-UTF8 (`400/422`), rate-limit (`429`), and no-raw-message-logging guards; localized all UI strings across `en/ta/hi/te/ml` | **DONE** (`ta/hi/te/ml` `MACHINE-DRAFTED, needs native review`) |
| **Accessibility (`FontSizeControl`, `jest-axe`, Mobile Lighthouse)** | `label-content-name-mismatch` on `A-`/`A`/`A+`; axe blocked; only `/en` audited | Prefixed `aria-label` with `A-`/`A`/`A+` (all 5 locales); installed `jest-axe` (`10/10` PASS across `en/ta/te/ml/hi` × home & `/check`, `0` serious/critical violations); ran 18 mobile Lighthouse runs (3× each on `/en`, `/ta`, `/te`, `/ml`, `/hi`, `/en/check`, A11y `100` on all 18) | **DONE** (manual NVDA/TalkBack & senior usability **NOT TESTED**) |
| **Share with Family (`ShareWithFamilyButton.tsx`)** | Needed 5-language encoding & Copy Summary parity proof; English-only UI | Localized across all 5 locales; verified lossless encoding (`en/ta/hi/te/ml` + `&?#=%`), exclusion of raw message, and exact match between Copy Summary and decoded `wa.me/?text=...` | **DONE** |
| **Retention & Encryption at Rest (Item 3)** | `GuardianAlert.private_content` had no automatic TTL; `Guardian.phone_e164` stored in plaintext | Added `PRIVATE_CONTENT_TTL_HOURS=24` (`KAVACH_PRIVATE_CONTENT_TTL_HOURS`) + `GuardianStore.purge_expired_private_content()` wired into API lifespan & `kavach.worker`; encrypted `Guardian.phone_e164` at rest (`enc:v1:...` SHA-256 CTR + HMAC-SHA256) | **DONE** (`test_round_a2_retention_and_check_text.py`) |
| **5-Locale Privacy Notice (`/[locale]/privacy`)** | English-only prose with 4 code mismatches | Corrected all 4 mismatches, documented 24h `private_content` expiry & `phone_e164` at-rest encryption, and localized across all 5 locale JSONs with strict key-parity test | **DONE** (`ta/hi/te/ml` `MACHINE-DRAFTED, needs native review`) |
| **Official Helpline Citations (Item 6)** | Relied on search summaries | Directly fetched `https://i4c.mha.gov.in/` (`HTTP 200`, verbatim official text recorded in §2) and `https://cybercrime.gov.in/` (`HTTP 200` 17-byte shell) | **DONE** |
| **Holdout Contamination Disclosure (Item 7)** | Risk of treating synthetic group-split holdout as unbiased accuracy | Explicitly documented in §4 that **both** synthetic holdouts are contaminated by rules tuned on overlapping scenarios; **not** a performance claim; only real human-blind data yields an unbiased estimate | **DONE** (human-blind eval **BLOCKED**) |

---

## 2. Official Helpline & Portal Verification (Item 6 — Direct HTTP Fetch)

Direct HTTP fetches executed on 2026-12-18 (`httpx.get`, `follow_redirects=True`):

| Official URL | HTTP Status | Verbatim Text Found | Verification Status |
|---|---|---|---|
| `https://i4c.mha.gov.in/` (Indian Cyber Crime Coordination Centre, Ministry of Home Affairs, Govt. of India) | `200 OK` (14,446 chars) | `"Report a Cybercrime on www.cybercrime.gov.in Report a Cybercrime on 1930 Copyright @ I4C, MHA Last Updated: 03/12/2026"` | **VERIFIED** (official MHA/I4C source confirms both `1930` and `www.cybercrime.gov.in`) |
| `https://cybercrime.gov.in/` (and `https://www.cybercrime.gov.in/`) | `200 OK` (17 chars) | Minimal 17-byte client-side redirect/shell returned to non-JS HTTP client (`1930` text not present in static HTML) | **PARTIALLY VERIFIED** via `i4c.mha.gov.in` official reference above |
| `https://www.mha.gov.in/en/divisionofmha/cyber-and-information-security-cis-division` | `200 OK` (redirected to `https://www.mha.gov.in/`) | Redirected to MHA homepage; no `1930` snippet on landing page | **NOT USED** |

Every recovery/emergency UI surface retains `t.recover.noGuarantee` (`"A freeze is not guaranteed"`).

---

## 3. Privacy Notice Code Verification & Retention / Encryption Architecture (Items 2, 3, 6)

### 3.1 Why `Guardian.phone_e164` Is Encrypted at Rest (Not One-Way Hashed)
- **Reason:** Outbound WhatsApp Cloud API delivery (`POST /{phone_number_id}/messages`, `to: guardian_phone_e164`) requires the recipient's destination E.164 phone number to send STOP alerts. A one-way hash cannot be reversed to dial/deliver the WhatsApp message.
- **Mitigation implemented:** `apps/api/kavach/auth/__init__.py:72-124` implements authenticated symmetric encryption (`encrypt_at_rest` / `decrypt_at_rest`: SHA-256 CTR keystream + 16-byte random nonce + HMAC-SHA256 encrypt-then-MAC, stored with `enc:v1:` prefix in `guardians.phone_e164` [`models.py:52`, `String(256)`]). Key is `KAVACH_PHONE_ENCRYPTION_KEY` (falling back to validated `KAVACH_JWT_SECRET` in production, or stable dev key in development). Plaintext phone numbers never appear in the `guardians.phone_e164` DB column.

### 3.2 Automatic 24-Hour Expiry for `GuardianAlert.private_content`
- `apps/api/kavach/config.py:66`: `PRIVATE_CONTENT_TTL_HOURS = _get_int("KAVACH_PRIVATE_CONTENT_TTL_HOURS", 24, minimum=1)`.
- `apps/api/kavach/guardian/store.py:458-482`: `GuardianStore.purge_expired_private_content()` clears `_private_content`, `_private_checked`, and `_private_not_checked` in memory and in `guardian_alerts` DB for any alert older than `PRIVATE_CONTENT_TTL_HOURS`.
- Wired into BOTH `apps/api/kavach/main.py:104-121` (`lifespan` + `_periodic_media_purge_loop`) and `apps/api/kavach/worker.py:148-158` (`run_media_purge_once`).

### 3.3 Full Code-Line Audit of `apps/web/app/[locale]/privacy/page.tsx`
- All 5 sections are now sourced from `apps/web/messages/{en,ta,hi,te,ml}.json` (`privacyNotice.*`), verified by `tests/round-a2-i18n-parity.test.ts` (strict key parity, zero banned words, `ta/hi/te/ml` explicitly marked `MACHINE-DRAFTED, needs native review`).
- Code references: `main.py:210` (`http_request` logs without message bodies), `main.py:377-436` (`/check/text`, `/check/screenshot`, `/check/conversation`), `config.py:64-66, 139`, `intake/media.py:43-91`, `db/models.py:52, 60-86, 126`, `checks/url.py:12` (bounded 3-hop SSRF-guarded HEAD), `FontSizeControl.tsx:5-31` (`localStorage`), `TtsListenButton.tsx:31-96`.

---

## 4. Detection Holdout Contamination Disclosure (Item 7 — NOT a Performance Claim)

> **CRITICAL DISCLOSURE (NO PERFORMANCE CLAIM):** All 304 rows in `data/dev_seed/` are **SYNTHETIC DEV_ONLY** data. **Both** the old stratified holdout (`data/dev_seed/split.json`) and the new scenario-grouped holdout (`data/dev_seed/group_split.json`) are **contaminated** by rules that were previously tuned on overlapping scenarios in `split.json`'s TUNE set. Neither holdout is an unbiased performance estimate; **only real, unseen human-blind data (`eval/cases_human_blind/`)** can provide an unbiased estimate of real-world detection accuracy.

- **Leakage found in old `split.json` (`N=304`, `94` scenario groups):** `1` exact duplicate group (`0` cross-split), `16` near-duplicate pairs (`SequenceMatcher >= 0.80`, `9` cross-split), and **`42/94` scenario groups leaked** (`77/90` old holdout rows shared a scenario with TUNE).
- **Structural split recorded for future reference only (`group_split.json`, `0` scenario overlap, zero rule changes):**
  - Old stratified holdout (`N=90`, contaminated): Recall `68.89%` (`31/45`, 95% CI `[54.34%, 80.47%]`), Genuine FPR `15.56%` (`7/45`, `[7.75%, 28.78%]`), HN FPR `50.00%` (`3/6`, `[18.76%, 81.24%]`).
  - New scenario-grouped holdout (`N=86`, `28` groups, contaminated by prior tuning on `old_split.tune_ids`): Recall `88.37%` (`38/43`, `[75.52%, 94.93%]`), Genuine FPR `4.65%` (`2/43`, `[1.28%, 15.46%]`), HN FPR `40.00%` (`2/5`, `[11.76%, 76.93%]`).

---

## 5. i18n Localization Status (Items 2 & 8)

All previously English-only strings in `page.tsx`, `SeniorQuickCheck.tsx`, `ShareWithFamilyButton.tsx`, `FontSizeControl.tsx`, and `privacy/page.tsx` have been moved into `apps/web/messages/{en,ta,hi,te,ml}.json` under namespaces `privacyNotice`, `seniorHome`, `quickCheck`, `familyShare`, and `fontSize`.
- **Parity & Safety Test:** `apps/web/tests/round-a2-i18n-parity.test.ts` (`3/3` PASS) enforces identical keys across all 5 locales, zero banned words, and non-English translation status.
- **Translation Review Status:** `ta`, `hi`, `te`, `ml` are explicitly tagged **`MACHINE-DRAFTED, needs native review`** (displayed on localized privacy pages and stored in JSON metadata).
