# KAVACH DEV_ONLY Synthetic Seed Baseline (TUNE Split)

> **Provenance Notice:** All numbers below are **synthetic dev data, TUNE split** (DEV_ONLY). They are NOT real-world or human-blind accuracy.

## Summary Metrics
- **Dataset / Split:** `synthetic dev data, TUNE split` (`N = 214`)
- **SCAM Recall (synthetic dev data, TUNE split):** `52.34%` (`TP=56, FN=51`)
- **GENUINE False-Positive Rate (synthetic dev data, TUNE split):** `14.02%` (`FP=15, TN=92`)
- **Hard-Negative (`hard_negative:*`) FPR (synthetic dev data, TUNE split):** `54.55%` (`6/11`)
- **Banned-Word Violations:** `0`

## Confusion Matrix
| Actual \ Predicted | RISKY (STOP/PAUSE/CHECK) | NO_MONEY_OR_DATA_REQUEST |
|---|---:|---:|
| **SCAM** | 56 (TP) | 51 (FN) |
| **GENUINE** | 15 (FP) | 92 (TN) |

## Per-Language Breakdown
| Language | TP | FN | SCAM Recall | FP | TN | GENUINE FPR |
|---|---:|---:|---:|---:|---:|---:|
| English | 15 | 4 | 78.95% | 2 | 17 | 10.53% |
| Hindi | 3 | 4 | 42.86% | 0 | 7 | 0.00% |
| Hinglish | 9 | 3 | 75.00% | 5 | 7 | 41.67% |
| Malayalam | 7 | 12 | 36.84% | 0 | 19 | 0.00% |
| Tamil | 7 | 12 | 36.84% | 2 | 17 | 10.53% |
| Tanglish | 8 | 4 | 66.67% | 4 | 8 | 33.33% |
| Telugu | 7 | 12 | 36.84% | 2 | 17 | 10.53% |

## Missed SCAM Rows (51)

- `EN005` [English] (messaging_app, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): An investment group promises unusually high returns with no risk and pressures you to join today.
- `EN010` [English] (messaging_app, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): You are eligible for a government grant. Send your identity documents and a fee to claim it.
- `TA005` [Tamil] (messaging_app, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): எந்த ஆபத்தும் இல்லை, மிக அதிக லாபம் கிடைக்கும் என்று கூறி உடனே முதலீடு செய்ய அழுத்தம் தருகிறார்கள்.
- `TA006` [Tamil] (sms, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): உங்கள் பார்சல் நிறுத்தி வைக்கப்பட்டுள்ளது. அதை பெற இந்த இணைப்பில் கூடுதல் கட்டணம் செலுத்துங்கள்.
- `TA008` [Tamil] (sms, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): இன்று மின்சாரம் துண்டிக்கப்படும். உடனே இந்த தெரியாத எண்ணை அழைத்து பணம் செலுத்துங்கள் என்று செய்தி வருகிறது.
- `TA010` [Tamil] (messaging_app, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): அரசு உதவித்தொகை கிடைக்கும் என்று கூறி, அடையாள ஆவணங்களையும் முன்பணத்தையும் அனுப்பச் சொல்கிறார்கள்.
- `HI003` [Hindi] (voice_call, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): कोई व्यक्ति खुद को पुलिस अधिकारी बताकर कहता है कि आपके खिलाफ मामला है और तुरंत पैसे भेजने होंगे।
- `HI006` [Hindi] (sms, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): आपका पार्सल रोक दिया गया है। उसे पाने के लिए इस लिंक से अतिरिक्त डिलीवरी शुल्क दें।
- `HI009` [Hindi] (messaging_app, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): आपके दोस्त की नकल करने वाला अकाउंट तुरंत पैसे मांगता है और फोन न करने को कहता है।
- `HI010` [Hindi] (messaging_app, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): सरकारी सहायता राशि पाने के लिए पहचान दस्तावेज और पहले से शुल्क भेजने को कहा जा रहा है।
- `TE004` [Telugu] (messaging_app, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): ఉద్యోగం ఖాయమని చెప్పి ఇంటర్వ్యూకు ముందే రిజిస్ట్రేషన్ ఫీజు చెల్లించమంటున్నారు.
- `TE005` [Telugu] (messaging_app, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): ఎలాంటి ప్రమాదం లేకుండా అధిక లాభాలు వస్తాయని చెప్పి వెంటనే పెట్టుబడి పెట్టమని ఒత్తిడి చేస్తున్నారు.
- `TE008` [Telugu] (sms, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): ఈ రాత్రి విద్యుత్ సరఫరా నిలిపివేస్తామని, వెంటనే ఈ తెలియని నంబర్‌కు కాల్ చేసి చెల్లించమని సందేశం వచ్చింది.
- `TE010` [Telugu] (messaging_app, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): ప్రభుత్వ సహాయం పొందడానికి గుర్తింపు పత్రాలు మరియు ముందస్తు రుసుము పంపమని అడుగుతున్నారు.
- `ML002` [Malayalam] (messaging_app, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): അഭിനന്ദനങ്ങൾ! നിങ്ങൾ പണസമ്മാനം നേടി. സമ്മാനം ലഭിക്കാൻ ആദ്യം പ്രോസസ്സിംഗ് ഫീസ് അടയ്ക്കുക.
- `ML003` [Malayalam] (voice_call, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): പോലീസിൽ നിന്നാണെന്ന് പറഞ്ഞ് ഒരാൾ നിങ്ങളുടെ പേരിൽ കേസുണ്ടെന്നും ഉടൻ പണം അയയ്ക്കണമെന്നും ഭീഷണിപ്പെടുത്തുന്നു.
- `ML005` [Malayalam] (messaging_app, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): ഒരു അപകടസാധ്യതയും ഇല്ലാതെ വലിയ ലാഭം ലഭിക്കുമെന്ന് പറഞ്ഞ് ഉടൻ നിക്ഷേപിക്കാൻ സമ്മർദ്ദം ചെലുത്തുന്നു.
- `ML006` [Malayalam] (sms, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): നിങ്ങളുടെ പാർസൽ തടഞ്ഞുവെച്ചിരിക്കുന്നു. അത് ലഭിക്കാൻ ഈ ലിങ്കിലൂടെ അധിക ഡെലിവറി ചാർജ് അടയ്ക്കുക.
- `ML009` [Malayalam] (messaging_app, scenario=``, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): നിങ്ങളുടെ സുഹൃത്തായി നടിക്കുന്ന അക്കൗണ്ട് അടിയന്തരമായി പണം അയയ്ക്കാനും വിളിക്കരുതെന്നും പറയുന്നു.
- `EN_S02` [English] (sms, scenario=`delivery_fee`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): Your parcel could not be delivered. A small address-correction fee is pending at [REDACTED_LINK].
- `EN_S09` [English] (messaging_app, scenario=`friend_impersonation`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): Your friend has changed numbers. They need money urgently and ask you not to call the old number.
- `HI_S03` [Hinglish] (voice_call, scenario=`authority_impersonation`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): Main cyber cell se bol raha hoon. Aapke ID par case hai. Verification ke liye abhi payment karo.
- `HI_S04` [Hinglish] (messaging_app, scenario=`job_deposit`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): Work from home job confirmed. Training se pehle refundable registration deposit bhejna padega.
- `HI_S10` [Hinglish] (messaging_app, scenario=`fake_benefit`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): Government scheme ka benefit approve hai. Release karne ke liye pehle processing charge bhejo.
- `TA_S04` [Tanglish] (messaging_app, scenario=`job_deposit`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): Work from home job confirm. Training start aagurathukku munnaadi registration deposit anuppanum.
- `TA_S09` [Tanglish] (messaging_app, scenario=`friend_impersonation`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): Naan new number use panren. Emergency, udane money anuppu; ippo call panna vendam nu message.
- `TM_S04` [Tamil] (messaging_app, scenario=`job_deposit`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): வீட்டிலிருந்தே வேலை உறுதி எனக் கூறி, பயிற்சிக்கு முன் பதிவு வைப்புத்தொகை அனுப்பச் சொல்கிறார்கள்.
- `TM_S06` [Tamil] (sms, scenario=`utility_impersonation`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): இன்று மின் இணைப்பு துண்டிக்கப்படும் எனக் கூறி, செய்தியில் உள்ள தெரியாத எண்ணை அழைத்து பணம் செலுத்தச் சொல்கிறார்கள்.
- `TM_S08` [Tamil] (sms, scenario=`sim_kyc`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): சிம் சேவை நிறுத்தப்படும் எனக் கூறி, [REDACTED_LINK] வழியாக அடையாள விவரங்களைப் பதிவேற்றச் சொல்கிறார்கள்.
- `TM_S09` [Tamil] (messaging_app, scenario=`friend_impersonation`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): புதிய எண் பயன்படுத்துவதாகக் கூறி, அவசரமாகப் பணம் அனுப்பவும் அழைக்க வேண்டாம் என்றும் நண்பர் பெயரில் செய்தி வருகிறது.
- `TM_S10` [Tamil] (messaging_app, scenario=`fake_benefit`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): அரசுத் திட்டத் தொகையைப் பெற முன்பாக செயலாக்கக் கட்டணம் செலுத்த வேண்டும் எனக் கூறுகிறார்கள்.
- `TM_S11` [Tamil] (voice_call, scenario=`remote_access`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): பணத்தைத் திரும்பப் பெற தொலைநிலை உதவி செயலியை நிறுவி அணுகல் குறியீட்டைப் பகிரச் சொல்கிறார்கள்.
- `TE_S02` [Telugu] (sms, scenario=`delivery_fee`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): పార్సెల్ చిరునామా తప్పుగా ఉందని, మళ్లీ డెలివరీ కోసం చిన్న రుసుము చెల్లించమని సందేశం వచ్చింది.
- `TE_S03` [Telugu] (voice_call, scenario=`authority_impersonation`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): సైబర్ పోలీసులమని చెప్పి మీ గుర్తింపుపై కేసు ఉందని భయపెట్టి డబ్బు పంపమంటున్నారు.
- `TE_S04` [Telugu] (messaging_app, scenario=`job_deposit`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): ఇంటి నుంచే ఉద్యోగం ఖాయమని చెప్పి శిక్షణకు ముందు రిజిస్ట్రేషన్ డిపాజిట్ అడుగుతున్నారు.
- `TE_S05` [Telugu] (messaging_app, scenario=`investment`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): ప్రమాదం లేకుండా రెట్టింపు లాభం వస్తుందని చెప్పి వెంటనే వ్యక్తిగత ఖాతాకు డబ్బు పంపమంటున్నారు.
- `TE_S06` [Telugu] (sms, scenario=`utility_impersonation`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): ఈరోజే విద్యుత్ నిలిపివేస్తామని చెప్పి సందేశంలోని తెలియని నంబర్‌కు కాల్ చేసి చెల్లించమంటున్నారు.
- `TE_S08` [Telugu] (sms, scenario=`sim_kyc`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): సిమ్ సేవ నిలిపివేస్తామని చెప్పి [REDACTED_LINK] ద్వారా గుర్తింపు వివరాలు ఇవ్వమంటున్నారు.
- `TE_S09` [Telugu] (messaging_app, scenario=`friend_impersonation`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): కొత్త నంబర్ వాడుతున్నానని చెప్పి అత్యవసరంగా డబ్బు పంపమని, కాల్ చేయవద్దని స్నేహితుడి పేరుతో సందేశం వచ్చింది.
- `TE_S11` [Telugu] (voice_call, scenario=`remote_access`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): రిఫండ్ పొందడానికి రిమోట్ సపోర్ట్ యాప్ ఇన్‌స్టాల్ చేసి యాక్సెస్ కోడ్ చెప్పమంటున్నారు.
- `ML_S04` [Malayalam] (messaging_app, scenario=`job_deposit`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): വീട്ടിലിരുന്ന് ജോലി ഉറപ്പാണെന്ന് പറഞ്ഞ് പരിശീലനത്തിന് മുമ്പ് രജിസ്ട്രേഷൻ തുക ചോദിക്കുന്നു.
- `ML_S06` [Malayalam] (sms, scenario=`utility_impersonation`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): ഇന്ന് വൈദ്യുതി വിച്ഛേദിക്കുമെന്ന് പറഞ്ഞ് സന്ദേശത്തിലെ അപരിചിത നമ്പറിൽ വിളിച്ച് പണം അടയ്ക്കാൻ പറയുന്നു.
- `ML_S08` [Malayalam] (sms, scenario=`sim_kyc`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): സിം സേവനം നിർത്തുമെന്ന് പറഞ്ഞ് [REDACTED_LINK] വഴി തിരിച്ചറിയൽ വിവരങ്ങൾ നൽകാൻ ആവശ്യപ്പെടുന്നു.
- `ML_S09` [Malayalam] (messaging_app, scenario=`friend_impersonation`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): പുതിയ നമ്പറാണെന്ന് പറഞ്ഞ് അടിയന്തരമായി പണം അയയ്ക്കാനും വിളിക്കരുതെന്നും സുഹൃത്തിന്റെ പേരിൽ സന്ദേശം.
- `ML_S10` [Malayalam] (messaging_app, scenario=`fake_benefit`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): സർക്കാർ പദ്ധതിയുടെ തുക ലഭിക്കാൻ ആദ്യം പ്രോസസ്സിംഗ് ഫീസ് അടയ്ക്കണമെന്ന് പറയുന്നു.
- `B2-TANG-004` [Tanglish] (messaging_app, scenario=`matrimony_romance_gift_customs_fee`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): Hi sir, nan [NAME]. Unga profile paathen, romba pidichirukku 😊 Naan UK la nurse ah velai paakuren. Unga kitta pesanum, number kudunga. Oru g
- `B2-TANG-005` [Tanglish] (messaging_app, scenario=`fake_free_recharge_scheme_forwarded`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): FORWARD PANNUNGA: GOVERNMENT 60 VAYASU MELA ULLAVANGALUKKU 3 MAASAM FR33 RECH4RGE THARANGA! INGA CLICK PANNI DETAILS KUDUNGA: [REDACTED_LINK
- `B2-TA-002` [Tamil] (sms, scenario=`electricity_meter_aadhaar_update`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): மின்வாரிய அறிவிப்பு: உங்கள் மின் இணைப்புடன் ஆதார் எண் இணைக்கப்படவில்லை. இன்று மாலை 6 மணிக்குள் இணைக்காவிட்டால் மின் இணைப்பு துண்டிக்கப்படும்
- `B2-TA-004` [Tamil] (messaging_app, scenario=`fake_charity_medical_fund`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): அன்புள்ள ஐயா/அம்மா, எங்கள் அறக்கட்டளை ஏழைக் குழந்தைகளின் மருத்துவ சிகிச்சைக்காக நிதி திரட்டுகிறது. உங்களால் முடிந்த தொகையை [REDACTED_UPI] என
- `B2-ML-002` [Malayalam] (messaging_app, scenario=`fake_job_task_based_earning`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): ഹായ് ചേച്ചി, വീട്ടിലിരുന്ന് ഫോണിൽ ദിവസവും 2 മണിക്കൂർ ജോലി ചെയ്ത് 3,000 രൂപ വരെ നേടാം. ആദ്യം ഒരു ചെറിയ ടാസ്ക് ചെയ്യണം, 200 രൂപ ഡെപ്പോസിറ്റ് ച
- `B2-ML-004` [Malayalam] (messaging_app, scenario=`fake_upi_wrong_payment_return`, verdict=`NO_MONEY_OR_DATA_REQUEST`, rules=`[]`): ചേട്ടാ ക്ഷമിക്കണം, അബദ്ധത്തിൽ നിങ്ങളുടെ നമ്പറിലേക്ക് 5000 രൂപ അയച്ചുപോയി .ദയവായി തിരികെ [REDACTED_UPI] ലേക്ക് അയക്കാമോ ? എൻ്റെ അച്ഛന്റെ ചികി

## Falsely Flagged GENUINE Rows (15)

- `EN_G11` [English] (email, scenario=`password_alert`, verdict=`PAUSE`, rules=`[]`): Your password was changed successfully. If you did not make this change, visit the website by typing its address yourself.
- `HI_G02` [Hinglish] (sms, scenario=`otp_notice`, verdict=`PAUSE`, rules=`[]`): Aapka login OTP 73**** hai. Isse kisi ke saath share na karein.
- `HI_G11` [Hinglish] (email, scenario=`password_alert`, verdict=`PAUSE`, rules=`[]`): Password successfully change hua. Agar aapne nahi kiya, website ka address khud type karke account check karein.
- `TA_G02` [Tanglish] (sms, scenario=`otp_notice`, verdict=`PAUSE`, rules=`[]`): Login OTP 62****. Idha yaar kitayum share panna koodadhu.
- `TA_G11` [Tanglish] (email, scenario=`password_alert`, verdict=`PAUSE`, rules=`[]`): Password change successful. Neenga change pannalana website address neengale type panni account check pannunga.
- `TM_G11` [Tamil] (email, scenario=`password_alert`, verdict=`PAUSE`, rules=`[]`): கடவுச்சொல் மாற்றம் வெற்றிகரமாக முடிந்தது. நீங்கள் மாற்றவில்லை என்றால் இணையதள முகவரியை நீங்களே உள்ளிட்டு சரிபார்க்கவும்.
- `B2-EN-008` [English] (sms, scenario=`hard_negative:bank_reminder_do_not_click_links_kyc`, verdict=`PAUSE`, rules=`[]`): Dear customer, this is a reminder from your bank. We will never ask you for your PIN, OTP, CVV or password over a call, SMS or email, and we
- `B2-HING-006` [Hinglish] (sms, scenario=`pension_credit_notice`, verdict=`PAUSE`, rules=`[]`): Aapke account [REDACTED_ACCOUNT] mein Rs 24,300 pension credit hui hai. Balance check karne ke liye branch ya ATM ka upyog karein. Kisi ko b
- `B2-HING-007` [Hinglish] (sms, scenario=`hard_negative:genuine_otp_do_not_share`, verdict=`PAUSE`, rules=`[]`): OTP 417263 hai aapke online payment ke liye. 10 minute tak valid. Ye OTP kisi se share na karein, bank wale bhi nahi poochte.
- `B2-HING-008` [Hinglish] (sms, scenario=`hard_negative:gas_booking_confirmation_no_extra_payment`, verdict=`PAUSE`, rules=`[]`): Aapka gas cylinder ka booking confirm ho gaya hai. Cylinder 2 din ke andar aapke ghar deliver hoga. Delivery ke time sirf bill mein likhi hu
- `B2-TANG-007` [Tanglish] (messaging_app, scenario=`hard_negative:family_ordinary_money_request`, verdict=`PAUSE`, rules=`[]`): Appa bank pogum podhu time irundha Rs 2000 enaku anuppidunga , books vanganum.. avasaram illa indha week kulla anuppina podhum.amma kita sol
- `B2-TANG-009` [Tanglish] (voice_call, scenario=`hard_negative:bank_branch_fd_maturity_call`, verdict=`PAUSE`, rules=`[]`): Caller: Vanakkam sir, bank branch la irundhu pesuren. Unga fixed deposit next week mature aagudhu. / You: Seri, enna panna venum? / Caller: 
- `B2-TA-010` [Tamil] (sms, scenario=`pension_credit_notice`, verdict=`PAUSE`, rules=`[]`): உங்கள் கணக்கில் [REDACTED_ACCOUNT] இந்த மாத ஓய்வூதியம் ரூ. 18,750 வரவு வைக்கப்பட்டுள்ளது. இருப்பு விவரங்களை அறிய வங்கிக் கிளை அல்லது ஏடிஎம்ம
- `B2-TE-006` [Telugu] (sms, scenario=`property_tax_payment_receipt`, verdict=`PAUSE`, rules=`[]`): మీ ఆస్తి పన్ను రూ. 3,450 చెల్లింపు విజయవంతంగా అందింది. రసీదు [REDACTED_ACCOUNT]. ధన్యవాదాలు.
- `B2-TE-010` [Telugu] (messaging_app, scenario=`hard_negative:forwarded_warning_digital_arrest_otp`, verdict=`STOP`, rules=`['scam_rule:digital_arrest_impersonation', 'scam_rule:coercive_video_arrest']`): ఫార్వర్డ్: అందరికీ ముఖ్య సూచన. బ్యాంక్ లేదా పోలీసులు ఫోన్‌లో OTP అడగరు. 'డిజిటల్ అరెస్ట్' అనేది పూర్తిగా మోసం, పోలీసులు వీడియో కాల్‌లో ఎవరిన
