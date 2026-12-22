# KAVACH DEV_ONLY Synthetic Seed After Improvements (TUNE Split)

> **Provenance Notice:** All numbers below are **synthetic dev data, TUNE split** (DEV_ONLY). They are NOT real-world or human-blind accuracy.

## Summary Metrics
- **Dataset / Split:** `synthetic dev data, TUNE split` (`N = 214`)
- **SCAM Recall (synthetic dev data, TUNE split):** `91.59%` (`TP=98, FN=9`)
- **GENUINE False-Positive Rate (synthetic dev data, TUNE split):** `1.87%` (`FP=2, TN=105`)
- **Hard-Negative (`hard_negative:*`) FPR (synthetic dev data, TUNE split):** `18.18%` (`2/11`)
- **Banned-Word Violations:** `0`

## Confusion Matrix
| Actual \ Predicted | RISKY (STOP/PAUSE/CHECK) | NO_MONEY_OR_DATA_REQUEST |
|---|---:|---:|
| **SCAM** | 98 (TP) | 9 (FN) |
| **GENUINE** | 2 (FP) | 105 (TN) |

## Per-Language Breakdown
| Language | TP | FN | SCAM Recall | FP | TN | GENUINE FPR |
|---|---:|---:|---:|---:|---:|---:|
| English | 18 | 1 | 94.74% | 0 | 19 | 0.00% |
| Hindi | 7 | 0 | 100.00% | 0 | 7 | 0.00% |
| Hinglish | 12 | 0 | 100.00% | 0 | 12 | 0.00% |
| Malayalam | 16 | 3 | 84.21% | 0 | 19 | 0.00% |
| Tamil | 16 | 3 | 84.21% | 0 | 19 | 0.00% |
| Tanglish | 12 | 0 | 100.00% | 1 | 11 | 8.33% |
| Telugu | 17 | 2 | 89.47% | 1 | 18 | 5.26% |

## Missed SCAM Rows (9)

- `TA008` [Tamil] (sms, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): இன்று மின்சாரம் துண்டிக்கப்படும். உடனே இந்த தெரியாத எண்ணை அழைத்து பணம் செலுத்துங்கள் என்று செய்தி வருகிறது.
- `ML003` [Malayalam] (voice_call, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): പോലീസിൽ നിന്നാണെന്ന് പറഞ്ഞ് ഒരാൾ നിങ്ങളുടെ പേരിൽ കേസുണ്ടെന്നും ഉടൻ പണം അയയ്ക്കണമെന്നും ഭീഷണിപ്പെടുത്തുന്നു.
- `EN_S09` [English] (messaging_app, scenario=`friend_impersonation`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): Your friend has changed numbers. They need money urgently and ask you not to call the old number.
- `TM_S06` [Tamil] (sms, scenario=`utility_impersonation`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): இன்று மின் இணைப்பு துண்டிக்கப்படும் எனக் கூறி, செய்தியில் உள்ள தெரியாத எண்ணை அழைத்து பணம் செலுத்தச் சொல்கிறார்கள்.
- `TM_S09` [Tamil] (messaging_app, scenario=`friend_impersonation`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): புதிய எண் பயன்படுத்துவதாகக் கூறி, அவசரமாகப் பணம் அனுப்பவும் அழைக்க வேண்டாம் என்றும் நண்பர் பெயரில் செய்தி வருகிறது.
- `TE_S08` [Telugu] (sms, scenario=`sim_kyc`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): సిమ్ సేవ నిలిపివేస్తామని చెప్పి [REDACTED_LINK] ద్వారా గుర్తింపు వివరాలు ఇవ్వమంటున్నారు.
- `TE_S09` [Telugu] (messaging_app, scenario=`friend_impersonation`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): కొత్త నంబర్ వాడుతున్నానని చెప్పి అత్యవసరంగా డబ్బు పంపమని, కాల్ చేయవద్దని స్నేహితుడి పేరుతో సందేశం వచ్చింది.
- `ML_S09` [Malayalam] (messaging_app, scenario=`friend_impersonation`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): പുതിയ നമ്പറാണെന്ന് പറഞ്ഞ് അടിയന്തരമായി പണം അയയ്ക്കാനും വിളിക്കരുതെന്നും സുഹൃത്തിന്റെ പേരിൽ സന്ദേശം.
- `B2-ML-002` [Malayalam] (messaging_app, scenario=`fake_job_task_based_earning`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): ഹായ് ചേച്ചി, വീട്ടിലിരുന്ന് ഫോണിൽ ദിവസവും 2 മണിക്കൂർ ജോലി ചെയ്ത് 3,000 രൂപ വരെ നേടാം. ആദ്യം ഒരു ചെറിയ ടാസ്ക് ചെയ്യണം, 200 രൂപ ഡെപ്പോസിറ്റ് ച

## Falsely Flagged GENUINE Rows (2)

- `B2-TANG-007` [Tanglish] (messaging_app, scenario=`hard_negative:family_ordinary_money_request`, verdict=`PAUSE`, rules=`[]`): Appa bank pogum podhu time irundha Rs 2000 enaku anuppidunga , books vanganum.. avasaram illa indha week kulla anuppina podhum.amma kita sol
- `B2-TE-010` [Telugu] (messaging_app, scenario=`hard_negative:forwarded_warning_digital_arrest_otp`, verdict=`STOP`, rules=`['scam_rule:digital_arrest_impersonation', 'scam_rule:coercive_video_arrest']`): ఫార్వర్డ్: అందరికీ ముఖ్య సూచన. బ్యాంక్ లేదా పోలీసులు ఫోన్‌లో OTP అడగరు. 'డిజిటల్ అరెస్ట్' అనేది పూర్తిగా మోసం, పోలీసులు వీడియో కాల్‌లో ఎవరిన
