# Kavach — Product Specification (`docs/00-product.md`)

> **One-line promise:** *Forward it before you pay.*
> **Product:** Kavach — a WhatsApp-first pause button for household money decisions in India.

---

## 1. Problem & Product Summary

Senior citizens (55+) and first-time digital payers in India face high-pressure financial fraud over WhatsApp, SMS, and phone calls: fake SEBI-registered trading groups promising daily returns, "digital arrest" threats impersonating CBI/TRAI/police/customs, urgent KYC-expiry links, malicious `.apk` files, and UPI collect requests disguised as refunds.

Kavach gives households a **WhatsApp-first pause button**. A user forwards a doubtful screenshot, link, QR code, APK filename, text message, or Tamil voice note to Kavach's WhatsApp number. Within **10 s (text/screenshot)** or **15 s (voice)**, Kavach replies in **Tamil** (default) or **English** with an evidence-backed verdict:
- **What was checked** (and whether each check passed or failed)
- **What could not be checked** (with official verification deep links where relevant)
- **Exactly one action to take now**

When the verdict is **`STOP`** and the user has consented to alerts, a chosen family guardian receives a **privacy-preserving alert** (verdict level, scam category, time, and action buttons — never the message content unless the user taps share for that incident). If the user has already paid (`PAID`), Kavach sends a **thin emergency recovery action pack** (1930 call script, bank fraud line, pre-filled NCRP draft, 15-minute checklist, and the explicit notice that a freeze or refund is not guaranteed).

---

## 2. Core Loop & v1 Scope

- **Core loop:** `CHECK → ESCALATE`
- **Secondary:** `RECOVER` (thin action pack only — no tracking, bank integrations, or automated filing)
- **Languages (v1):** Tamil (`ta`, default locale; all strings tagged `needs_native_review: true` until native sign-off) and English (`en`)
- **Fraud families in scope (v1 — financial fraud only):**
  1. Fake investment and trading groups (guaranteed/daily returns, fake SEBI claims, personal UPI handles)
  2. Digital-arrest threats (CBI, TRAI, customs, police, court impersonation)
  3. KYC / account-freeze / update phishing links
  4. Malicious `.apk` install requests and screen-sharing app requests
  5. UPI collect requests disguised as refunds or prizes

### Explicit Out-of-Scope for v1 (Do Not Build)
- Scam Radar / cross-household campaign clustering
- Merchant edition
- On-device screen reader / accessibility overlay
- Bank integrations, payment blocking, or automated NCRP/bank filing
- General chat, policy Q&A, or government scheme discovery
- Any scam family outside the 5 financial fraud families listed above

---

## 3. Users & Roles

| Role | Channel | Responsibilities & Boundaries |
| --- | --- | --- |
| **Protected User** (55+ or first-time digital payer) | WhatsApp only (`HELP`, `GUARDIAN ADD`, `GUARDIAN REMOVE`, `ALERTS ON/OFF`, `SHARE <id>`, `PAID`, `LANG TA/EN`, `STOP`, `DELETE MY DATA`) | Forwards doubtful artefacts; receives verdict + evidence + one action; controls guardian consent and per-incident content sharing. |
| **Guardian** (adult child / trusted family member) | Next.js Web Panel (`/guardian`, phone+OTP JWT auth) + WhatsApp STOP alert | Receives STOP-only alerts when enabled; never sees an activity feed or message content unless explicitly shared for that incident; helps the user pause, verify, and call 1930/bank. |
| **Pilot Operator** (human-in-the-loop) | Next.js Operator Console (`/operator`, role=`operator`) | Reviews live Wizard-of-Oz queue with 5-minute SLA timer; approves or overrides suggested verdicts (with mandatory reason logged to `operator_reviews`). |
| **Admin** | Next.js Admin Dashboard (`/admin`, role=`admin`) | Monitors pilot metrics, runs offline eval suites (`150+` synthetic/public-advisory cases), and tracks `registry_access.yaml` verification status. |

---

## 4. Reference Demo Scenario

1. **"Amma" (`ta`)** forwards a screenshot: *"SEBI-registered advisor, 3% daily returns, pay to `trade.profit@okaxis`"*.
2. **Extraction** identifies: UPI ID (`trade.profit@okaxis`), SEBI registration claim, guaranteed return (`3% daily`), and urgency/money intent.
3. **Checks** run in parallel: `sebi_valid` (`failed`), `scam_rules` guaranteed returns (`failed`), `SEBI Check` (`deep_link_only` / `unavailable`).
4. **Verdict Engine** returns **`STOP`**. Tamil reply + optional voice note lists what was checked, what could not be checked, and one clear action.
5. **Guardian "Priya"** receives a STOP alert: `STOP · investment scam · <time>` with **Call now** / **Report to Chakshu** / **Mark handled** buttons. **No content is shown.**
6. **Amma** sends `PAID ₹20,000`. The **Recover Pack** arrives with the 1930 script, bank line, NCRP draft, 15-minute checklist, and *"A freeze is not guaranteed, but fast reporting improves the chance."*
