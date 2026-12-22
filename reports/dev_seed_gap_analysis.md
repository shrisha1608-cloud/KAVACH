# KAVACH DEV_ONLY TUNE Split Gap Analysis

> **Provenance Notice:** Analysis based strictly on **synthetic dev data, TUNE split** (`N = 214`, `51` missed SCAMs, `15` false-positive GENUINE rows). **Zero HOLDOUT rows were inspected.**

## 1. Missed SCAM Rows Grouped by Root Cause (`FN = 51`)

| Root Cause Category | Count | TUNE Sample IDs | General Fix Strategy |
|---|---:|---|---|
| **Missing threat category patterns (general)** | 22 | `EN010`, `EN_S02`, `EN_S09`, `HI006`, `HI009`, `HI010`, `HI_S10`, `TA006`, `TA010`, `TA_S09`, `TM_S09`, `TM_S10`, `TE_S02`, `TE_S09`, `TE010`, `ML006`, `ML009`, `ML_S09`, `ML_S10`, `B2-TANG-004`, `B2-TA-004`, `B2-ML-004` | Add general rules for: parcel/courier/customs fee, fake govt scheme/benefit/grant fee, friend/relative urgent-money-no-call impersonation, UPI wrong-payment return, fake charity/medical fund solicitation. |
| **Language / script gaps (Tamil, Telugu, Malayalam, Hinglish, Tanglish)** | 24 | `TA005`, `TA008`, `TM_S04`, `TM_S06`, `TM_S08`, `TM_S11`, `HI003`, `HI_S03`, `HI_S04`, `TA_S04`, `TE004`, `TE005`, `TE008`, `TE_S03`, `TE_S04`, `TE_S05`, `TE_S06`, `TE_S08`, `TE_S11`, `ML002`, `ML003`, `ML005`, `ML_S04`, `ML_S06`, `ML_S08`, `B2-TA-002`, `B2-ML-002` | Expand general multilingual patterns for utility disconnection, SIM/KYC suspension, job/task deposit, high-return/no-risk investment, cyber-police impersonation, remote-access install, and lottery/prize fee across `en/hi/ta/te/ml` + romanized `hinglish`/`tanglish`. |
| **Obfuscation not normalized (spaced letters & leetspeak)** | 1 *(+ broader coverage)* | `B2-TANG-005` (`FR33 RECH4RGE`), plus general `K Y C`, `B L O C K E D`, `R E F U N D`, `L0AN` | Build a shared `normalise_obfuscation()` preprocessor collapsing spaced single-letter tokens (`K Y C` -> `KYC`) and leetspeak digits (`FR33` -> `FREE`, `L0AN` -> `LOAN`, `RECH4RGE` -> `RECHARGE`) before extraction and rule matching. |
| **Missing investment phrasing (English)** | 1 | `EN005` (`unusually high returns with no risk and pressures you to join`) | Generalize investment rule to cover `high returns` + `no risk` / `zero risk` + urgency/investment pressure. |

*(Note: Some rows exhibit multiple causes, e.g., both missing category and Indic script; each row is mapped to its primary root cause above.)*

## 2. Falsely Flagged GENUINE Rows Grouped by Root Cause (`FP = 15`, Hard-Negative `FP = 6/11`)

| Root Cause Category | Count | TUNE Sample IDs | General Fix Strategy |
|---|---:|---|---|
| **Romanized Hinglish/Tanglish OTP & security-tip negation missing** | 5 | `HI_G02`, `TA_G02`, `B2-HING-006`, `B2-HING-007`, `B2-TANG-009` | Extend negation guard to romanized Hinglish (`share na karein`, `na batayein`, `nahi poochte`) and Tanglish (`share panna koodadhu`, `kekka maatom`). |
| **Passive password-changed notifications triggering credential intent** | 4 | `EN_G11`, `HI_G11`, `TA_G11`, `TM_G11` | Exclude passive confirmation notices ("password was changed successfully" / "கடவுச்சொல் மாற்றம் வெற்றிகரமாக") with no credential request or link click ask. |
| **Benign credit / bill-paid / booking-confirmed notices with amounts** | 3 | `B2-HING-008`, `B2-TA-010`, `B2-TE-006` | Do not treat passive credit/receipt/booking confirmations (`pension credit`, `வரவு வைக்கப்பட்டுள்ளது`, `చెల్లింపు విజయవంతంగా అందింది`, `booking confirm`) as payment requests when no transfer/link/OTP ask is present. |
| **Bank & Telugu awareness/educational warnings** | 2 | `B2-EN-008` (`hard_negative`), `B2-TE-010` (`hard_negative`) | Expand `is_awareness_report` and negation guard for English bank security reminders ("we will never ask you to click a link to update your KYC") and Indic educational warnings (`డిజిటల్ అరెస్ట్ అనేది పూర్తిగా మోసం`, `అరెస్ట్ చేయరు`, `అడగరు`). |
| **Suspect / Policy-tension hard negative (ordinary family money request)** | 1 | `B2-TANG-007` (`hard_negative:family_ordinary_money_request`) | **Documented policy tension — NOT bent to fit:** Message explicitly asks `"Rs 2000 enaku anuppidunga"` ("send me Rs 2000"). Under KAVACH's default-to-PAUSE safety invariant, an unverified text asking for Rs 2000 without urgency/impersonation may legitimately trigger `PAUSE` unless explicitly recognized as non-urgent; logged in Suspect / Policy-Tension list rather than weakening money-request protection. |
