"""Thin emergency recovery action pack (never promises a freeze or refund)."""

from __future__ import annotations

from dataclasses import dataclass

from kavach.explain.templates import NO_GUARANTEE_LINES, SUPPORTED_LOCALES


@dataclass(frozen=True)
class RecoverPack:
    language: str
    amount_display: str
    call_script_1930: str
    bank_fraud_line: str
    ncrp_url: str
    ncrp_draft: str
    checklist_15_min: list[str]
    no_guarantee_line: str
    rendered_text: str


def build_recover_pack(
    *,
    amount: str | None = None,
    beneficiary_upi: str | None = None,
    lang: str = "en",
) -> RecoverPack:
    """Build the thin 1930 + NCRP recovery action pack (no workflow state or bank integration)."""
    loc = lang if lang in SUPPORTED_LOCALES else "en"
    amt = (amount or "").strip() or "₹[AMOUNT]"
    upi = (beneficiary_upi or "").strip() or "[BENEFICIARY_UPI_ID]"
    no_guarantee = NO_GUARANTEE_LINES[loc]
    ncrp_url = "https://cybercrime.gov.in"
    bank_line = "Call the fraud helpline on the back of your card or inside your official bank app."

    script = (
        f"Hello, I am reporting an urgent financial fraud payment of {amt} "
        f"sent to {upi}. Please register a 1930 cyber fraud complaint immediately."
    )
    ncrp_draft = (
        f"Financial Fraud Report | Amount: {amt} | Beneficiary UPI/Account: {upi} | "
        f"Time: [DATE_TIME] | UPI Ref/UTR: [12_DIGIT_UTR] | Bank: [YOUR_BANK]. "
        "Requesting immediate action under NCRP."
    )
    checklist = [
        "1. Call 1930 now (script ready below).",
        f"2. Call your bank's fraud line: {bank_line}",
        "3. Keep ready: amount, time, UPI ref/UTR, beneficiary name/UPI ID, your bank, screenshots.",
        f"4. File NCRP complaint at {ncrp_url} using the prefilled draft.",
        "5. Do these in the next 15 minutes.",
    ]
    rendered = (
        "\n".join(checklist)
        + f"\n\n1930 Script: {script}\n\nNCRP Draft: {ncrp_draft}\n\n{no_guarantee}"
    )
    return RecoverPack(
        language=loc,
        amount_display=amt,
        call_script_1930=script,
        bank_fraud_line=bank_line,
        ncrp_url=ncrp_url,
        ncrp_draft=ncrp_draft,
        checklist_15_min=checklist,
        no_guarantee_line=no_guarantee,
        rendered_text=rendered,
    )
