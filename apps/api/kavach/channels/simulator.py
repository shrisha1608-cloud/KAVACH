"""Full Kavach 9-stage hybrid pipeline, WhatsApp command handler, and local simulator."""

from __future__ import annotations

import os
import secrets
import time
from collections.abc import Iterator
from dataclasses import asdict, replace
from typing import Any

from kavach.auth import hash_identifier, redact_phone, redact_upi
from kavach.checks.domain_age import DomainAgeFn
from kavach.checks.runner import run_all_checks
from kavach.checks.safe_browsing import SafeBrowsingFn
from kavach.checks.url import UnshortenFn
from kavach.commands.parser import parse_command
from kavach.config import LLM_PROVIDER
from kavach.events.log import DEFAULT_EVENT_LOG, CheckEvent, InMemoryEventLog, utc_now_iso
from kavach.explain.explainer import produce_reply_detailed
from kavach.explain.templates import STOP_COMPREHENSION_PROMPTS, render_template
from kavach.extract.entities import ExtractionResult, extract_entities
from kavach.guardian.store import DEFAULT_GUARDIAN_STORE, GuardianStore
from kavach.intake.normalise import InputType, normalise_input
from kavach.intake.ocr import read_image_text, transcribe_audio_bytes
from kavach.llm.client import LLM_MODEL
from kavach.llm.intelligence import IntelligenceOutcome, analyze_message_with_llm
from kavach.llm.scam_classifier import ClassifierOutcome, classify_scam_signals
from kavach.observability.metrics import DEFAULT_METRICS
from kavach.providers.base import Explainer
from kavach.recover.pack import build_recover_pack
from kavach.safety.judge import run_safety_judge
from kavach.speech.tts import synthesize_speech
from kavach.verdict.engine import VerdictDecision, decide_verdict
from kavach.verdict.escalation import EscalationResult, apply_llm_escalation

LLM_ESCALATION_ENABLED = os.getenv("KAVACH_LLM_ESCALATION", "true").strip().lower() in {"1", "true", "yes"}
# Phase 3 decision: OFF by default on CPU (qwen2.5:3b takes 30-39s/call and times out at 12s budget with 0 recall gain).
# Can be enabled explicitly via KAVACH_LLM_SECOND_OPINION=true when GPU inference is available.
LLM_SECOND_OPINION_ENABLED = os.getenv("KAVACH_LLM_SECOND_OPINION", "false").strip().lower() in {"1", "true", "yes"}


def _should_run_llm_second_opinion(
    decision: VerdictDecision,
    check_results: list[Any],
    active_provider: str,
    *,
    explicit_provider: bool = False,
) -> bool:
    """Gate LLM scam classifier: run ONLY on NO_MONEY_OR_DATA_REQUEST or low-coverage PAUSE."""
    if active_provider == "fake":
        return False
    if not explicit_provider and not LLM_SECOND_OPINION_ENABLED:
        return False
    if decision.verdict == "NO_MONEY_OR_DATA_REQUEST":
        return True
    if decision.verdict == "PAUSE":
        has_rule_hit = any(
            getattr(c, "name", "").startswith("scam_rule:") and getattr(c, "status", "") == "failed"
            for c in check_results
        )
        return not has_rule_hit
    return False


def _redact_entity(kind: str, value: str) -> str:
    if kind == "phone":
        return redact_phone(value)
    if kind == "upi":
        return redact_upi(value)
    return value


def _build_highlighted_spans(
    raw_text: str,
    extraction: ExtractionResult,
    llm_data: dict[str, Any] | None,
    checks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Build clickable, deduplicated message fragments distinguishing deterministic vs model-inferred spans."""
    spans: list[dict[str, Any]] = []
    seen_ranges: set[tuple[int, int]] = set()
    lower_raw = raw_text.lower()

    def _add_span(
        snippet: str,
        label: str,
        source_kind: str,
        meaning: str,
        related_check: str,
        verification_status: str,
    ) -> None:
        if not snippet:
            return
        idx = lower_raw.find(snippet.lower())
        if idx == -1:
            return
        rng = (idx, idx + len(snippet))
        if rng in seen_ranges:
            return
        seen_ranges.add(rng)
        spans.append(
            {
                "text": raw_text[rng[0] : rng[1]],
                "start": rng[0],
                "end": rng[1],
                "label": label,
                "source_kind": source_kind,
                "meaning": meaning,
                "related_check": related_check,
                "verification_status": verification_status,
            }
        )

    check_by_name = {c.get("name", ""): c for c in checks}
    for e in extraction.all_entities:
        rel_check = "upi_format" if e.kind == "upi" else "url_structure" if e.kind in {"url", "domain"} else "scam_rules"
        if e.kind == "upi" and "sebi_valid_handle" in check_by_name:
            rel_check = "sebi_valid_handle"
        c_obj = check_by_name.get(rel_check)
        v_status = "not_verified" if (c_obj and c_obj.get("status") == "failed") else "verified" if c_obj else "unverified"
        _add_span(
            e.value,
            e.kind,
            "deterministic_finding",
            f"Deterministically extracted {e.kind.replace('_', ' ')}",
            rel_check,
            v_status,
        )

    if llm_data:
        for claim in llm_data.get("extracted_claims", []):
            if claim.get("span_found") and claim.get("evidence_span"):
                _add_span(
                    str(claim["evidence_span"]),
                    str(claim.get("category", "claim")),
                    "model_inference",
                    str(claim.get("claim_text", "")),
                    "llm_claim_extraction",
                    "model_hypothesis",
                )

    spans.sort(key=lambda s: int(s["start"]))
    return spans


def _map_risk_tier(verdict: str) -> str:
    if verdict == "STOP":
        return "HIGH RISK"
    if verdict == "NO_MONEY_OR_DATA_REQUEST":
        return "NO KNOWN RED FLAGS"
    return "NEEDS VERIFICATION"


def _build_pipeline_stages(
    *,
    intake_ms: float,
    extract_ms: float,
    checks_ms: float,
    verdict_ms: float,
    explain_ms: float,
    safety_ms: float,
    llm_outcome: IntelligenceOutcome,
    llm_explain_invoked: bool,
    llm_explain_error: str | None,
    llm_explain_used: bool,
    decision: VerdictDecision,
    artefact_lang: str,
    artefact_type: str,
    check_count: int,
    safety_accepted: bool,
    safety_rejections: list[str],
    escalation: EscalationResult | None = None,
) -> list[dict[str, Any]]:
    """Build the real 9-stage execution trace for the KAVACH Intelligence Engine UI."""
    llm_data = llm_outcome.data
    llm_ms = float(llm_outcome.telemetry.get("latency_ms", 0.0)) if llm_outcome.invoked else 0.0
    llm_model_label = str(llm_outcome.telemetry.get("model", "none"))

    ctx_status = (
        "EXECUTED" if llm_outcome.status == "executed" else "FALLBACK" if llm_outcome.status == "fallback" else "NOT_EXECUTED"
    )
    return [
        {
            "id": "input_processing",
            "name": "1. Input Processing",
            "status": "EXECUTED",
            "duration_ms": intake_ms,
            "model_involved": False,
            "summary": f"Normalised {artefact_type} input · detected language={artefact_lang}",
            "error": None,
        },
        {
            "id": "context_understanding",
            "name": "2. Context Understanding",
            "status": ctx_status,
            "duration_ms": llm_ms if llm_outcome.invoked else None,
            "model_involved": llm_outcome.invoked,
            "model": llm_model_label if llm_outcome.invoked else None,
            "summary": (
                str(llm_data["context_summary"].get("message_summary", ""))
                if llm_data
                else "Not executed in deterministic-only mode"
                if ctx_status == "NOT_EXECUTED"
                else "LLM call failed; deterministic rules preserved"
            ),
            "error": llm_outcome.error,
        },
        {
            "id": "claim_extraction",
            "name": "3. Claim Extraction",
            "status": "EXECUTED",
            "duration_ms": extract_ms,
            "model_involved": llm_outcome.status == "executed",
            "model": llm_model_label if llm_outcome.status == "executed" else None,
            "summary": (
                f"Deterministic regex + {len(llm_data.get('extracted_claims', []))} LLM grounded claim(s)"
                if llm_data
                else "Deterministic entity & intent extraction completed"
            ),
            "error": llm_outcome.error if llm_outcome.status == "fallback" else None,
        },
        {
            "id": "scam_pattern_analysis",
            "name": "4. Scam Pattern Analysis",
            "status": ctx_status,
            "duration_ms": None,
            "model_involved": llm_outcome.invoked,
            "model": llm_model_label if llm_outcome.invoked else None,
            "summary": (
                f"{len(llm_data.get('scam_hypotheses', []))} model hypothesis(es) · intent={llm_data['sender_intent'].get('primary_intent')}"
                if llm_data
                else "Not executed in deterministic-only mode"
                if ctx_status == "NOT_EXECUTED"
                else "LLM pattern reasoning unavailable; deterministic rules active"
            ),
            "error": llm_outcome.error,
        },
        {
            "id": "deterministic_verification",
            "name": "5. Deterministic Verification",
            "status": "EXECUTED",
            "duration_ms": checks_ms,
            "model_involved": False,
            "summary": f"Ran {check_count} deterministic/registry check(s) in parallel",
            "error": None,
        },
        {
            "id": "evidence_synthesis",
            "name": "6. Evidence Synthesis",
            "status": "EXECUTED",
            "duration_ms": verdict_ms,
            "model_involved": llm_outcome.status == "executed",
            "summary": (
                f"Combined {len(decision.checked)} checked + {len(decision.not_checked)} unchecked item(s)"
                + (
                    f" · model-assisted escalation {escalation.from_verdict}→{escalation.to_verdict}"
                    if escalation and escalation.escalated
                    else f" · escalation gate: {escalation.reason}"
                    if escalation and llm_data
                    else ""
                )
            ),
            "error": None,
        },
        {
            "id": "llm_explanation",
            "name": "7. LLM Explanation",
            "status": (
                "EXECUTED"
                if (llm_explain_invoked and llm_explain_used)
                else "FALLBACK"
                if llm_explain_invoked
                else "NOT_EXECUTED"
            ),
            "duration_ms": explain_ms if llm_explain_invoked else None,
            "model_involved": llm_explain_invoked,
            "model": llm_model_label if llm_explain_invoked else None,
            "summary": (
                "Generated evidence-grounded explanation via LLM"
                if (llm_explain_invoked and llm_explain_used)
                else "LLM explanation rejected or unavailable; deterministic template used"
                if llm_explain_invoked
                else "Deterministic 5-language template used (LLM disabled)"
            ),
            "error": llm_explain_error,
        },
        {
            "id": "safety_validation",
            "name": "8. Safety Validation",
            "status": "EXECUTED",
            "duration_ms": safety_ms,
            "model_involved": False,
            "summary": (
                "Passed 5-language banned-word & grounding checks"
                if safety_accepted
                else f"Enforced deterministic fallback ({len(safety_rejections)} safety rejection(s))"
            ),
            "error": "; ".join(safety_rejections) if safety_rejections else None,
        },
        {
            "id": "final_verdict",
            "name": "9. Final Verdict",
            "status": "EXECUTED",
            "duration_ms": 0.0,
            "model_involved": False,
            "summary": f"{_map_risk_tier(decision.verdict)} ({decision.verdict}) · decided_by=rules",
            "error": None,
        },
    ]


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
    llm_provider: str | None = None,
    llm_model: str | None = None,
    unshorten_fn: UnshortenFn | None = None,
    domain_age_fn: DomainAgeFn | None = None,
    safe_browsing_fn: SafeBrowsingFn | None = None,
    event_log: InMemoryEventLog | None = None,
    guardian_store: GuardianStore | None = None,
) -> dict[str, Any]:
    """Run commands or the full 9-stage hybrid Kavach pipeline end to end with real telemetry."""
    t_total = time.perf_counter()
    active_provider = (llm_provider or LLM_PROVIDER).strip().lower()
    active_model = llm_model or LLM_MODEL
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
            hh = gstore.set_language(sender_phone, cmd.arg)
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
            hh = gstore.set_alerts_enabled(sender_phone, cmd.arg == "ON")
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
            counts = gstore.delete_user_data(sender_phone, event_log=elog)
            return {
                "command": "DELETE_MY_DATA",
                "deleted": counts,
                "reply": "Your Kavach records have been deleted and logged in the audit trail.",
            }
        if cmd.name == "STOP_UNSUBSCRIBE":
            gstore.set_alerts_enabled(sender_phone, False)
            return {"command": "STOP_UNSUBSCRIBE", "reply": "You have paused Kavach alerts. Send HELP anytime to resume."}
        if cmd.name == "COMPREHENSION_WONT_PAY":
            gstore.record_consent_event(hh.household_id, hh.protected_phone_hash, "USER_PAUSED", "Replied 1 (will not pay)")
            return {
                "command": "COMPREHENSION_WONT_PAY",
                "user_action": "paused",
                "reply": "Good decision. Do not pay or share any OTP. Forward any new message before acting.",
            }
        if cmd.name == "COMPREHENSION_CALL_FAMILY":
            alert = gstore.maybe_create_stop_alert(
                protected_phone=sender_phone,
                check_id=f"fam_{secrets.token_hex(4)}",
                verdict="STOP",
                scam_type="user_requested_family_call",
                private_content="Protected user replied 3 requesting a family call.",
                checked=[],
                not_checked=[],
                is_paid_event=True,
            )
            return {
                "command": "COMPREHENSION_CALL_FAMILY",
                "guardian_alert_id": alert.id if alert else None,
                "reply": (
                    "Your family guardian has been alerted to call you right away."
                    if alert
                    else "No family guardian is linked yet. Send GUARDIAN ADD <phone> or call a family member directly."
                ),
            }
        if cmd.name in {"PAID", "COMPREHENSION_ALREADY_PAID"}:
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
    intake_low_confidence = False
    intake_low_conf_reason = ""
    models_used: dict[str, str] = {"verdict": "deterministic_rules_v1"}
    expected_media_lang = reply_lang or (hh.language if hh.language_explicit else None)
    if input_type == "image" and media_bytes is not None:
        ocr = read_image_text(
            media_bytes,
            confidence_override=ocr_confidence,
            expected_lang=expected_media_lang,
        )
        effective_text = ocr.text
        intake_low_confidence = ocr.low_confidence
        intake_low_conf_reason = ocr.reason
        models_used["ocr"] = ocr.provider
    elif input_type == "audio" and media_bytes is not None:
        asr = transcribe_audio_bytes(
            media_bytes,
            lang_hint=expected_media_lang or hh.language,
            confidence_override=ocr_confidence,
        )
        effective_text = asr.text
        intake_low_confidence = asr.low_confidence
        intake_low_conf_reason = asr.reason
        models_used["asr"] = asr.provider

    artefact = normalise_input(text=effective_text, input_type=input_type, filename=filename)
    intake_ms = round((time.perf_counter() - t0) * 1000, 2)

    # 2. Deterministic extraction
    t0 = time.perf_counter()
    extraction = extract_entities(artefact.text)
    if intake_low_confidence:
        extraction = replace(
            extraction,
            low_confidence=True,
            low_confidence_reason=intake_low_conf_reason or "could_not_read",
        )
    elif artefact.input_type == "link" and not extraction.urls:
        extraction = replace(
            extraction,
            low_confidence=True,
            low_confidence_reason="could_not_read:invalid_or_incomplete_link",
        )
    extract_ms = round((time.perf_counter() - t0) * 1000, 2)

    # 3. Parallel deterministic checks + pure deterministic verdict engine FIRST
    t0 = time.perf_counter()
    check_results = run_all_checks(
        extraction,
        unshorten_fn=unshorten_fn,
        domain_age_fn=domain_age_fn,
        safe_browsing_fn=safe_browsing_fn,
    )
    checks_ms = round((time.perf_counter() - t0) * 1000, 2)

    t0 = time.perf_counter()
    decision = decide_verdict(extraction, check_results)

    # 4. Gated LLM second opinion: runs ONLY on NO_MONEY_OR_DATA_REQUEST or low-coverage PAUSE
    if _should_run_llm_second_opinion(
        decision,
        check_results,
        active_provider,
        explicit_provider=(llm_provider is not None),
    ):
        clf_outcome: ClassifierOutcome = classify_scam_signals(
            artefact.text,
            provider=active_provider,
            model=active_model,
        )
    else:
        clf_outcome = ClassifierOutcome(
            invoked=False,
            status="not_executed",
            data=None,
            telemetry={"provider": active_provider, "model": active_model, "gated_by_rules": True},
            error=None,
        )

    if clf_outcome.status == "executed" and clf_outcome.data:
        cd = clf_outcome.data
        mc = cd.get("message_context") or {}
        rh = cd.get("risk_hypotheses") or {}
        unc = cd.get("uncertainty") or {}
        llm_data_compat: dict[str, Any] = {
            "context_summary": {
                "message_summary": mc.get("meaning", ""),
                "requested_user_action": cd.get("requested_action", "none"),
                "money_or_sensitive_info_requested": cd.get("requested_action") in {"transfer_money", "share_personal_info", "update_identity_docs"},
                "urgency_or_pressure_tactics": mc.get("persuasion_techniques", []),
                "authority_impersonation_detected": bool(mc.get("authority_impersonation", False)),
                "investment_persuasion_detected": "investment_manipulation" in (cd.get("scam_signals") or []),
                "language_detected": cd.get("language_detected", "en"),
            },
            "extracted_claims": [
                {
                    "claim_text": sp.get("signal") or "scam_signal",
                    "category": "requested_action",
                    "evidence_span": sp.get("quote") if sp.get("verified_in_input") else None,
                    "span_found": bool(sp.get("verified_in_input")),
                    "span_start": sp.get("start"),
                    "span_end": sp.get("end"),
                }
                for sp in (cd.get("evidence_spans") or [])
            ],
            "scam_hypotheses": [
                {
                    "pattern": sig,
                    "observed_evidence": rh.get("observed_evidence", []),
                    "model_hypothesis": "; ".join(rh.get("possible_indicators") or []) or mc.get("meaning", ""),
                    "confidence": float(cd.get("confidence", 0.0)),
                }
                for sig in (cd.get("scam_signals") or [])
            ],
            "sender_intent": {
                "primary_intent": cd.get("sender_intent", "unclear"),
                "secondary_intents": [],
                "confidence": float(cd.get("confidence", 0.0)),
            },
            "uncertainty": {
                "missing_information": unc.get("missing_information", []),
                "ambiguous_claims": unc.get("unverified_claims", []),
                "conflicting_signals": [],
                "requires_external_verification": cd.get("verification_requirements", []),
                "cannot_reliably_infer": False,
                "reason": "; ".join(unc.get("legitimate_explanations") or []),
            },
            "message_context": mc,
            "requested_action": cd.get("requested_action", "none"),
            "scam_signals": cd.get("scam_signals", []),
            "evidence_spans": cd.get("evidence_spans", []),
            "confidence": float(cd.get("confidence", 0.0)),
        }
        llm_outcome = IntelligenceOutcome(
            invoked=True,
            status="executed",
            data=llm_data_compat,
            telemetry=clf_outcome.telemetry,
            error=None,
        )
    else:
        llm_outcome = IntelligenceOutcome(
            invoked=clf_outcome.invoked,
            status=clf_outcome.status,
            data=None,
            telemetry=clf_outcome.telemetry,
            error=clf_outcome.error,
        )
    _ = analyze_message_with_llm  # retained for direct callers/tests
    if llm_outcome.invoked:
        models_used["intelligence"] = f"{active_provider}:{active_model}"
    else:
        models_used["intelligence"] = "not_executed"

    # 5. Bounded LLM escalation gate (can only raise risk, never downgrade)
    if LLM_ESCALATION_ENABLED:
        escalation = apply_llm_escalation(decision, llm_outcome.data, check_results, extraction)
    else:
        escalation = EscalationResult(decision, False, decision.verdict, decision.verdict, "escalation_disabled")
    decision = escalation.decision
    verdict_ms = round((time.perf_counter() - t0) * 1000, 2)

    # 6. Evidence-grounded explanation + Layer-1 safety validator + optional Layer-2 judge
    t0 = time.perf_counter()
    evidence = decision.to_evidence_record()
    if reply_lang in {"ta", "en", "hi", "te", "ml"}:
        lang = reply_lang
    elif hh.language_explicit and hh.language in {"ta", "en", "hi", "te", "ml"}:
        lang = hh.language
    else:
        lang = artefact.language
    comp = produce_reply_detailed(
        evidence,
        lang=lang,
        explainer=explainer,
        provider=active_provider,
        model=active_model,
    )
    explain_ms = round((time.perf_counter() - t0) * 1000, 2)

    t_safe = time.perf_counter()
    judge = run_safety_judge(comp.final_reply, evidence, provider=active_provider)
    final_reply = comp.final_reply
    safety_accepted = comp.validation.accepted
    safety_rejections = list(comp.validation.rejection_reasons)
    if judge.violation:
        final_reply = render_template(evidence, lang=lang)
        safety_accepted = False
        safety_rejections.append(f"layer2_judge_violation:{judge.reason or 'ungrounded'}")
    safety_ms = round((time.perf_counter() - t_safe) * 1000, 2)

    models_used["explain"] = f"{active_provider}:{active_model}" if comp.llm_invoked else "deterministic_template"
    models_used["judge"] = f"{active_provider}:{active_model}" if judge.checked else "not_executed"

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

    highlighted_spans = _build_highlighted_spans(artefact.text, extraction, llm_outcome.data, serialized_checks)
    pipeline_stages = _build_pipeline_stages(
        intake_ms=intake_ms,
        extract_ms=extract_ms,
        checks_ms=checks_ms,
        verdict_ms=verdict_ms,
        explain_ms=explain_ms,
        safety_ms=safety_ms,
        llm_outcome=llm_outcome,
        llm_explain_invoked=comp.llm_invoked,
        llm_explain_error=comp.llm_error,
        llm_explain_used=comp.llm_invoked and safety_accepted and comp.llm_reply is not None,
        decision=decision,
        artefact_lang=artefact.language,
        artefact_type=artefact.input_type,
        check_count=len(check_results),
        safety_accepted=safety_accepted,
        safety_rejections=safety_rejections,
        escalation=escalation,
    )

    # 7. Consent-gated STOP guardian alert
    alert = gstore.maybe_create_stop_alert(
        protected_phone=sender_phone,
        check_id=check_id,
        verdict=decision.verdict,
        scam_type=decision.scam_type,
        private_content=artefact.text,
        checked=decision.checked,
        not_checked=decision.not_checked,
    )
    gstore.record_household_check(sender_phone, decision.verdict)

    gstore.enqueue_operator_item(
        {
            "check_id": check_id,
            "household_id": hh.household_id,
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
        decided_by="rules+llm_escalation_gate" if escalation.escalated else "rules",
        guardian_alert_sent=alert is not None,
    )
    elog.record(event)
    unavailable_count = sum(1 for c in check_results if c.status == "unavailable")
    fallback_used = (not safety_accepted) or (active_provider == "fake") or (llm_outcome.status != "executed")
    DEFAULT_METRICS.record_check(
        latency_ms=round((time.perf_counter() - t_total) * 1000, 2),
        fallback_used=fallback_used,
        model_failed=(llm_outcome.status == "fallback") or (not safety_accepted and active_provider != "fake"),
        unavailable_checks=unavailable_count,
        cost_paise=0,
    )

    # Optional TTS voice reply for Indic locales (ta/hi/te/ml) with clean fallback to text only
    tts_info: dict[str, Any] | None = None
    if lang in {"ta", "hi", "te", "ml"}:
        tts_info = asdict(synthesize_speech(final_reply, lang=lang))

    comprehension_prompt = STOP_COMPREHENSION_PROMPTS.get(lang, STOP_COMPREHENSION_PROMPTS["en"]) if decision.verdict == "STOP" else None

    return {
        "check_id": check_id,
        "input_type": artefact.input_type,
        "input_language": artefact.language,
        "is_code_mixed": artefact.is_code_mixed,
        "reply_language": lang,
        "money_credential_intent": extraction.money_credential_intent,
        "verdict": decision.verdict,
        "risk_tier": _map_risk_tier(decision.verdict),
        "scam_type": decision.scam_type,
        "reasons": decision.reasons,
        "checked": decision.checked,
        "not_checked": decision.not_checked,
        "required_links": decision.required_links,
        "missing_information": decision.missing_information,
        "recommended_next_action": decision.recommended_next_action,
        "evidence_items": evidence_items,
        "verification_summary": verification_counts,
        "highlighted_spans": highlighted_spans,
        "scam_classifier": clf_outcome.data,
        "is_informational_notice": extraction.is_informational_notice,
        "llm_intelligence": llm_outcome.data,
        "llm_status": llm_outcome.status,
        "llm_telemetry": llm_outcome.telemetry,
        "llm_error": llm_outcome.error,
        "template_reply": comp.template_reply,
        "llm_reply": comp.llm_reply,
        "reply": final_reply,
        "comprehension_prompt": comprehension_prompt,
        "tts": tts_info,
        "safety_accepted": safety_accepted,
        "safety_rejections": safety_rejections,
        "fallback_used": fallback_used,
        "judge": asdict(judge),
        "models_used": models_used,
        "pipeline_stages": pipeline_stages,
        "stage_timings_ms": {
            "intake_ms": intake_ms,
            "extract_ms": extract_ms,
            "llm_intelligence_ms": float(llm_outcome.telemetry.get("latency_ms", 0.0)) if llm_outcome.invoked else 0.0,
            "checks_ms": checks_ms,
            "verdict_ms": verdict_ms,
            "explain_and_safety_ms": round(explain_ms + safety_ms, 2),
        },
        "guardian_alert_id": alert.id if alert else None,
        "entities": redacted_entities,
        "checks": serialized_checks,
        "latency_ms": latency_ms,
        "decided_by": "rules+llm_escalation_gate" if escalation.escalated else "rules",
        "llm_escalation": {
            "enabled": LLM_ESCALATION_ENABLED,
            "escalated": escalation.escalated,
            "from_verdict": escalation.from_verdict,
            "to_verdict": escalation.to_verdict,
            "reason": escalation.reason,
            "vetoed_by": escalation.vetoed_by,
        },
    }


def stream_check_pipeline(
    *,
    text: str = "",
    input_type: InputType | None = None,
    filename: str | None = None,
    reply_lang: str | None = None,
    sender_phone: str = "+919000000000",
    household_id: str | None = None,
    llm_provider: str | None = None,
    llm_model: str | None = None,
) -> Iterator[tuple[str, dict[str, Any]]]:
    """Yield staged pipeline events: Stage 1 immediate deterministic findings, then Stage 2 final hybrid result."""
    artefact = normalise_input(text=text, input_type=input_type, filename=filename)
    extraction = extract_entities(artefact.text)
    check_results = run_all_checks(extraction)
    decision = decide_verdict(extraction, check_results)
    yield (
        "deterministic_ready",
        {
            "stage": "deterministic_verification",
            "verdict": decision.verdict,
            "risk_tier": _map_risk_tier(decision.verdict),
            "scam_type": decision.scam_type,
            "reasons": decision.reasons,
            "checked": decision.checked,
            "not_checked": decision.not_checked,
            "evidence_items": [c.to_evidence_item() for c in check_results],
            "llm_pending": (llm_provider or LLM_PROVIDER).strip().lower() != "fake",
        },
    )
    full = run_check_pipeline(
        text=text,
        input_type=input_type,
        filename=filename,
        reply_lang=reply_lang,
        sender_phone=sender_phone,
        household_id=household_id,
        llm_provider=llm_provider,
        llm_model=llm_model,
    )
    yield ("final_ready", full)
