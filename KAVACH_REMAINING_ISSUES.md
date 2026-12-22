# KAVACH Remaining Issues & Limitations (`KAVACH_REMAINING_ISSUES.md`)

- **Date:** 2026-12-18 (Updated through Round A Follow-Up 2)
- **Resolved in Round A Follow-Up 2:**
  - ~~Automated axe accessibility scan blocked~~ → **FIXED** (`jest-axe` installed; `10/10` PASS across `en/ta/te/ml/hi` × home & `/check` with `0` serious/critical violations).
  - ~~New homepage, quick-check, share, font-size, and privacy strings English-only~~ → **FIXED** (localized into `en/ta/hi/te/ml.json` with strict parity & zero-banned-word test; non-English tagged `MACHINE-DRAFTED, needs native review`).
  - ~~`GuardianAlert.private_content` unbounded retention & `Guardian.phone_e164` plaintext storage~~ → **FIXED** (24h auto-expiry `KAVACH_PRIVATE_CONTENT_TTL_HOURS=24` + `enc:v1:...` authenticated at-rest encryption).
  - ~~Older reports not marked SUPERSEDED~~ → **FIXED** (`KAVACH_IMPLEMENTATION_REPORT.md`, `KAVACH_ACCESSIBILITY_REPORT.md`, `KAVACH_SECURITY_REPORT.md`, `KAVACH_PERFORMANCE_REPORT.md` marked `SUPERSEDED` with stale claims corrected).

| Priority | Issue | Status | Why It Remains Open |
|---|---|---|---|
| **P0** | **No real-world / human-blind evaluation data** (`eval/cases_human_blind/human_blind.yaml` absent) | **BLOCKED** | Requires `N >= 200` genuine, consented, PII-redacted messages from `>= 3` human volunteers (`REAL_DATA_EVALUATION_PLAN.md`). Both synthetic holdouts (`split.json` & `group_split.json`) are contaminated by prior rule tuning on overlapping scenarios. |
| **P0** | **Live Linux CI (`postgres:16`, `redis:7`, 5-lang Tesseract, `docker-smoke`) unverified** | **BLOCKED** | Docker, Postgres 16, Redis 7, and Tesseract are not installed on this Windows host; requires pushing `feat/kavach-3-0-evolution` to GitHub Actions. |
| **P1** | **Native-speaker linguistic review (`ta`, `hi`, `te`, `ml`)** | **NOT TESTED** | All non-English UI strings (including newly localized privacy notice & homepage copy) and synthetic seed messages are `MACHINE-DRAFTED, needs native review`. |
| **P1** | **Live Meta WhatsApp Cloud API & SMS OTP gateway unverified** | **BLOCKED** | Requires real production Meta tokens/approved templates and an external SMS OTP provider. |
| **P1** | **Real senior-citizen usability testing & manual screen-reader audit (NVDA/TalkBack)** | **NOT TESTED** | 5–10 senior participant sessions (`SENIOR_USABILITY_TEST_PLAN.md`) and manual assistive-tech walkthroughs have not yet been conducted. |
| **P1** | **Voice / Audio scam detection (ASR)** | **MISSING** | `transcribe_audio_bytes()` defaults to `provider="planned"`; audio tab honestly disabled. |
| **P2** | **Malayalam (`/ml`) mobile Lighthouse Performance median is `82` (slightly below `85` target)** | **OPEN** | Measured median `82` (`[82, 80, 82]`, TBT `700–840 ms` under local CPU load); `/en` (96), `/ta` (99), `/te` (89), `/hi` (87), `/en/check` (100) all >= 87. |
| **P2** | **11 Threat Catalog entries need official advisory URLs** | **PARTIAL** | `data/threat_catalog/threats.yaml` has 5 verified official portal citations and 11 entries marked `UNVERIFIED - needs advisory citation`. |
| **P2** | **Physical older Android device testing** | **NOT TESTED** | Mobile Lighthouse ran in Headless Chrome emulation on Windows; no physical low-end Android device test yet. |
