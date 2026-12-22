# KAVACH Test Results & Real Runner Evidence (`KAVACH_TEST_RESULTS.md`)

- **Date:** 2026-12-18 (Updated through Round A Follow-Up 2)
- **Rule 1 Compliance:** Every count below comes directly from a real command executed in this session whose raw output is pasted in §3. No double-counted "Regression" row. Every row satisfies `Total = Passed + Failed + Blocked + Not Tested`.

---

## 1. Test Summary Table (No Double Counting)

| Suite / Audit | Command Executed | Total | Passed | Failed | Blocked | Not Tested | Justification / Exact Test Scope |
|---|---|---:|---:|---:|---:|---:|---|
| **Backend Unit & API Suite (`pytest`)** | `python -m pytest -p no:cacheprovider -q` | 230 | 227 | 0 | 3 | 0 | 38 test files; includes 27 explicit Security/Retention/Redteam tests (listed below); 3 `@pytest.mark.integration` tests skipped locally (`BLOCKED`: no local Postgres 16/Redis 7/Tesseract). |
| **Backend Static Checks (`ruff` + `mypy`)** | `python -m ruff check .; python -m mypy .` | 2 | 2 | 0 | 0 | 0 | `ruff check .` = `All checks passed!`; `mypy .` = `Success: no issues found in 101 source files`. |
| **Frontend Unit, i18n & `jest-axe` Suite (`vitest`)** | `npx vitest run` | 68 | 68 | 0 | 0 | 0 | 13 test files; includes 10 `jest-axe` tests (`en/ta/te/ml/hi` × home & `/check`), 9 Accessibility/UX tests, 3 new 5-locale i18n parity tests, 6 banned-word tests, 27 verdict-badge tests, 13 API/check/TTS/format tests. |
| **Frontend Typecheck & Production Build** | `npx tsc --noEmit; npm run build` | 2 | 2 | 0 | 0 | 0 | `tsc` exit 0; `next build` generated `59/59` static pages (`/[locale]` First Load JS `136 kB`). |
| **Mobile Lighthouse Audits (3× each across 6 routes)** | `npx --yes lighthouse <url> --form-factor=mobile` (18 runs) | 18 | 18 | 0 | 0 | 0 | Medians: `/en` Perf 96 / A11y 100; `/ta` Perf 99 / A11y 100; `/en/check` Perf 100 / A11y 100; `/te` Perf 89 / A11y 100; `/ml` Perf 82 / A11y 100; `/hi` Perf 87 / A11y 100. `lcnm=1` & `0` a11y fails on all 18 runs. |
| **Human Usability & Human-Blind Eval** | N/A (requires human participants) | 2 | 0 | 0 | 0 | 2 | Senior usability sessions (`5–10` participants) and `N>=200` unbiased human-blind dataset not yet conducted. |

### Exact Test Lists Justifying Security (`27`) and Accessibility (`19`) Subsets (Included Inside Rows Above, Not Double-Counted)
- **Backend Security / Retention / Redteam Subset (`27 passed` inside `pytest` 227):**
  - `tests/test_security_hardening.py` (7), `tests/test_security_recovery_phase1.py` (7), `tests/test_round2_task_e_security_headers.py` (1), `tests/test_redteam.py` (8), `tests/test_round_a_item5_prod_check_text.py` (1), `tests/test_round_a2_retention_and_check_text.py` (3: `private_content` 24h TTL purge, `guardian.phone_e164` at-rest encryption, `/check/text` empty/over-length/non-UTF8/429/no-raw-message-logging).
- **Frontend Accessibility & `jest-axe` Subset (`19 passed` inside `vitest` 68):**
  - `tests/axe-accessibility.test.tsx` (10: `jest-axe` on `/en`, `/ta`, `/te`, `/ml`, `/hi` × home & `/check` — `0` serious/critical violations)
  - `tests/token-contrast.test.ts` (2), `tests/senior-ux-and-accessibility.test.tsx` (4), `tests/round-a-followup.test.tsx` (3).

---

## 2. Preserved Failure → Fix History (Never Overwritten)

| Incident ID | Original Failure | Root Cause | Fix Applied | Final Result |
|---|---|---|---|---|
| **INC-01** | `next build` & `tsc` failed: `Property 'style' does not exist on type Card` (`page.tsx`, `SeniorQuickCheck.tsx`). | `Card` accepts `className` only. | Replaced with `<div style={...}>` and Tailwind `border-brand`. | **PASS** |
| **INC-02** | `senior-ux-and-accessibility.test.tsx` failed on `en:100%` banned word in test fixture. | Fixture included `"100%"`. | Updated fixture to `"OTP asked & fake? link #1"`. | **PASS** |
| **INC-03** | `normalise_obfuscation()` mutated URL paths (`hop1`→`hopi`, `demo123`→`demoi2e`). | Leetspeak ran inside URLs. | Excluded URLs/UPIs in `kavach/extract/entities.py`. | **PASS** |
| **INC-04** | Round A Follow-up TDD Red: `FontSizeControl` `aria-label` missing `A-`/`A`/`A+`; `SeniorQuickCheck` called `/sim/message`; `POST /check/text` returned `404`; `ruff I001`. | Missing prefix & missing prod endpoint. | Updated `FontSizeControl.tsx`, added `POST /check/text`, updated `SeniorQuickCheck.tsx`. | **PASS** |
| **INC-05** | Round A Follow-up 2 banned-word test (`test_web_i18n_bundles_contain_zero_banned_words` & `round-a2-i18n-parity.test.ts`) caught `en:Safe` in `privacyNotice.s4Network` (`"Google Safe Browsing"`). | Product name contained banned word `"Safe"`. | Replaced with `"Google Web Risk / URL reputation lookup"` across all 5 locales. | **PASS** |
| **INC-06** | Full `pytest` collection failed with `ValueError: Encrypted payload integrity check failed` when loading `kavach_dev.db`. | In development mode, `JWT_SECRET` is ephemeral per process, so `PHONE_ENCRYPTION_KEY` changed between runs. | Derived stable dev-only `PHONE_ENCRYPTION_KEY` from `HASH_SALT` (while keeping validated `KAVACH_PHONE_ENCRYPTION_KEY` / `JWT_SECRET` in production) and handled decryption errors gracefully on load. | **PASS** (`227 passed, 3 skipped`) |

---

## 3. Raw Command Outputs (Round A Follow-Up 2)

### 3.1 TDD Red (Before Fix)
```text
> python -m pytest -p no:cacheprovider tests/test_round_a2_retention_and_check_text.py -q
FFF [100%]
FAILED test_item3_private_content_expires_automatically_after_ttl (PRIVATE_CONTENT_TTL_HOURS=None)
FAILED test_item3_guardian_phone_e164_is_encrypted_at_rest_in_db
FAILED test_item4_check_text_edge_cases_and_no_raw_message_logging (empty text returned 200 instead of 422)

> npx vitest run tests/round-a2-i18n-parity.test.ts
 × contains all required new namespaces with identical keys across en, ta, hi, te, ml → Missing namespace 'privacyNotice' in en.json
 × marks ta, hi, te, ml as MACHINE-DRAFTED, needs native review and translates prose strings → expected undefined to be defined
Test Files 1 failed (1) | Tests 2 failed | 1 passed (3)
```

### 3.2 Full Verification (After Fix)
```text
> Set-Location D:\kavach\apps\api; python -m ruff check .; python -m mypy .; python -m pytest -p no:cacheprovider -q
All checks passed!
Success: no issues found in 101 source files
........................................................................ [ 31%]
........................................................................ [ 62%]
.................................sss.................................... [ 93%]
..............                                                           [100%]
(Exit code 0: 227 passed, 3 skipped, 0 failed)

> Set-Location D:\kavach\apps\web; npx tsc --noEmit; npx vitest run; npm run build
 ✓ tests/auth-and-api-pages.test.ts (3 tests)
 ✓ tests/banned-words.test.ts (6 tests)
 ✓ tests/formatters.test.ts (2 tests)
 ✓ tests/round2-task-f-i18n.test.ts (2 tests)
 ✓ tests/token-contrast.test.ts (2 tests)
 ✓ tests/round-a2-i18n-parity.test.ts (3 tests)
 ✓ tests/task4-tts-listen-button.test.tsx (2 tests)
 ✓ tests/verdict-badge.test.tsx (27 tests)
 ✓ tests/round-a-followup.test.tsx (3 tests)
 ✓ tests/task3-conversation-checker.test.tsx (2 tests)
 ✓ tests/senior-ux-and-accessibility.test.tsx (4 tests)
 ✓ tests/task2-check-no-fake-tabs.test.tsx (2 tests)
 ✓ tests/axe-accessibility.test.tsx (10 tests)
 Test Files  13 passed (13)
      Tests  68 passed (68)
 ✓ Compiled successfully in 8.1s
 ✓ Generating static pages (59/59)
 /[locale] 4.7 kB | First Load JS 136 kB
```

### 3.3 Mobile Lighthouse Medians (3× per Route, `--form-factor=mobile`)
```text
/en       (n=3): runs Perf [86, 99, 96] -> MEDIAN Perf 96, A11y 100, BP 100, SEO 91 | lcnm=1 | a11y_fails=[]
/ta       (n=3): runs Perf [99, 99, 99] -> MEDIAN Perf 99, A11y 100, BP 100, SEO 91 | lcnm=1 | a11y_fails=[]
/en/check (n=3): runs Perf [100, 100, 98] -> MEDIAN Perf 100, A11y 100, BP 100, SEO 91 | lcnm=1 | a11y_fails=[]
/te       (n=3): runs Perf [90, 89, 84] -> MEDIAN Perf 89, A11y 100, BP 100, SEO 91 | lcnm=1 | a11y_fails=[]
/ml       (n=3): runs Perf [82, 80, 82] -> MEDIAN Perf 82, A11y 100, BP 100, SEO 91 | lcnm=1 | a11y_fails=[]
/hi       (n=3): runs Perf [84, 87, 87] -> MEDIAN Perf 87, A11y 100, BP 100, SEO 91 | lcnm=1 | a11y_fails=[]
```

### 3.4 Official Helpline Direct Fetch (Item 6)
```text
URL: https://i4c.mha.gov.in/ -> final=https://i4c.mha.gov.in/ status=200 len=14446
  1930 snippets: ['eedback FAQ Report a Cybercrime on www.cybercrime.gov.in Report a Cybercrime on 1930 Copyright @ I4C, MHA Last Updated: 03/12/2026']
URL: https://cybercrime.gov.in/ -> final=https://cybercrime.gov.in/ status=200 len=17
```

### 3.5 Synthetic Holdout Contamination Note (Item 7)
> **Not a performance claim:** Both `split.json` (`N=90`, 77/90 leaked) and `group_split.json` (`N=86`, 0 structural leakage) are synthetic `DEV_ONLY` datasets contaminated by rules tuned on overlapping scenarios. Only unseen human-blind data (`eval/cases_human_blind/`) provides an unbiased accuracy estimate.
