"""Synthetic demo seed data for Kavach (clearly labelled synthetic=True; zero real PII)."""

from __future__ import annotations

from typing import Any

from kavach.channels.simulator import run_check_pipeline
from kavach.guardian.store import DEFAULT_GUARDIAN_STORE, GuardianStore

DEMO_ARTEFACTS: list[dict[str, str]] = [
    {
        "id": "demo_ta_trading",
        "lang": "ta",
        "phone": "+919000000001",
        "label": "Amma (TA) — Fake SEBI 3% daily trading screenshot",
        "text": "SEBI-registered advisor, 3% daily returns, pay to trade.profit@okaxis",
    },
    {
        "id": "demo_hi_kyc",
        "lang": "hi",
        "phone": "+919000000002",
        "label": "Ramesh (HI) — Urgent KYC phishing SMS",
        "text": "आपका SBI खाता बंद हो जाएगा, केवाईसी अपडेट करें https://sbi-kyc-help.xyz/verify",
    },
    {
        "id": "demo_te_arrest",
        "lang": "te",
        "phone": "+919000000003",
        "label": "Lakshmi (TE) — Digital arrest threat",
        "text": "డిజిటల్ అరెస్ట్ వారెంట్ సీబీఐ కేసు వెంటనే రూ.50000 పంపండి officer@ybl",
    },
    {
        "id": "demo_ml_job",
        "lang": "ml",
        "phone": "+919000000004",
        "label": "Thomas (ML) — Job offer registration fee scam",
        "text": "ജോലി രജിസ്ട്രേഷൻ ഫീസ് രൂ.2000 ഉടൻ അയയ്ക്കുക hr.desk@okaxis",
    },
    {
        "id": "demo_en_benign",
        "lang": "en",
        "phone": "+919000000005",
        "label": "Meera (EN) — Benign family reminder",
        "text": "Good morning, electricity bill reading is scheduled tomorrow morning. No link or payment needed.",
    },
    {
        "id": "demo_en_valid_broker",
        "lang": "en",
        "phone": "+919000000005",
        "label": "Meera (EN) — SEBI @valid broker handle",
        "text": "SEBI registered broker invoice payment to acme.broking@validhdfc",
    },
]

SYNTHETIC_PILOT_TIMESERIES: list[dict[str, Any]] = [
    {"day": "W1 Mon", "STOP": 6, "PAUSE": 5, "PROCEED_AFTER_NAMED_CHECK": 2, "NO_MONEY_OR_DATA_REQUEST": 4},
    {"day": "W1 Thu", "STOP": 8, "PAUSE": 6, "PROCEED_AFTER_NAMED_CHECK": 1, "NO_MONEY_OR_DATA_REQUEST": 5},
    {"day": "W2 Mon", "STOP": 9, "PAUSE": 7, "PROCEED_AFTER_NAMED_CHECK": 3, "NO_MONEY_OR_DATA_REQUEST": 6},
    {"day": "W2 Thu", "STOP": 11, "PAUSE": 8, "PROCEED_AFTER_NAMED_CHECK": 2, "NO_MONEY_OR_DATA_REQUEST": 7},
    {"day": "W3 Mon", "STOP": 10, "PAUSE": 9, "PROCEED_AFTER_NAMED_CHECK": 3, "NO_MONEY_OR_DATA_REQUEST": 6},
    {"day": "W4 Mon", "STOP": 13, "PAUSE": 10, "PROCEED_AFTER_NAMED_CHECK": 4, "NO_MONEY_OR_DATA_REQUEST": 8},
]


def seed_demo_households(store: GuardianStore | None = None) -> dict[str, Any]:
    """Seed Amma + Guardian Priya and 4 additional synthetic households."""
    gstore = store if store is not None else DEFAULT_GUARDIAN_STORE
    if gstore.households:
        return {"seeded": False, "households": len(gstore.households)}

    gstore.get_or_create_household("+919000000001", name="Amma", language="ta", household_id="hh_amma")
    gstore.link_guardian("+919000000001", "+919000000010", guardian_name="Priya")
    gstore.households[next(iter(gstore.households))].monthly_summary_opt_in = True

    for art in DEMO_ARTEFACTS:
        run_check_pipeline(
            text=art["text"],
            reply_lang=art["lang"],
            sender_phone=art["phone"],
            guardian_store=gstore,
        )
    return {"seeded": True, "households": len(gstore.households), "alerts": len(gstore.alerts)}


if __name__ == "__main__":
    print(seed_demo_households())
