# KAVACH — Controlled 30-Family Pilot Test Plan (`docs/PILOT_TEST_PLAN.md`)

**Pilot Status:** `READY FOR HUMAN RECRUITMENT` — **0 families onboarded; 0 real pilot checks run. No pilot results exist yet.**

---

## 1. Cohort & Onboarding Design (30 Households)
- **Target Mix:** 30 Indian households (e.g., 15 Tamil Nadu `ta`, 5 `en`, 4 `hi`, 3 `te`, 3 `ml`), each pairing 1 protected family member (55+ or first-time UPI user) with 1 trusted adult guardian.
- **Phased Rollout:**
  - **Week 1 (Wizard-of-Oz / Assisted):** Every check reviewed by a pilot operator via `/operator` before/alongside reply delivery.
  - **Weeks 2–4 (Automated + Operator Audit):** Automated deterministic + hybrid replies with daily operator spot-checks.

---

## 2. Explicit Informed Consent & Privacy Briefing
Before onboarding, every protected user and guardian signs a plain-language consent form (in their native language) covering:
1. KAVACH is a **pause-and-verify assistant**, NOT a bank, police service, or guarantee of fraud detection or fund recovery.
2. Guardians are alerted **only on `STOP` or `PAID`** — never on routine messages.
3. Message screenshots and text are **never shared with guardians** unless the protected user explicitly sends `SHARE <id>`.
4. Raw media auto-deletes after **24 hours**; users can erase all records anytime via `DELETE MY DATA` or stop alerts via `ALERTS OFF` / `GUARDIAN REMOVE`.

---

## 3. Pilot Test Scenarios & Comprehension Check
Each participant runs 5 guided onboarding drills (1 fake SEBI return, 1 fake KYC link, 1 benign family message, 1 `GUARDIAN ADD` + `SHARE` drill, 1 `PAID` 1930 recovery drill) followed by a 3-question comprehension check (*"Did Kavach tell you this is safe?"* — target: >=85% correct).

---

## 4. Pilot Metrics Schema (To Be Populated Only From Real Pilot Logs)

| # | Metric | Measurement Source | Target Threshold | Current Value |
| :---: | :--- | :--- | :---: | :---: |
| 1 | Successful message submissions | `events/log` + webhook logs | `>= 98%` | _Not run yet_ |
| 2 | Analysis completion rate | `operational_telemetry` (`processing_errors == 0`) | `>= 99%` | _Not run yet_ |
| 3 | User comprehension | Weekly 3-item comprehension survey | `>= 85%` | _Not run yet_ |
| 4 | Guardian acknowledgement rate | `acknowledged_at` / `STOP` alerts | `>= 75%` within 15 min | _Not run yet_ |
| 5 | False-positive reports | User/operator override logs (`/operator`) | `<= 5%` | _Not run yet_ |
| 6 | False-negative reports | Post-incident follow-up + operator review | `0%` on known scam classes | _Not run yet_ |
| 7 | User trust score | End-of-pilot 1–5 Likert survey | `>= 4.0 / 5.0` | _Not run yet_ |
| 8 | Language satisfaction | Native-speaker & user clarity rating per locale | `>= 4.0 / 5.0` | _Not run yet_ |
| 9 | Median time to complete a check | End-to-end latency (`latency_ms`) | `<= 5s` (GPU) / `<1s` (Stage 1 SSE) | _Not run yet_ |

---

## 5. Incident Escalation Procedure
If any pilot participant reports having already transferred money (`PAID <amount>`), KAVACH immediately delivers the 1930 script + NCRP draft (*"A freeze is not guaranteed"*), alerts the consented guardian, and logs an operator priority flag for same-day check-in.
