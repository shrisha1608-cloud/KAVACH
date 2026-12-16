"""Phase 5 tests: senior WhatsApp reply format, STOP 1/2/3 comprehension flow, and Indic TTS fallback."""

from __future__ import annotations

from kavach.channels.simulator import run_check_pipeline
from kavach.events.log import InMemoryEventLog
from kavach.explain.templates import VERDICT_EMOJIS, render_template
from kavach.guardian.store import GuardianStore
from kavach.providers.base import EvidenceRecord
from kavach.safety.validator import validate_reply


def test_senior_reply_format_max_three_lines_plus_action_and_emoji_first() -> None:
    for verdict in ("STOP", "PAUSE", "PROCEED_AFTER_NAMED_CHECK", "NO_MONEY_OR_DATA_REQUEST"):
        ev = EvidenceRecord(
            verdict=verdict,
            scam_type=None,
            checked=["scam_rules: passed"],
            not_checked=["SEBI Check"],
            required_links=["https://siportal.sebi.gov.in/intermediary/sebi-check"],
            reasons=["test"],
        )
        for lang in ("en", "ta", "hi", "te", "ml"):
            rendered = render_template(ev, lang=lang)
            lines = [ln for ln in rendered.splitlines() if ln.strip()]
            assert len(lines) <= 4, f"Expected <= 3 short lines + 1 action, got {len(lines)}: {rendered}"
            assert lines[0].startswith(VERDICT_EMOJIS[verdict])
            assert validate_reply(rendered, ev, lang=lang).accepted is True


def test_stop_comprehension_check_and_1_2_3_routing() -> None:
    store = GuardianStore()
    elog = InMemoryEventLog()
    protected = "+919333300001"
    guardian = "+919333300002"
    store.link_guardian(protected, guardian, guardian_name="Priya")

    r_stop = run_check_pipeline(
        text="SEBI advisor 3% daily returns guaranteed send Rs 20000 to scam@okaxis",
        reply_lang="ta",
        sender_phone=protected,
        guardian_store=store,
        event_log=elog,
    )
    assert r_stop["verdict"] == "STOP"
    assert r_stop["comprehension_prompt"] is not None
    assert "1 =" in r_stop["comprehension_prompt"] and "2 =" in r_stop["comprehension_prompt"] and "3 =" in r_stop["comprehension_prompt"]
    # Indic TTS metadata returned cleanly with text fallback
    assert r_stop["tts"] is not None and r_stop["tts"]["language"] == "ta"

    # Reply 1 -> paused acknowledgement
    r1 = run_check_pipeline(text="1", sender_phone=protected, guardian_store=store, event_log=elog)
    assert r1["command"] == "COMPREHENSION_WONT_PAY"
    assert r1["user_action"] == "paused"

    # Reply 2 -> PAID recovery pack (1930 + no-guarantee line)
    r2 = run_check_pipeline(text="2", reply_lang="en", sender_phone=protected, guardian_store=store, event_log=elog)
    assert r2["command"] == "PAID"
    assert "1930" in r2["reply"]
    assert "not guaranteed" in r2["reply"].lower()

    # Reply 3 -> triggers guardian alert
    r3 = run_check_pipeline(text="3", sender_phone=protected, guardian_store=store, event_log=elog)
    assert r3["command"] == "COMPREHENSION_CALL_FAMILY"
    assert r3["guardian_alert_id"] is not None
