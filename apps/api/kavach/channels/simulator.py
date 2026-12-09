"""Local deterministic WhatsApp simulator & full pipeline runner."""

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
from kavach.events.log import DEFAULT_EVENT_LOG, CheckEvent, InMemoryEventLog, utc_now_iso
from kavach.explain.explainer import produce_reply
from kavach.extract.entities import extract_entities
from kavach.intake.normalise import InputType, normalise_input
from kavach.providers.base import Explainer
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
    reply_lang: str | None = None,
    household_id: str = "hh_sim",
    age_band: str = "55+",
    guardian_relationship: str = "adult_child",
    explainer: Explainer | None = None,
    unshorten_fn: UnshortenFn | None = None,
    domain_age_fn: DomainAgeFn | None = None,
    safe_browsing_fn: SafeBrowsingFn | None = None,
    event_log: InMemoryEventLog | None = None,
) -> dict[str, Any]:
    """Run the full deterministic Kavach pipeline end to end and log the CheckEvent."""
    t0 = time.perf_counter()
    artefact = normalise_input(text=text, input_type=input_type, filename=filename)
    extraction = extract_entities(artefact.text)
    check_results = run_all_checks(
        extraction,
        unshorten_fn=unshorten_fn,
        domain_age_fn=domain_age_fn,
        safe_browsing_fn=safe_browsing_fn,
    )
    decision = decide_verdict(extraction, check_results)
    evidence = decision.to_evidence_record()
    lang = reply_lang if reply_lang in {"ta", "en"} else artefact.language
    validation = produce_reply(evidence, lang=lang, explainer=explainer)
    latency_ms = int((time.perf_counter() - t0) * 1000)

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

    event = CheckEvent(
        check_id=check_id,
        household_id=household_id,
        age_band=age_band,
        guardian_relationship=guardian_relationship,
        timestamp=utc_now_iso(),
        artefact_type=artefact.input_type,
        input_language=artefact.language,
        money_credential_intent=extraction.money_credential_intent,
        entities=redacted_entities,
        checks=serialized_checks,
        verdict=decision.verdict,
        advice_text=validation.final_text,
        response_time_ms=latency_ms,
        decided_by="rules",
    )
    (event_log if event_log is not None else DEFAULT_EVENT_LOG).record(event)

    return {
        "check_id": check_id,
        "input_type": artefact.input_type,
        "input_language": artefact.language,
        "reply_language": lang,
        "money_credential_intent": extraction.money_credential_intent,
        "verdict": decision.verdict,
        "scam_type": decision.scam_type,
        "reasons": decision.reasons,
        "checked": decision.checked,
        "not_checked": decision.not_checked,
        "required_links": decision.required_links,
        "reply": validation.final_text,
        "safety_accepted": validation.accepted,
        "safety_rejections": validation.rejection_reasons,
        "entities": redacted_entities,
        "checks": serialized_checks,
        "latency_ms": latency_ms,
        "decided_by": "rules",
    }
