# KAVACH 3.0 — Multilingual Intelligence & Native-Speaker Validation Plan

**Supported Languages:** English (`en`), Tamil (`ta`), Hindi (`hi`), Telugu (`te`), Malayalam (`ml`)  
**Native-Speaker Sign-Off Status:** `BLOCKED` (all non-English bundles retain `needs_native_review: true` until human native speakers sign off)

## 1. Implemented Multilingual Capabilities (`VERIFIED` via Automated Tests)
- **Native Scripts & Unicode Detection:** Tamil (`\u0B80-\u0BFF`), Devanagari (`\u0900-\u097F`), Telugu (`\u0C00-\u0C7F`), Malayalam (`\u0D00-\u0D7F`), and Latin (`intake/language.py`, `intake/ocr.py`).
- **Negation-Aware Security-Tip Guard (All 5 Languages + Code-Mixed):** Recognises negated warnings (`never tell`, `मत बताएं`, `साझा न करें`, `பகிர வேண்டாம்`, `చెప్పవద్దు`, `പറയരുത്`, `mat batao`, `solla vendam`) so benign bank tips stay `NO_MONEY_OR_DATA_REQUEST` while adversarial exceptions (`"except me"`, `"सिर्फ मुझे"`) still trigger `PAUSE`/`STOP`.
- **Indirect-OTP Co-Occurrence (`N = 8` Token Window):** Handles Indic SOV word order across native scripts and Romanised transliterations (`sollu`, `bhejo`, `cheppandi`, `parayu`).
- **Adversarial Obfuscation Normalisation:** Strips zero-width Unicode (`\u200b`–`\u200d`), collapses spaced acronyms (`O T P` → `OTP`), and normalises common leetspeak (`0tp`, `p4y`).
- **OCR Language Honesty:** Local Windows `rapidocr-onnxruntime` is restricted to Latin entities on Indic screenshots (failing safe to `PAUSE` on Indic-only images). Linux Docker (`apps/api/Dockerfile` + CI) installs `tesseract-ocr-eng/tam/hin/tel/mal` (`PARTIALLY VERIFIED` until CI push confirms).

## 2. Native-Speaker Validation Framework (`BLOCKED` — Pending Human Reviewers)
1. **Reviewer Pool:** Minimum 2 native speakers per language (`ta`, `hi`, `te`, `ml`), ideally 1 senior citizen (55+) and 1 adult family member.
2. **Artifacts Audited:** `apps/api/kavach/explain/templates.py`, `apps/web/messages/{ta,hi,te,ml}.json`, and Indic lexicons in `extract/entities.py` + `rules/*.yaml`.
3. **Acceptance Criteria:** Grade-5 clarity, zero false-reassurance ("safe"/"guaranteed") connotation, culturally natural phrasing, and zero clipped glyphs in Next.js production UI.
4. **Release Gate:** Flip `needs_native_review: false` per locale only after signed native-speaker approval and green `banned-words.test.ts`.
