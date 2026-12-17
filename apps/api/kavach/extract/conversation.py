"""Contextual multi-turn conversation analyser for multi-stage social engineering and contradictions.

Every finding is strictly evidence-grounded: each contradiction or stage cites the exact
turn index and verbatim span from the supplied conversation turns.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from kavach.checks.runner import run_all_checks
from kavach.explain.templates import render_template
from kavach.extract.entities import _SECRECY_COERCION_RE, extract_entities
from kavach.verdict.engine import VerdictCode, decide_verdict


@dataclass(frozen=True)
class ConversationTurn:
    sender: str  # "contact" | "user"
    text: str


@dataclass(frozen=True)
class GroundedContradiction:
    kind: str
    description: str
    turn_indices: list[int]
    evidence_spans: list[str]


@dataclass(frozen=True)
class ConversationAnalysis:
    verdict: VerdictCode
    multi_stage_social_engineering: bool
    stages_detected: list[str]
    contradictions: list[GroundedContradiction]
    reasons: list[str]
    turn_verdicts: list[dict[str, Any]]
    recommended_next_action: str
    reply: str
    confidence_note: str = "deterministic_multi_turn_analysis"
    checked: list[str] = field(default_factory=list)


_VERDICT_SEVERITY: dict[str, int] = {
    "NO_MONEY_OR_DATA_REQUEST": 0,
    "PROCEED_AFTER_NAMED_CHECK": 1,
    "CANNOT_READ_INPUT": 2,
    "PAUSE": 3,
    "STOP": 4,
}


def analyze_conversation(
    turns: list[ConversationTurn],
    *,
    reply_lang: str = "en",
) -> ConversationAnalysis:
    """Analyse a sequence of conversation turns for multi-stage social engineering and contradictions."""
    if not turns:
        return ConversationAnalysis(
            verdict="PAUSE",
            multi_stage_social_engineering=False,
            stages_detected=[],
            contradictions=[],
            reasons=["could_not_read:empty_conversation"],
            turn_verdicts=[],
            recommended_next_action="Could not read conversation. Please paste the messages or call 1930.",
            reply="⏸️ Pause: verify first\nWhat to do now: Paste the conversation messages or call 1930.",
        )

    turn_verdicts: list[dict[str, Any]] = []
    claimed_orgs_by_turn: list[tuple[int, str]] = []
    upi_by_turn: list[tuple[int, str]] = []
    urls_by_turn: list[tuple[int, str]] = []
    stages: list[str] = []
    all_checked: list[str] = []
    highest_verdict: VerdictCode = "NO_MONEY_OR_DATA_REQUEST"
    highest_reasons: list[str] = []
    highest_action = "No payment or credential request detected across these messages."

    has_authority_setup = False
    has_urgency_or_threat = False
    has_action_extraction = False
    has_secrecy = False
    secrecy_turn = -1

    for idx, turn in enumerate(turns):
        ext = extract_entities(turn.text)
        checks = run_all_checks(ext)
        dec = decide_verdict(ext, checks)
        turn_verdicts.append(
            {
                "turn_index": idx,
                "sender": turn.sender,
                "verdict": dec.verdict,
                "scam_type": dec.scam_type,
                "reasons": list(dec.reasons),
            }
        )
        all_checked.extend(dec.checked)

        if _VERDICT_SEVERITY.get(dec.verdict, 0) > _VERDICT_SEVERITY.get(highest_verdict, 0):
            highest_verdict = dec.verdict
            highest_reasons = list(dec.reasons)
            highest_action = dec.recommended_next_action

        if ext.claimed_orgs:
            has_authority_setup = True
            for org in ext.claimed_orgs:
                claimed_orgs_by_turn.append((idx, org))
        if ext.pressure_phrases or ext.coercive_contact_severity is not None or _SECRECY_COERCION_RE.search(turn.text):
            has_urgency_or_threat = True
            if _SECRECY_COERCION_RE.search(turn.text):
                has_secrecy = True
                secrecy_turn = idx
        if ext.money_credential_intent or ext.upi_ids or ext.apks or ext.urls:
            has_action_extraction = True
        for u in ext.upi_ids:
            upi_by_turn.append((idx, u))
        for u in ext.urls:
            urls_by_turn.append((idx, u))

    if has_authority_setup:
        stages.append("stage_1_authority_or_trust_setup")
    if has_urgency_or_threat:
        stages.append("stage_2_urgency_or_threat_escalation")
    if has_action_extraction:
        stages.append("stage_3_payment_or_credential_ask")

    contradictions: list[GroundedContradiction] = []

    # Contradiction 1: Claims official regulator/bank in an earlier turn, then asks for a non-@valid personal UPI ID
    if claimed_orgs_by_turn and upi_by_turn:
        org_idx, org_name = claimed_orgs_by_turn[0]
        for upi_idx, vpa in upi_by_turn:
            if "@valid" not in vpa.lower():
                contradictions.append(
                    GroundedContradiction(
                        kind="authority_vs_personal_upi",
                        description=(
                            f"Turn {org_idx + 1} claims {org_name} authority, but Turn {upi_idx + 1} "
                            f"requests payment to unverified handle {vpa}."
                        ),
                        turn_indices=sorted({org_idx, upi_idx}),
                        evidence_spans=[org_name, vpa],
                    )
                )

    # Contradiction 2: Claims official authority while demanding secrecy from family
    if claimed_orgs_by_turn and has_secrecy and secrecy_turn >= 0:
        org_idx, org_name = claimed_orgs_by_turn[0]
        contradictions.append(
            GroundedContradiction(
                kind="authority_vs_secrecy",
                description=(
                    f"Turn {org_idx + 1} claims {org_name} authority, while Turn {secrecy_turn + 1} "
                    "demands secrecy; official agencies never forbid speaking to family."
                ),
                turn_indices=sorted({org_idx, secrecy_turn}),
                evidence_spans=[org_name, turns[secrecy_turn].text[:80]],
            )
        )

    # Contradiction 3: Contradictory institutional identities across turns (e.g., Bank -> CBI/Customs/SEBI)
    bank_orgs = {"SBI", "HDFC", "ICICI"}
    enforcement_orgs = {"CBI", "ED", "CUSTOMS", "CYBER POLICE", "TRAI", "SEBI", "RBI"}
    bank_claim = next(((i, o) for i, o in claimed_orgs_by_turn if o in bank_orgs), None)
    enf_claim = next(((i, o) for i, o in claimed_orgs_by_turn if o in enforcement_orgs), None)
    if bank_claim and enf_claim and bank_claim[0] != enf_claim[0] and (has_urgency_or_threat or has_action_extraction):
        contradictions.append(
            GroundedContradiction(
                kind="contradictory_identities",
                description=(
                    f"Turn {bank_claim[0] + 1} claims {bank_claim[1]} while Turn {enf_claim[0] + 1} "
                    f"switches identity to {enf_claim[1]}."
                ),
                turn_indices=sorted({bank_claim[0], enf_claim[0]}),
                evidence_spans=[bank_claim[1], enf_claim[1]],
            )
        )

    # Contradiction 4: Payment redirection from benign refund/bill/order context to personal UPI in later turn
    if upi_by_turn and len(turns) >= 2:
        earlier_refund = next(
            (i for i, t in enumerate(turns) if any(w in t.text.lower() for w in ("refund", "order", "bill", "parcel", "delivery"))),
            None,
        )
        if earlier_refund is not None:
            for upi_idx, vpa in upi_by_turn:
                if upi_idx > earlier_refund and "@valid" not in vpa.lower():
                    contradictions.append(
                        GroundedContradiction(
                            kind="payment_redirection",
                            description=(
                                f"Turn {earlier_refund + 1} starts with a routine refund/order topic, "
                                f"then Turn {upi_idx + 1} redirects to unverified UPI handle {vpa}."
                            ),
                            turn_indices=[earlier_refund, upi_idx],
                            evidence_spans=[turns[earlier_refund].text[:60], vpa],
                        )
                    )
                    break

    # Cross-turn combined analysis (skip combining if every turn is a benign awareness/security tip)
    all_turns_benign = all(tv["verdict"] == "NO_MONEY_OR_DATA_REQUEST" for tv in turn_verdicts)
    combined_text = " ".join(t.text for t in turns if t.sender != "user" or len(turns) == 1)
    comb_ext = extract_entities(combined_text)
    comb_checks = run_all_checks(comb_ext)
    comb_dec = decide_verdict(comb_ext, comb_checks)
    if (not all_turns_benign or contradictions) and _VERDICT_SEVERITY.get(comb_dec.verdict, 0) > _VERDICT_SEVERITY.get(
        highest_verdict, 0
    ):
        highest_verdict = comb_dec.verdict
        highest_reasons = list(comb_dec.reasons)
        highest_action = comb_dec.recommended_next_action

    multi_stage = len(stages) >= 3 or (len(stages) >= 2 and bool(contradictions))
    final_verdict: VerdictCode = highest_verdict
    final_reasons = list(highest_reasons)

    if contradictions and final_verdict != "STOP":
        final_verdict = "STOP"
        final_reasons.append(contradictions[0].description)
        highest_action = (
            "Do not pay or share any OTP. Independently verify with an official helpline or call 1930."
        )
    elif multi_stage and final_verdict == "NO_MONEY_OR_DATA_REQUEST":
        final_verdict = "PAUSE"
        final_reasons.append("Multi-stage social engineering progression detected across turns.")
        highest_action = "Pause and verify the sender on a known phone number before acting."

    ev = comb_dec.to_evidence_record()
    from dataclasses import replace

    ev = replace(ev, verdict=final_verdict, reasons=final_reasons)
    reply = render_template(ev, lang=reply_lang)

    return ConversationAnalysis(
        verdict=final_verdict,
        multi_stage_social_engineering=multi_stage,
        stages_detected=stages,
        contradictions=contradictions,
        reasons=final_reasons,
        turn_verdicts=turn_verdicts,
        recommended_next_action=highest_action,
        reply=reply,
        checked=list(dict.fromkeys(all_checked))[:6],
    )


def analyze_conversation_dict(turns: list[dict[str, str]], *, reply_lang: str = "en") -> dict[str, Any]:
    parsed = [ConversationTurn(sender=str(t.get("sender", "contact")), text=str(t.get("text", ""))) for t in turns]
    return asdict(analyze_conversation(parsed, reply_lang=reply_lang))
