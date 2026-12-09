"""Full Kavach check pipeline, WhatsApp command handler, and local simulator."""

from __future__ import annotations

import secrets
import time
from dataclasses import asdict
from typing import Any

from kavach.auth import hash_identifier, redact_phone, redact_upi
from kavach.checks.domain_age import DomainAgeFn
from kavach.checks.runner import run_all_checks
from kavach.checks.safe_browsing import SafeBrowsingFn
from kavach.checks.url import UnshortenFn
from kavach.commands.parser import parse_command
from kavach.config import LLM_PROVIDER
from kavach.events.log import DEFAULT_EVENT_LOG, CheckEvent, InMemoryEventLog, utc_now_iso
from kavach.explain.explainer import produce_reply
from kavach.explain.templates import render_template
from kavach.extract.entities import extract_entities
from kavach.guardian.store import DEFAULT_GUARDIAN_STORE, GuardianStore
from kavach.intake.normalise import InputType, normalise_input
from kavach.intake.ocr import read_image_text, transcribe_audio_bytes
from kavach.observability.metrics import DEFAULT_METRICS
from kavach.providers.base import Explainer
from kavach.recover.pack import build_recover_pack
from kavach.safety.judge import run_safety_judge
from kavach.verdict.engine import decide_verdict


def _redact_entity(kind: str, value: str) -> str:
    if kind == "phone":
        return redact_phone(value)
    if kind == "upi":
        return redact_upi(value)
    return value


def run_check_pipeline(
    *,
    text: str = "",
    input_type: InputType | None = None,
    filename: str | None = None,
    media_bytes: bytes | None = None,
    ocr_confidence: float | None = None,
    reply_lang: str | None = None,
    sender_phone: str = "+919000000000",
    household_id: str | None = None,
    age_band: str = "55+",
    guardian_relationship: str = "adult_child",
    explainer: Explainer | None = None,
    unshorten_fn: UnshortenFn | None = None,
    domain_age_fn: DomainAgeFn | None = None,
    safe_browsing_fn: SafeBrowsingFn | None = None,
    event_log: InMemoryEventLog | None = None,
    guardian_store: GuardianStore | None = None,
) -> dict[str, Any]:
    """Run commands or the full deterministic Kavach pipeline end to end with per-stage timing."""
    t_total = time.perf_counter()
    gstore = guardian_store if guardian_store is not None else DEFAULT_GUARDIAN_STORE
    elog = event_log if event_log is not None else DEFAULT_EVENT_LOG
    hh = gstore.get_or_create_household(sender_phone, household_id=household_id)

    # 0. Check explicit WhatsApp commands first
    cmd = parse_command(text)
    if cmd is not None:
        lang = reply_lang or hh.language or "en"
        if cmd.name == "HELP":
            return {
                "command": "HELP",
                "reply": (
                    "Forward any doubtful screenshot, link, UPI ID, APK name, or voice note before paying. "
                    "Commands: LANG TA|EN|HI|TE|ML · GUARDIAN ADD <phone> · GUARDIAN REMOVE · "
                    "ALERTS ON|OFF · SHARE <id> · PAID <amount> · DELETE MY DATA"
                ),
            }
        if cmd.name == "LANG" and cmd.arg:
            hh.language = cmd.arg
            return {"command": "LANG", "language": hh.language, "reply": f"Language updated to {hh.language.upper()}."}
        if cmd.name == "GUARDIAN_ADD" and cmd.arg:
            gstore.link_guardian(sender_phone, cmd.arg)
            return {
                "command": "GUARDIAN_ADD",
                "alerts_enabled": True,
                "reply": f"Guardian linked ({redact_phone(cmd.arg)}). They will only be alerted on STOP verdicts.",
            }
        if cmd.name == "GUARDIAN_REMOVE":
            gstore.remove_guardian(sender_phone)
            return {"command": "GUARDIAN_REMOVE", "alerts_enabled": False, "reply": "Guardian removed and alerts turned off."}
        if cmd.name == "ALERTS":
            hh.alerts_enabled = cmd.arg == "ON"
            gstore.record_consent_event(
                hh.household_id, hh.protected_phone_hash, f"ALERTS_{cmd.arg}", f"Alerts set to {cmd.arg}"
            )
            return {"command": "ALERTS", "alerts_enabled": hh.alerts_enabled, "reply": f"Guardian alerts turned {cmd.arg}."}
        if cmd.name == "SHARE":
            shared = gstore.share_check_with_guardian(sender_phone, cmd.arg)
            if not shared:
                return {"command": "SHARE", "shared": False, "reply": "No matching alert found to share."}
            return {"command": "SHARE", "shared": True, "alert_id": shared.id, "reply": f"Shared alert {shared.id} with your guardian."}
        if cmd.name == "DELETE_MY_DATA":
            counts = gstore.delete_user_data(sender_phone)
            return {
                "command": "DELETE_MY_DATA",
                "deleted": counts,
                "reply": "Your Kavach records have been deleted and logged in the audit trail.",
            }
        if cmd.name == "STOP_UNSUBSCRIBE":
            hh.alerts_enabled = False
            return {"command": "STOP_UNSUBSCRIBE", "reply": "You have paused Kavach alerts. Send HELP anytime to resume."}
        if cmd.name == "PAID":
            pack = build_recover_pack(amount=cmd.arg, lang=lang)
            alert = gstore.maybe_create_stop_alert(
                protected_phone=sender_phone,
                check_id=f"paid_{secrets.token_hex(4)}",
                verdict="STOP",
                scam_type="already_paid_emergency",
                private_content=f"User reported PAID {pack.amount_display}",
                checked=[],
                not_checked=[],
                is_paid_event=True,
            )
            return {
                "command": "PAID",
                "recover_pack": asdict(pack),
                "guardian_alert_id": alert.id if alert else None,
                "reply": pack.rendered_text,
                "latency_ms": int((time.perf_counter() - t_total) * 1000),
            }

    # 1. Media OCR / ASR intake if raw bytes were provided
    t0 = time.perf_counter()
    effective_text = text
    models_used: dict[str, str] = {"verdict": "deterministic_rules_v1"}
    if input_type == "image" and media_bytes is not None:
        ocr = read_image_text(media_bytes, confidence_override=ocr_confidence)
        effective_text = ocr.text
        models_used["ocr"] = ocr.provider
    elif input_type == "audio" and media_bytes is not None:
        asr = transcribe_audio_bytes(media_bytes, lang_hint=reply_lang or hh.language, confidence_override=ocr_confidence)
        effective_text = asr.text
        models_used["asr"] = asr.provider

    artefact = normalise_input(text=effective_text, input_type=input_type, filename=filename)
    intake_ms = round((time.perf_counter() - t0) * 1000, 2)

    # 2. Extraction
    t0 = time.perf_counter()
    extraction = extract_entities(artefact.text)
    extract_ms = round((time.perf_counter() - t0) * 1000, 2)

    # 3. Parallel deterministic checks
    t0 = time.perf_counter()
    check_results = run_all_checks(
        extraction,
        unshorten_fn=unshorten_fn,
        domain_age_fn=domain_age_fn,
        safe_browsing_fn=safe_browsing_fn,
    )
    checks_ms = round((time.perf_counter() - t0) * 1000, 2)

    # 4. Pure deterministic verdict engine (rules ALWAYS decide)
    t0 = time.perf_counter()
    decision = decide_verdict(extraction, check_results)
    verdict_ms = round((time.perf_counter() - t0) * 1000, 2)

    # 5. Explanation + Layer-1 safety validator + optional Layer-2 LLM judge
    t0 = time.perf_counter()
    evidence = decision.to_evidence_record()
    lang = reply_lang if reply_lang in {"ta", "en", "hi", "te", "ml"} else artefact.language
    validation = produce_reply(evidence, lang=lang, explainer=explainer)
    judge = run_safety_judge(validation.final_text, evidence, provider=LLM_PROVIDER)
    final_reply = validation.final_text
    safety_accepted = validation.accepted
    safety_rejections = list(validation.rejection_reasons)
    if judge.violation:
        final_reply = render_template(evidence, lang=lang)
        safety_accepted = False
        safety_rejections.append(f"layer2_judge_violation:{judge.reason or 'ungrounded'}")
    models_used["explain"] = LLM_PROVIDER
    models_used["judge"] = LLM_PROVIDER if judge.checked else "fake"
    explain_ms = round((time.perf_counter() - t0) * 1000, 2)

    latency_ms = int((time.perf_counter() - t_total) * 1000)
    check_id = f"chk_{secrets.token_hex(6)}"

    redacted_entities = [
        {
            "kind": e.kind,
            "value_hash": hash_identifier(e.value),
            "value_redacted": _redact_entity(e.kind, e.value),
        }
        for e in extraction.all_entities
    ]
    serialized_checks = [asdict(c) for c in check_results]
    evidence_items = [c.to_evidence_item() for c in check_results]
    verification_counts: dict[str, int] = {}
    for item in evidence_items:
        vs = str(item["verification_status"])
        verification_counts[vs] = verification_counts.get(vs, 0) + 1

    # 6. Consent-gated STOP guardian alert
    alert = gstore.maybe_create_stop_alert(
        protected_phone=sender_phone,
        check_id=check_id,
        verdict=decision.verdict,
        scam_type=decision.scam_type,
        private_content=artefact.text,
        checked=decision.checked,
        not_checked=decision.not_checked,
    )
    hh.total_checks += 1
    if decision.verdict in {"STOP", "PAUSE"}:
        hh.paused_payments += 1

    # Add to operator queue for pilot review (bounded)
    gstore.enqueue_operator_item(
        {
            "check_id": check_id,
            "received_at": utc_now_iso(),
            "input_type": artefact.input_type,
            "language": lang,
            "suggested_verdict": decision.verdict,
            "scam_type": decision.scam_type,
            "entities": redacted_entities,
            "checks": serialized_checks,
            "reply_preview": final_reply,
            "reviewed": False,
        }
    )

    event = CheckEvent(
        check_id=check_id,
        household_id=hh.household_id,
        age_band=age_band,
        guardian_relationship=guardian_relationship,
        timestamp=utc_now_iso(),
        artefact_type=artefact.input_type,
        input_language=artefact.language,
        money_credential_intent=extraction.money_credential_intent,
        entities=redacted_entities,
        checks=serialized_checks,
        verdict=decision.verdict,
        advice_text=final_reply,
        response_time_ms=latency_ms,
        decided_by="rules",
        guardian_alert_sent=alert is not None,
    )
    elog.record(event)
    unavailable_count = sum(1 for c in check_results if c.status == "unavailable")
    fallback_used = (not safety_accepted) or LLM_PROVIDER == "fake"
    DEFAULT_METRICS.record_check(
        latency_ms=round((time.perf_counter() - t_total) * 1000, 2),
        fallback_used=fallback_used,
        model_failed=(not safety_accepted and LLM_PROVIDER != "fake"),
        unavailable_checks=unavailable_count,
        cost_paise=0,
    )

    return {
        "check_id": check_id,
        "input_type": artefact.input_type,
        "input_language": artefact.language,
        "is_code_mixed": artefact.is_code_mixed,
        "reply_language": lang,
        "money_credential_intent": extraction.money_credential_intent,
        "verdict": decision.verdict,
        "scam_type": decision.scam_type,
        "reasons": decision.reasons,
        "checked": decision.checked,
        "not_checked": decision.not_checked,
        "required_links": decision.required_links,
        "missing_information": decision.missing_information,
        "recommended_next_action": decision.recommended_next_action,
        "evidence_items": evidence_items,
        "verification_summary": verification_counts,
        "reply": final_reply,
        "safety_accepted": safety_accepted,
        "safety_rejections": safety_rejections,
        "fallback_used": (not safety_accepted) or LLM_PROVIDER == "fake",
        "judge": asdict(judge),
        "models_used": models_used,
        "stage_timings_ms": {
            "intake_ms": intake_ms,
            "extract_ms": extract_ms,
            "checks_ms": checks_ms,
            "verdict_ms": verdict_ms,
            "explain_and_safety_ms": explain_ms,
        },
        "guardian_alert_id": alert.id if alert else None,
        "entities": redacted_entities,
        "checks": serialized_checks,
        "latency_ms": latency_ms,
        "decided_by": "rules",
    }
