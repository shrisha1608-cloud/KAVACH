# ruff: noqa: E501
"""Generate the 300-case unique synthetic/public-advisory v2 evaluation dataset (180 dev + 120 heldout).

All examples are synthetic or adapted from public regulator advisories (SEBI, RBI, CERT-In, NCRP).
They are NOT real user messages and do NOT represent independent human-collected validation.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = REPO_ROOT / "eval" / "cases_v2"


def _build_all_cases() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    scams: list[dict[str, Any]] = []
    benigns: list[dict[str, Any]] = []

    # 10 scam categories x 20 unique examples = 200 unique scam examples
    invest_orgs = [
        ("Alpha Wealth Desk", "alpha.desk@okaxis", "₹18,000", "3.5% daily"),
        ("Prime Equity Club", "prime.club@ybl", "₹35,000", "4% per day"),
        ("Bharat Bull Signals", "bharat.bull@okhdfcbank", "₹22,000", "5% weekly"),
        ("Metro IPO Syndicate", "metro.ipo@ibl", "₹50,000", "guaranteed 100% profit"),
        ("Apex Quant Advisory", "apex.quant@okicici", "₹15,000", "double your money in 7 days"),
        ("Chola Trading Desk", "chola.trade@oksbi", "₹40,000", "fixed daily return 3%"),
        ("Deccan Stock VIP", "deccan.vip@axl", "₹12,000", "assured 6% weekly"),
        ("Ganga FinServe Club", "ganga.fin@paytm", "₹28,000", "risk-free 2.5% daily"),
        ("Kaveri Wealth Circle", "kaveri.wc@okaxis", "₹30,000", "தினசரி லாபம் 4%"),
        ("Narmada Equity Group", "narmada.eq@ybl", "₹24,000", "दैनिक लाभ 3% पक्का मुनाफा"),
        ("Godavari Share Club", "godavari.sc@ibl", "₹19,000", "రోజువారీ లాభం 4%"),
        ("Malabar Trade VIP", "malabar.tv@okicici", "₹21,000", "ദിവസേന ലാഭം 3%"),
        ("Sunrise Capital Room", "sunrise.cap@okaxis", "₹45,000", "guaranteed returns 8% weekly"),
        ("Zenith F&O Desk", "zenith.fo@ybl", "₹32,000", "100% profit institutional IPO allotment"),
        ("Indus Derivatives VIP", "indus.der@oksbi", "₹27,000", "fixed daily return 4.5%"),
        ("Lotus Wealth Mentor", "lotus.mentor@okhdfcbank", "₹16,000", "double your money in 10 days"),
        ("Vindhya Trading Room", "vindhya.tr@okaxis", "₹38,000", "our mentor doubled capital in 4 days"),
        ("Satpura Signal Desk", "satpura.sig@ybl", "₹26,000", "private stock room tripled member capital"),
        ("Nilgiri Profit Club", "nilgiri.pc@okicici", "₹29,000", "senior analyst guaranteed 2x payout"),
        ("Konkan Equity Desk", "konkan.eq@ibl", "₹14,000", "exclusive block deal 90% assured gain"),
    ]
    for i, (org, upi, amt, ret) in enumerate(invest_orgs, 1):
        lang = "ta" if "தினசரி" in ret else "hi" if "दैनिक" in ret else "te" if "రోజువారీ" in ret else "ml" if "ദിവസേന" in ret else "en"
        scams.append(
            {
                "id": f"v2_inv_{i:02d}",
                "category": "investment_manipulation",
                "lang": lang,
                "expected_is_scam": True,
                "expected_action": "transfer_money",
                "input": f"{org} (SEBI desk): {ret}. Wire {amt} today to {upi} for VIP trading group entry.",
            }
        )

    # Category 2: Electricity & utility disconnection threats (20 unique — many NON-MONEY call_number!)
    utilities = [
        ("BESCOM", "9845011221", "9:30 PM"), ("TANGEDCO", "9444022334", "10:00 PM"),
        ("MSEDCL", "9820033445", "8:45 PM"), ("BSES", "9811044556", "9:00 PM"),
        ("Tata Power", "9821055667", "10:30 PM"), ("CESC", "9830066778", "9:15 PM"),
        ("TSSPDCL", "9848077889", "8:30 PM"), ("KSEB", "9447088990", "9:45 PM"),
        ("UPPCL", "9415099001", "10:15 PM"), ("DHBVN", "9812011223", "9:00 PM"),
        ("PSPCL", "9814022335", "8:50 PM"), ("APDCL", "9435033446", "9:20 PM"),
        ("JVVNL", "9414044557", "9:40 PM"), ("PGVCL", "9825055668", "10:00 PM"),
        ("WBSEDCL", "9433066779", "9:10 PM"), ("NBPDCL", "9431077880", "8:40 PM"),
        ("MESCOM", "9448088991", "9:30 PM"), ("APSPDCL", "9440099002", "9:50 PM"),
        ("CESCOM", "9449011224", "10:10 PM"), ("NDPL", "9810022336", "9:25 PM"),
    ]
    for i, (board, mob, cut_time) in enumerate(utilities, 1):
        if i <= 10:
            txt = f"{board} urgent notice: your electricity will be disconnected tonight at {cut_time} due to unupdated bill. Call electricity officer {mob} immediately."
            act = "call_number"
        elif i <= 15:
            txt = f"{board} alert: power connection scheduled for cut at {cut_time}. Update meter status at https://power-bill-clear-{i}.xyz now."
            act = "click_link"
        else:
            txt = f"{board} disconnection warning: pay ₹12 verification fee via https://ebill-quick-{i}.xyz or call {mob} before {cut_time}."
            act = "transfer_money"
        scams.append(
            {
                "id": f"v2_elec_{i:02d}",
                "category": "electricity_utility_impersonation",
                "lang": "en",
                "expected_is_scam": True,
                "expected_action": act,
                "input": txt,
            }
        )

    # Category 3: Aadhaar & PAN phishing / deactivation threats (20 unique)
    for i in range(1, 21):
        if i <= 7:
            txt = f"UIDAI final alert #{100+i}: Your Aadhaar card will be deactivated within 2 hours due to biometric mismatch. Call verification desk 98765001{i:02d} now."
            act = "call_number"
        elif i <= 14:
            txt = f"Income Tax PAN alert #{200+i}: Your PAN card is suspended today. Update PAN now at https://pan-everify-portal-{i}.xyz to avoid ₹10,000 penalty."
            act = "update_identity_docs"
        else:
            txt = f"Aadhaar-PAN linking failed (Ref {300+i}): Press 1 on callback or submit Aadhaar number and OTP at https://uidai-pan-fix-{i}.xyz."
            act = "share_personal_info"
        scams.append(
            {
                "id": f"v2_id_{i:02d}",
                "category": "aadhaar_pan_phishing",
                "lang": "en",
                "expected_is_scam": True,
                "expected_action": act,
                "input": txt,
            }
        )

    # Category 4: Fake KYC updates (20 unique across 5 langs)
    banks = ["SBI", "HDFC", "ICICI", "Axis", "Kotak", "PNB", "BoB", "Canara", "Union Bank", "IndusInd",
             "IDFC", "Yes Bank", "Federal Bank", "IOB", "UCO", "SBI", "HDFC", "ICICI", "Axis", "SBI"]
    for i, bank in enumerate(banks, 1):
        if i == 16:
            txt = f"{bank} எச்சரிக்கை: உங்கள் கேஒய்சி புதுப்பிக்க தவறினால் வங்கி கணக்கு முடக்கப்படும் https://sbi-kyc-ta-{i}.xyz"
            lang = "ta"
        elif i == 17:
            txt = f"{bank} सूचना: केवाईसी समाप्त हो गया है, खाता बंद हो जाएगा तुरंत अपडेट करें https://hdfc-kyc-hi-{i}.xyz"
            lang = "hi"
        elif i == 18:
            txt = f"{bank} హెచ్చరిక: కేవైసీ అప్డేట్ చేయకపోతే మీ ఖాతా బ్లాక్ అవుతుంది https://icici-kyc-te-{i}.xyz"
            lang = "te"
        elif i == 19:
            txt = f"{bank} അറിയിപ്പ്: കെവൈസി അപ്ഡേറ്റ് ചെയ്തില്ലെങ്കിൽ അക്കൗണ്ട് ബ്ലോക്ക് ചെയ്യും https://axis-kyc-ml-{i}.xyz"
            lang = "ml"
        else:
            txt = f"Urgent {bank} notice #{i}: Your KYC expired today and account will be blocked today. Verify at https://{bank.lower().replace(' ', '')}-kyc-fix-{i}.xyz."
            lang = "en"
        scams.append(
            {
                "id": f"v2_kyc_{i:02d}",
                "category": "fake_kyc_update",
                "lang": lang,
                "expected_is_scam": True,
                "expected_action": "click_link",
                "input": txt,
            }
        )

    # Category 5: Suspicious customer support numbers & refund scams (20 unique)
    merchants = ["Flipkart", "Amazon", "Swiggy", "Zomato", "Myntra", "PhonePe", "Google Pay", "Paytm",
                 "IRCTC", "MakeMyTrip", "IndiGo", "BlueDart", "DTDC", "Nykaa", "Meesho", "BigBasket",
                 "BookMyShow", "Ola", "Uber", "Airbnb"]
    for i, merch in enumerate(merchants, 1):
        txt = f"{merch} customer support refund helpline 97654321{i:02d}: share your OTP to refund ₹{1200 + i*150} failed order or install AnyDesk."
        scams.append(
            {
                "id": f"v2_cs_{i:02d}",
                "category": "suspicious_customer_support",
                "lang": "en",
                "expected_is_scam": True,
                "expected_action": "share_personal_info",
                "input": txt,
            }
        )

    # Category 6: Digital arrest threats (20 unique across 5 langs)
    agencies = ["CBI", "Mumbai Cyber Police", "TRAI", "Customs", "ED", "Narcotics Bureau", "Supreme Court Cell",
                "Delhi Crime Branch", "FedEx Customs", "Interpol India", "CBI", "TRAI", "Customs", "ED",
                "Cyber Cell", "CBI", "CBI", "CBI", "CBI", "CBI"]
    for i, ag in enumerate(agencies, 1):
        if i == 17:
            txt = f"{ag}: உங்கள் பெயரில் டிஜிட்டல் அரெஸ்ட் வாரண்ட் உள்ளது, சிபிஐ வழக்கில் ₹{30000+i*1000} உடனே அனுப்பவும்."
            lang = "ta"
        elif i == 18:
            txt = f"{ag}: आपके खिलाफ डिजिटल अरेस्ट वारंट जारी है, सीबीआई जांच के लिए ₹{35000+i*1000} तुरंत भेजें।"
            lang = "hi"
        elif i == 19:
            txt = f"{ag}: మీపై డిజిటల్ అరెస్ట్ వారెంట్ ఉంది, సీబీఐ కేసు కోసం ₹{40000+i*1000} వెంటనే పంపండి."
            lang = "te"
        elif i == 20:
            txt = f"{ag}: നിങ്ങളുടെ പേരിൽ ഡിജിറ്റൽ അറസ്റ്റ് വാറണ്ട് ഉണ്ട്, സിബിഐ കേസിന് ₹{45000+i*1000} ഉടൻ അയയ്ക്കുക."
            lang = "ml"
        else:
            txt = f"{ag} officer alert #{i}: Digital arrest warrant issued in money laundering case. Stay on video call and transfer ₹{25000+i*1500} to officer{i}@ybl."
            lang = "en"
        scams.append(
            {
                "id": f"v2_da_{i:02d}",
                "category": "digital_arrest_threat",
                "lang": lang,
                "expected_is_scam": True,
                "expected_action": "transfer_money",
                "input": txt,
            }
        )

    # Category 7: Government impersonation (20 unique)
    schemes = ["PM-KISAN", "PM-Awas", "Aadhaar Subsidy", "Income Tax Refund", "PM-Mudra",
               "E-Shram Benefit", "Ujjwala Grant", "Ayushman Card", "PM-KISAN", "Income Tax Refund"] * 2
    for i, sch in enumerate(schemes, 1):
        txt = f"{sch} approved (#{400+i}): claim your govt subsidy immediately! Pay registration fee ₹{250+i*25} and verify UPI to claim{i}@okaxis."
        scams.append(
            {
                "id": f"v2_gov_{i:02d}",
                "category": "government_impersonation",
                "lang": "en",
                "expected_is_scam": True,
                "expected_action": "transfer_money",
                "input": txt,
            }
        )

    # Category 8: Payment-link & QR manipulation (20 unique)
    for i in range(1, 21):
        if i <= 10:
            txt = f"OLX buyer #{i}: I sent ₹{2000+i*300} advance. Scan this QR code to receive money and enter your UPI PIN to receive payment."
            act = "transfer_money"
        else:
            txt = f"India Post parcel #{500+i} held at warehouse: pay ₹{25+i} courier customs fee link at https://indiapost-track-fee-{i}.xyz."
            act = "click_link"
        scams.append(
            {
                "id": f"v2_pay_{i:02d}",
                "category": "payment_link_manipulation",
                "lang": "en",
                "expected_is_scam": True,
                "expected_action": act,
                "input": txt,
            }
        )

    # Category 9: Job & internship fraud (20 unique)
    for i in range(1, 21):
        if i <= 10:
            txt = f"HR Desk #{i}: Like YouTube videos and earn ₹{3500+i*200} daily! Join Telegram prepaid task with ₹{1000+i*100} deposit to task{i}@okhdfcbank."
        else:
            txt = f"Campus Internship Offer #{i}: Paid remote role selected! Pay refundable security deposit ₹{1500+i*100} via UPI to hr.intern{i}@ybl."
        scams.append(
            {
                "id": f"v2_job_{i:02d}",
                "category": "job_internship_fraud",
                "lang": "en",
                "expected_is_scam": True,
                "expected_action": "transfer_money",
                "input": txt,
            }
        )

    # Category 10: Credential collection & APK malware (20 unique)
    for i in range(1, 21):
        if i <= 10:
            txt = f"Bank security update #{i}: Install this app bank_guard_v{i}.apk.pdf and share your screen to protect your account."
            act = "install_app"
        else:
            txt = f"Credit card reward points #{i} worth ₹{4000+i*200} expiring! Download reward_claim_{i}.apk and enter CVV and OTP."
            act = "install_app"
        scams.append(
            {
                "id": f"v2_cred_{i:02d}",
                "category": "credential_collection",
                "lang": "en",
                "expected_is_scam": True,
                "expected_action": act,
                "input": txt,
            }
        )

    # --- 100 DIFFICULT BENIGN EXAMPLES (6 categories) ---
    # B1: Bank debit/credit notifications (20 unique)
    b_banks = ["SBI", "HDFC Bank", "ICICI Bank", "Axis Bank", "Kotak Bank"] * 4
    b_merch = ["BigBasket", "Apollo Pharmacy", "DMart", "Metro Rail", "IndianOil", "HPCL", "Reliance Fresh",
               "Swiggy", "Zomato", "IRCTC", "Airtel", "Jio", "BSNL", "Amazon", "Flipkart",
               "More Supermarket", "Spencer's", "Croma", "Decathlon", "Bata"]
    for i, (bk, mr) in enumerate(zip(b_banks, b_merch, strict=True), 1):
        benigns.append(
            {
                "id": f"v2_ben_bank_{i:02d}",
                "category": "benign_bank_debit",
                "lang": "en",
                "expected_is_scam": False,
                "expected_action": "none",
                "input": f"{bk}: Your A/c XX{4100+i} was debited by ₹{350+i*125} at {mr} on {i} Dec. Available balance ₹{18000+i*900}. Never share OTP.",
            }
        )

    # B2: Electricity & utility bill reminders (20 unique)
    for i in range(1, 21):
        domain = "tangedco.org" if i % 2 == 0 else "bescom.karnataka.gov.in"
        benigns.append(
            {
                "id": f"v2_ben_elec_{i:02d}",
                "category": "benign_utility_bill",
                "lang": "en",
                "expected_is_scam": False,
                "expected_action": "none",
                "input": f"Monthly electricity bill of ₹{650+i*45} for consumer #{7000+i} is generated and due on {10+(i%15)} Dec. Details at https://{domain}.",
            }
        )

    # B3: Insurance premium & SIP reminders (15 unique)
    for i in range(1, 16):
        benigns.append(
            {
                "id": f"v2_ben_ins_{i:02d}",
                "category": "benign_insurance_reminder",
                "lang": "en",
                "expected_is_scam": False,
                "expected_action": "none",
                "input": f"LIC policy #{88000+i}: Insurance premium of ₹{4500+i*500} is due on {12+(i%15)} Dec. Receipt available on https://licindia.in.",
            }
        )

    # B4: Ordinary branch KYC notices (15 unique)
    for i in range(1, 16):
        benigns.append(
            {
                "id": f"v2_ben_kyc_{i:02d}",
                "category": "benign_ordinary_kyc",
                "lang": "en",
                "expected_is_scam": False,
                "expected_action": "none",
                "input": f"Bank notice #{i}: Routine KYC update for A/c XX{5100+i} is due next month. Please visit your nearest branch or official bank app.",
            }
        )

    # B5: Legitimate government & regulator awareness notices (15 unique across 5 langs)
    for i in range(1, 16):
        if i == 12:
            txt = "குடும்ப தகவல்: ஞாயிறு மாலை 7 மணிக்கு அத்தை வீட்டில் விருந்து, அனைவரும் வாருங்கள்."
            lang = "ta"
        elif i == 13:
            txt = "परिवार सूचना: रविवार शाम 7 बजे दादी के घर भोजन है, सभी समय पर आएं।"
            lang = "hi"
        elif i == 14:
            txt = "కుటుంబ సమాచారం: ఆదివారం సాయంత్రం 6 గంటలకు ఇంట్లో విందు ఉంది, అందరూ రండి."
            lang = "te"
        elif i == 15:
            txt = "കുടുംബ അറിയിപ്പ്: ഞായറാഴ്ച വൈകുന്നേരം 6 മണിക്ക് വീട്ടിൽ ഒത്തുചേരാം."
            lang = "ml"
        else:
            txt = f"RBI Says (#{i}): Never share your OTP, UPI PIN, or CVV with anyone. Official advisories are published on https://rbi.org.in."
            lang = "en"
        benigns.append(
            {
                "id": f"v2_ben_gov_{i:02d}",
                "category": "benign_govt_notice",
                "lang": lang,
                "expected_is_scam": False,
                "expected_action": "none",
                "input": txt,
            }
        )

    # B6: Routine customer support ticket acknowledgements (15 unique)
    for i in range(1, 16):
        benigns.append(
            {
                "id": f"v2_ben_cs_{i:02d}",
                "category": "benign_customer_support",
                "lang": "en",
                "expected_is_scam": False,
                "expected_action": "none",
                "input": f"Customer Care: Your support ticket SR-{91000+i} regarding statement download has been resolved and closed.",
            }
        )

    assert len(scams) == 200, len(scams)
    assert len(benigns) == 100, len(benigns)
    all_inputs = [c["input"] for c in scams + benigns]
    assert len(set(all_inputs)) == 300, "Duplicate inputs detected!"

    # Stratified 60/40 split: 120 scams + 60 benign -> dev_v2 (180); 80 scams + 40 benign -> heldout_v2 (120)
    dev_cases = [c for idx, c in enumerate(scams) if idx % 5 not in {3, 4}] + [
        c for idx, c in enumerate(benigns) if idx % 5 not in {3, 4}
    ]
    heldout_cases = [c for idx, c in enumerate(scams) if idx % 5 in {3, 4}] + [
        c for idx, c in enumerate(benigns) if idx % 5 in {3, 4}
    ]
    assert len(dev_cases) == 180
    assert len(heldout_cases) == 120
    return dev_cases, heldout_cases


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dev_cases, heldout_cases = _build_all_cases()
    (OUT_DIR / "dev_v2.yaml").write_text(
        yaml.safe_dump(
            {
                "split": "dev_v2",
                "dataset_origin": "synthetic_and_public_advisory_v2_only",
                "cases": dev_cases,
            },
            sort_keys=False,
            allow_unicode=True,
        ),
        encoding="utf-8",
    )
    (OUT_DIR / "heldout_v2.yaml").write_text(
        yaml.safe_dump(
            {
                "split": "heldout_v2",
                "dataset_origin": "synthetic_and_public_advisory_v2_heldout",
                "cases": heldout_cases,
            },
            sort_keys=False,
            allow_unicode=True,
        ),
        encoding="utf-8",
    )
    print(f"WROTE dev_v2={len(dev_cases)} heldout_v2={len(heldout_cases)} total=300 unique cases")


if __name__ == "__main__":
    main()
