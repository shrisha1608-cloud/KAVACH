# Kavach — Native-Speaker Translation & Comprehension Review Workflow

Kavach currently supports five languages: Tamil (`ta`), English (`en`), Hindi (`hi`), Telugu (`te`), and Malayalam (`ml`).  
**Honesty rule:** All non-English strings currently ship with `needs_native_review: true` (`reviewer: null`) and MUST NOT be claimed as native-speaker validated until reviewed under this protocol.

---

## 1. Scope of Review
1. **Backend WhatsApp Templates:** `apps/api/kavach/explain/templates.py` (`VERDICT_LABELS`, `TEMPLATE_STRINGS`, `NEXT_ACTIONS`)
2. **Backend Emergency Recovery Pack:** `apps/api/kavach/recover/pack.py` (1930 script, bank steps, NCRP draft, mandatory *"A freeze is not guaranteed"* notice)
3. **Frontend UI Messages:** `apps/web/messages/{ta,hi,te,ml}.json` (each key paired with `_meta: { "needs_native_review": true, "reviewer": null }`)
4. **Safety Validator Banned-Word Lists:** `apps/api/kavach/safety/validator.py` and `apps/web/lib/banned-words.ts`

## 2. Review Criteria (Per Locale)
Every native reviewer checks:
- **Zero safety reassurance:** No word implies "safe", "genuine", "legit", or "100%".
- **Mandatory recovery disclaimer:** The local equivalent of *"A freeze is not guaranteed"* is present and unambiguous.
- **Plain, senior-friendly register:** Uses everyday household phrasing rather than bureaucratic/legalistic jargon.
- **Western digits & ₹ formatting:** Amounts use `₹` with Indian grouping (`₹1,00,000`) and Western numerals (`0-9`) to match UPI apps.
- **UI expansion check:** Strings render without clipping or truncation at 19 px base size (`line-height: 1.7`) on 360 px mobile screens.

## 3. Sign-Off Process
1. Reviewer opens a PR updating the target locale file and sets `"needs_native_review": false` and `"reviewer": "<reviewer-initials-date>"`.
2. Automated CI runs:
   - `python -m pytest` (including `safety/validator.py` 100% coverage & banned-word checks)
   - `npm test` (including `apps/web/tests/banned-words.test.ts` across all 5 locales)
3. Admin Translation Status page tracks remaining unreviewed keys per locale until `0` remain before public pilot launch.
