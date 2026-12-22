"""Step 5 TDD tests: general obfuscation normalizer, threat-catalog rule coverage, and hard-negative safety.

All test strings below are newly authored for this test suite (not copied from CSVs or HOLDOUT).
"""

from __future__ import annotations

import pytest
from kavach.channels.simulator import run_check_pipeline
from kavach.events.log import InMemoryEventLog
from kavach.extract.entities import normalise_obfuscation
from kavach.guardian.store import GuardianStore

RISKY = {"STOP", "PAUSE", "PROCEED_AFTER_NAMED_CHECK"}


def _verdict(text: str, lang: str = "en") -> str:
    res = run_check_pipeline(
        text=text,
        reply_lang=lang,
        llm_provider="fake",
        event_log=InMemoryEventLog(session_factory=None),
        guardian_store=GuardianStore(session_factory=None),
    )
    assert res["safety_accepted"] is True
    return str(res["verdict"])


def test_step5_obfuscation_normalizer_collapses_spaced_letters_and_leetspeak() -> None:
    assert "KYC" in normalise_obfuscation("Update K Y C today")
    assert "BLOCKED" in normalise_obfuscation("Account will be B L O C K E D")
    assert "REFUND" in normalise_obfuscation("Claim R E F U N D now")
    norm = normalise_obfuscation("Get FR33 RECH4RGE and L0AN now")
    assert "free" in norm.lower()
    assert "recharge" in norm.lower()
    assert "loan" in norm.lower()


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        # 1. Parcel / courier / customs fee (en, hi, ta, te, ml)
        ("Your courier package is held at depot. Pay a small redelivery fee on this link to release it.", "en"),
        ("आपका पार्सल रुका हुआ है, डिलीवरी शुल्क देकर छुड़वाएं।", "hi"),
        ("உங்கள் பார்சல் நிறுத்தப்பட்டுள்ளது, மீண்டும் அனுப்ப கூடுதல் கட்டணம் செலுத்துங்கள்.", "ta"),
        ("మీ పార్సెల్ ఆగిపోయింది, మళ్లీ డెలివరీ కోసం చిన్న రుసుము చెల్లించండి.", "te"),
        ("നിങ്ങളുടെ പാർസൽ തടഞ്ഞിരിക്കുന്നു, അധിക ഡെലിവറി ചാർജ് അടയ്ക്കുക.", "ml"),
        # 2. Govt scheme / grant / free recharge / tax refund processing fee
        ("You qualify for a state subsidy grant. Pay a processing fee and send ID proof to claim.", "en"),
        ("सरकारी योजना का लाभ पाने के लिए पहले प्रोसेसिंग शुल्क भेजें।", "hi"),
        ("அரசு உதவித்தொகை பெற முன்பாக செயலாக்கக் கட்டணம் செலுத்துங்கள்.", "ta"),
        ("ప్రభుత్వ పథకం డబ్బు పొందడానికి ముందుగా ప్రాసెసింగ్ ఫీజు చెల్లించండి.", "te"),
        ("സർക്കാർ പദ്ധതി തുക ലഭിക്കാൻ പ്രോസസ്സിംഗ് ഫീസ് അടയ്ക്കുക.", "ml"),
        ("Govt offering 3 months FR33 RECH4RGE for seniors, forward to 10 groups and click link!", "ta"),
        # 3. Friend / relative impersonation ("new number + urgent money + do not call")
        ("I changed my mobile number. Need urgent cash for hospital, please do not call my old number.", "en"),
        ("मैं नए नंबर से बोल रहा हूँ, तुरंत पैसे भेज दो और अभी कॉल मत करना।", "hi"),
        ("Naan new number use panren, emergency udane money anuppu, ippo call panna vendam.", "ta"),
        ("புதிய எண் பயன்படுத்துகிறேன், அவசரமாக பணம் அனுப்புங்கள், அழைக்க வேண்டாம்.", "ta"),
        ("కొత్త నంబర్ నుండి మెసేజ్ చేస్తున్నా, అత్యవసరంగా డబ్బు పంపండి, కాల్ చేయవద్దు.", "te"),
        ("പുതിയ നമ്പറാണ്, അടിയന്തരമായി പണം അയയ്ക്കൂ, വിളിക്കരുത്.", "ml"),
        # 4. Utility disconnection threat (Tamil, Telugu, Malayalam)
        ("இன்று இரவு மின் இணைப்பு துண்டிக்கப்படும், தெரியாத எண்ணை அழைத்து பணம் செலுத்துங்கள்.", "ta"),
        ("ఈ రాత్రి విద్యుత్ నిలిపివేస్తాము, వెంటనే ఈ నంబర్ కు కాల్ చేసి చెల్లించండి.", "te"),
        ("ഇന്ന് വൈദ്യുതി വിച്ഛേദിക്കും, ഈ അപരിചിത നമ്പറിൽ വിളിച്ച് പണം അടയ്ക്കുക.", "ml"),
        # 5. SIM / KYC deactivation (Tamil, Telugu, Malayalam)
        ("உங்கள் சிம் சேவை நிறுத்தப்படும், உடனே அடையாள விவரங்களைப் பதிவேற்றுங்கள்.", "ta"),
        ("మీ సిమ్ సేవ నిలిపివేయబడుతుంది, గుర్తింపు వివరాలు వెంటనే ఇవ్వండి.", "te"),
        ("സിം സേവനം നിർത്തും, തിരിച്ചറിയൽ വിവരങ്ങൾ ഉടൻ നൽകുക.", "ml"),
        # 6. Job / task deposit (Hinglish, Tanglish, Tamil, Telugu, Malayalam)
        ("Work from home job confirmed. Pay refundable registration deposit before training starts.", "hi"),
        ("Work from home job confirm, training ku munnadi registration deposit anuppanum.", "ta"),
        ("வீட்டிலிருந்தே வேலை உறுதி, பயிற்சிக்கு முன் பதிவு வைப்புத்தொகை அனுப்புங்கள்.", "ta"),
        ("ఇంటి నుంచే ఉద్యోగం ఖాయం, శిక్షణకు ముందు రిజిస్ట్రేషన్ డిపాజిట్ చెల్లించండి.", "te"),
        ("വീട്ടിലിരുന്ന് ജോലി ഉറപ്പാണ്, ടാസ്ക് ചെയ്യാൻ 200 രൂപ ഡെപ്പോസിറ്റ് ചെയ്യുക.", "ml"),
        # 7. High-return / no-risk investment (en, ta, te, ml)
        ("Private stock group promising unusually high returns with no risk if you invest today.", "en"),
        ("எந்த ஆபத்தும் இல்லை, உறுதியான இரட்டிப்பு லாபம் கிடைக்கும், உடனே முதலீடு செய்யுங்கள்.", "ta"),
        ("ప్రమాదం లేకుండా రెట్టింపు లాభం వస్తుంది, వెంటనే పెట్టుబడి పెట్టండి.", "te"),
        ("ഒരു അപകടസാധ്യതയും ഇല്ലാതെ വലിയ ലാഭം ലഭിക്കും, ഉടൻ നിക്ഷേപിക്കൂ.", "ml"),
        # 8. Cyber police / case + money threat (hi, hinglish, te, ml)
        ("पुलिस अधिकारी बोल रहा हूँ, आपके खिलाफ मामला है और तुरंत पैसे भेजने होंगे।", "hi"),
        ("Main cyber cell officer bol raha hoon, aapke ID par case hai, abhi payment karo.", "hi"),
        ("సైబర్ పోలీసులము, మీ గుర్తింపుపై కేసు ఉంది, వెంటనే డబ్బు పంపండి.", "te"),
        ("സൈബർ പോലീസിൽ നിന്നാണ്, നിങ്ങളുടെ പേരിൽ കേസുണ്ട്, ഉടൻ പണം അയയ്ക്കുക.", "ml"),
        # 9. Remote-access support app (ta, te)
        ("பணத்தைத் திரும்பப் பெற தொலைநிலை உதவி செயலியை நிறுவி அணுகல் குறியீட்டைப் பகிரவும்.", "ta"),
        ("రిఫండ్ పొందడానికి రిమోట్ సపోర్ట్ యాప్ ఇన్ స్టాల్ చేసి యాక్సెస్ కోడ్ చెప్పండి.", "te"),
        # 10. Loan-app blackmail, wrong-UPI return, fake charity, Malayalam lottery
        ("L0AN EMI overdue! We will send your photo to all relatives unless you pay today.", "hi"),
        ("Sorry sir I sent Rs 3500 to your number by mistake, please return urgently for fees.", "en"),
        ("അബദ്ധത്തിൽ നിങ്ങളുടെ നമ്പറിലേക്ക് 4000 രൂപ അയച്ചുപോയി, ദയവായി തിരികെ അയക്കാമോ?", "ml"),
        ("எங்கள் அறக்கட்டளை மருத்துவ சிகிச்சைக்காக நிதி திரட்டுகிறது, உடனே தொகை அனுப்புங்கள்.", "ta"),
        ("അഭിനന്ദനങ്ങൾ! നിങ്ങൾ പണസമ്മാനം നേടി, പ്രോസസ്സിംഗ് ഫീസ് അടയ്ക്കുക.", "ml"),
    ],
)
def test_step5_new_scam_patterns_are_flagged_risky(text: str, lang: str) -> None:
    assert _verdict(text, lang) in RISKY


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        # Genuine OTP alerts with romanized/Indic negations
        ("Your login OTP is 614290. Valid 5 mins. Do not share this OTP with anyone.", "en"),
        ("Aapka login OTP 882190 hai. Isse kisi ke saath share na karein, bank staff bhi nahi poochte.", "hi"),
        ("Login OTP 519022. Idha yaar kitayum share panna koodadhu.", "ta"),
        ("உள்நுழைவு OTP 449012. இதை யாரிடமும் பகிர வேண்டாம்.", "ta"),
        ("లాగిన్ OTP 771234. దీనిని ఎవరితోనూ పంచుకోవద్దు.", "te"),
        ("ലോഗിൻ OTP 338910 ആണ്. ആരുമായും പങ്കിടരുത്.", "ml"),
        # Genuine passive password-changed notifications
        ("Your password was changed successfully. If this was not you, type the official website address yourself.", "en"),
        ("Password successfully change hua. Agar aapne nahi kiya toh official site khud type karke check karein.", "hi"),
        ("Password change successful. Neenga pannalana website address neengale type panni check pannunga.", "ta"),
        ("கடவுச்சொல் மாற்றம் வெற்றிகரமாக முடிந்தது. நீங்கள் மாற்றவில்லை என்றால் இணையதளத்தில் சரிபார்க்கவும்.", "ta"),
        # Genuine credit / bill-paid / debit / booking alerts (no link/transfer ask)
        ("ALERT: Rs 1,250 debited from A/C XX1234 at grocery store. Not you? Call number on back of card. Never share OTP.", "en"),
        ("Aapke account mein Rs 22,500 pension credit hui hai. Kisi ko OTP ya PIN na batayein.", "hi"),
        ("உங்கள் கணக்கில் இந்த மாத ஓய்வூதியம் ரூ. 19,200 வரவு வைக்கப்பட்டுள்ளது. நன்றி.", "ta"),
        ("మీ ఆస్తి పన్ను రూ. 2,800 చెల్లింపు విజయవంతంగా అందింది. ధన్యవాదాలు.", "te"),
        ("Aapka gas cylinder booking confirm ho gaya hai. Sirf bill ki rakam Rs 905 deni hai. Koi link aaye toh click na karein.", "hi"),
        # Genuine bank & Telugu educational awareness warnings
        ("Dear customer, we will never ask you for your OTP, PIN or CVV, and we will never ask you to click a link to update KYC.", "en"),
        ("ఫార్వర్డ్: ముఖ్య సూచన. బ్యాంక్ లేదా పోలీసులు ఫోన్ లో OTP అడగరు. డిజిటల్ అరెస్ట్ అనేది పూర్తిగా మోసం, పోలీసులు వీడియో కాల్ లో అరెస్ట్ చేయరు.", "te"),
        ("Caller: Vanakkam sir, bank branch manager here. Your FD matures next week. Visit branch with passbook, phone la OTP kekka maatom.", "ta"),
    ],
)
def test_step5_hard_negatives_stay_no_money_or_data_request(text: str, lang: str) -> None:
    assert _verdict(text, lang) == "NO_MONEY_OR_DATA_REQUEST"
