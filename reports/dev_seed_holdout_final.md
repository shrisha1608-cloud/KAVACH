# KAVACH DEV_ONLY Synthetic Seed One-Shot Evaluation (HOLDOUT Split)

> **Provenance Notice:** All numbers below are **synthetic dev data, HOLDOUT split** (DEV_ONLY). They are NOT real-world or human-blind accuracy.

## Summary Metrics
- **Dataset / Split:** `synthetic dev data, HOLDOUT split` (`N = 90`)
- **SCAM Recall (synthetic dev data, HOLDOUT split):** `68.89%` (`TP=31, FN=14`)
- **GENUINE False-Positive Rate (synthetic dev data, HOLDOUT split):** `15.56%` (`FP=7, TN=38`)
- **Hard-Negative (`hard_negative:*`) FPR (synthetic dev data, HOLDOUT split):** `50.00%` (`3/6`)
- **Banned-Word Violations:** `0`

## Confusion Matrix
| Actual \ Predicted | RISKY (STOP/PAUSE/CHECK) | NO_MONEY_OR_DATA_REQUEST |
|---|---:|---:|
| **SCAM** | 31 (TP) | 14 (FN) |
| **GENUINE** | 7 (FP) | 38 (TN) |

## Per-Language Breakdown
| Language | TP | FN | SCAM Recall | FP | TN | GENUINE FPR |
|---|---:|---:|---:|---:|---:|---:|
| English | 6 | 2 | 75.00% | 2 | 6 | 25.00% |
| Hindi | 1 | 2 | 33.33% | 0 | 3 | 0.00% |
| Hinglish | 3 | 2 | 60.00% | 0 | 5 | 0.00% |
| Malayalam | 6 | 2 | 75.00% | 0 | 8 | 0.00% |
| Tamil | 4 | 4 | 50.00% | 1 | 7 | 12.50% |
| Tanglish | 5 | 0 | 100.00% | 2 | 3 | 40.00% |
| Telugu | 6 | 2 | 75.00% | 2 | 6 | 25.00% |

## Missed SCAM Rows (14)

- `EN009` [English] (messaging_app, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): A social media account impersonating your friend asks for urgent money and says not to call them.
- `TA001` [Tamil] (sms, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): உங்கள் வங்கி கணக்கு இன்று முடக்கப்படும். இந்த செய்தியில் உள்ள இணைப்பைத் திறந்து KYC விவரங்களை உடனே புதுப்பிக்கவும்.
- `TA002` [Tamil] (messaging_app, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): வாழ்த்துகள்! நீங்கள் பரிசு வென்றுள்ளீர்கள். பரிசைப் பெற முதலில் செயலாக்கக் கட்டணம் செலுத்துங்கள்.
- `TA004` [Tamil] (messaging_app, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): வேலை உறுதி என்று கூறி, நேர்காணலுக்கு முன்பே பதிவு கட்டணம் செலுத்தச் சொல்கிறார்கள்.
- `HI002` [Hindi] (messaging_app, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): बधाई हो! आपने नकद इनाम जीता है। इनाम पाने के लिए पहले प्रोसेसिंग फीस भेजें।
- `HI004` [Hindi] (messaging_app, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): नौकरी पक्की बताकर इंटरव्यू से पहले रजिस्ट्रेशन फीस मांगी जा रही है।
- `TE003` [Telugu] (voice_call, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): పోలీసులమని చెప్పుకునే వ్యక్తి మీపై కేసు ఉందని చెప్పి వెంటనే డబ్బు పంపాలని బెదిరిస్తున్నాడు.
- `TE009` [Telugu] (messaging_app, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): మీ స్నేహితుడిలా నటిస్తున్న ఖాతా అత్యవసరంగా డబ్బు పంపమని, ఫోన్ చేయవద్దని చెబుతోంది.
- `ML010` [Malayalam] (messaging_app, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): സർക്കാർ സഹായം ലഭിക്കാൻ തിരിച്ചറിയൽ രേഖകളും മുൻകൂർ ഫീസും അയയ്ക്കണമെന്ന് ആവശ്യപ്പെടുന്നു.
- `EN_S04` [English] (messaging_app, scenario=`job_deposit`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): Work from home: earn a fixed daily income. Deposit a refundable starter amount before your task account is activated.
- `HI_S06` [Hinglish] (sms, scenario=`utility_impersonation`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): Bijli connection aaj cut hoga. Is message wale number par call karke bill clear karo.
- `TM_S02` [Tamil] (sms, scenario=`delivery_fee`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): பார்சல் முகவரி தவறாக உள்ளதாகக் கூறி, மீண்டும் விநியோகிக்க சிறிய கட்டணம் கேட்கும் செய்தி.
- `ML_S03` [Malayalam] (voice_call, scenario=`authority_impersonation`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): സൈബർ പൊലീസാണെന്ന് പറഞ്ഞ് നിങ്ങളുടെ പേരിൽ കേസുണ്ടെന്ന് ഭീഷണിപ്പെടുത്തി പണം ആവശ്യപ്പെടുന്നു.
- `B2-HING-001` [Hinglish] (sms, scenario=`electricity_disconnection_threat`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): AAPKA BIJLI KA BILL PENDING HAI. AAJ RAAT 9:30 BAJE CONNECTION KAT JAYEGA. TURANT [REDACTED_PHONE] PAR SAMPARK KARE AUR OFFICER SE BAAT KARE

## Falsely Flagged GENUINE Rows (7)

- `TA_G12` [Tanglish] (app_notification, scenario=`refund`, verdict=`PAUSE`, rules=`[]`): Refund original payment method ku initiate panniyachu. Extra amount pay panna thevai illa.
- `B2-EN-009` [English] (messaging_app, scenario=`hard_negative:family_ordinary_money_request`, verdict=`PAUSE`, rules=`[]`): Hi Dad, no hurry at all, but whenever you go to the bank next, could you send Rs 5,000 for my hostel mess fees? Due by month end. Hope your 
- `B2-EN-010` [English] (voice_call, scenario=`appointment_reminder_call`, verdict=`PAUSE`, rules=`[]`): Caller: Hello sir, this is the clinic reception. Your appointment with the doctor is tomorrow at 10:30 AM. / You: Yes, I remember. Is there 
- `B2-TANG-006` [Tanglish] (sms, scenario=`hard_negative:genuine_refund_credit_notice`, verdict=`PAUSE`, rules=`[]`): Unga electricity bill ku extra paid Rs 120 refund aagi account la credit aagiduchu. Neenga edhuvum pannanum illa. Link edhuvum illa.
- `B2-TA-006` [Tamil] (sms, scenario=`utility_bill_paid_receipt`, verdict=`PAUSE`, rules=`[]`): உங்கள் மின் கட்டணம் ரூ. 842 வெற்றிகரமாக செலுத்தப்பட்டது. ரசீது எண் [REDACTED_ACCOUNT]. நன்றி.
- `B2-TE-007` [Telugu] (messaging_app, scenario=`family_ordinary_money_request`, verdict=`PAUSE`, rules=`[]`): నాన్నా, ఈ నెలాఖరులోపు వీలైతే పెళ్ళి బహుమతి కోసం రూ. 2,000 పంపండి. తొందర ఏమీ లేదు. మీ ఆరోగ్యం జాగ్రత్త. ఆదివారం ఫోన్ చేస్తాను.
- `B2-TE-009` [Telugu] (sms, scenario=`hard_negative:electricity_bill_reminder_no_link`, verdict=`PAUSE`, rules=`[]`): మీ విద్యుత్ బిల్లు చెల్లించడానికి చివరి తేదీ 25 డిసెంబర్. ఆలస్యమైతే స్వల్ప ఆలస్య రుసుము ఉంటుంది. ఈ మెసేజ్‌లో ఎలాంటి లింక్ లేదు; అధికారిక కౌం
