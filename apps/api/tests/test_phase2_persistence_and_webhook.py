"""TDD regression tests for Phase 2 review blockers (Items 8-12).

Item 8:  SQLAlchemy persistence across restart + Alembic migrations.
Item 9:  WhatsApp webhook BackgroundTasks + send_whatsapp_text + guardian template + rate-limit exemption.
Item 10: E.164 phone normalisation before hashing.
Item 11: DELETE MY DATA removes user data everywhere (households, alerts, operator queue, events, DB).
Item 12: LANG command persists and controls reply language on subsequent checks.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from kavach import main as main_mod
from kavach.auth import hash_identifier, normalise_phone_e164
from kavach.channels import whatsapp as wa_mod
from kavach.channels.simulator import run_check_pipeline
from kavach.db.models import Base
from kavach.events.log import InMemoryEventLog
from kavach.guardian.store import GuardianStore
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


# ---------------------------------------------------------------------------
# Item 10: E.164 phone normalisation before hashing
# ---------------------------------------------------------------------------
def test_item10_phone_e164_normalisation_and_consistent_hashing() -> None:
    variants = [
        "9876543210",
        "09876543210",
        "919876543210",
        "+919876543210",
        "+91 98765-43210",
        "91 98765 43210",
    ]
    normalised = {normalise_phone_e164(v) for v in variants}
    assert normalised == {"+919876543210"}

    hashes = {hash_identifier(v) for v in variants}
    assert len(hashes) == 1, f"Expected identical hash across phone formats, got {hashes}"


# ---------------------------------------------------------------------------
# Item 8: SQLAlchemy persistence across restart + Alembic upgrade head
# ---------------------------------------------------------------------------
def test_item8_persistence_survives_store_reload(tmp_path: Path) -> None:
    db_file = tmp_path / "kavach_persist.db"
    engine = create_engine(f"sqlite:///{db_file}", future=True, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    store1 = GuardianStore(session_factory=session_factory)
    elog1 = InMemoryEventLog(session_factory=session_factory)

    run_check_pipeline(
        text="GUARDIAN ADD +919222200001",
        sender_phone="+919111100001",
        guardian_store=store1,
        event_log=elog1,
    )
    run_check_pipeline(
        text="LANG HI",
        sender_phone="+919111100001",
        guardian_store=store1,
        event_log=elog1,
    )
    res = run_check_pipeline(
        text="SEBI registered advisor 5% daily guaranteed profit send ₹20000 to fast@okaxis",
        sender_phone="+919111100001",
        guardian_store=store1,
        event_log=elog1,
    )
    assert res["verdict"] == "STOP"
    check_id = res["check_id"]
    alert_id = res["guardian_alert_id"]
    assert alert_id is not None

    store1.record_operator_review(
        check_id=check_id,
        operator_id="op_test",
        suggested_verdict="STOP",
        final_verdict="STOP",
        notes="Confirmed scam",
    )

    # Simulate full process restart with brand-new instances pointed at the same DB
    store2 = GuardianStore(session_factory=session_factory)
    elog2 = InMemoryEventLog(session_factory=session_factory)

    p_hash = hash_identifier("+919111100001")
    assert p_hash in store2.households
    assert store2.households[p_hash].language == "hi"
    assert store2.households[p_hash].guardian_phone_hash == hash_identifier("+919222200001")
    assert alert_id in store2.alerts
    assert any(q["check_id"] == check_id for q in store2.operator_queue)
    assert any(r["check_id"] == check_id for r in store2.operator_reviews)
    assert any(a["action"] == "GUARDIAN_ADD" for a in store2.audit_log)
    assert any(e["check_id"] == check_id for e in elog2.list_all())
    engine.dispose()


def test_item8_alembic_migration_upgrade_head(tmp_path: Path) -> None:
    api_root = Path(__file__).resolve().parents[1]
    alembic_ini = api_root / "alembic.ini"
    assert alembic_ini.exists(), "alembic.ini must exist in apps/api"

    db_file = tmp_path / "alembic_test.db"
    env = {"KAVACH_DATABASE_URL": f"sqlite:///{db_file}"}
    import os

    full_env = {**os.environ, **env}
    proc = subprocess.run(
        [sys.executable, "-m", "alembic", "-c", str(alembic_ini), "upgrade", "head"],
        cwd=str(api_root),
        env=full_env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"alembic upgrade head failed:\n{proc.stdout}\n{proc.stderr}"
    assert db_file.exists()


# ---------------------------------------------------------------------------
# Item 9: Webhook sends reply, notifies guardian via template, exempt from IP rate limit
# ---------------------------------------------------------------------------
def test_item9_webhook_sends_reply_notifies_guardian_and_bypasses_ip_rate_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    wa_mod.clear_seen_messages()
    main_mod.reset_rate_limiter()
    main_mod.DEFAULT_GUARDIAN_STORE.clear()
    main_mod.DEFAULT_EVENT_LOG.clear()

    sent_texts: list[dict[str, Any]] = []
    sent_templates: list[dict[str, Any]] = []

    def _fake_send_text(to_phone: str, body: str, **_kwargs: Any) -> dict[str, Any]:
        sent_texts.append({"to": to_phone, "body": body})
        return {"status": "sent", "sent": True}

    def _fake_send_template(
        to_phone: str,
        template_name: str,
        *,
        language_code: str = "en",
        body_params: list[str] | None = None,
        **_kwargs: Any,
    ) -> dict[str, Any]:
        sent_templates.append(
            {
                "to": to_phone,
                "template_name": template_name,
                "language_code": language_code,
                "body_params": body_params or [],
            }
        )
        return {"status": "sent", "sent": True}

    monkeypatch.setattr(wa_mod, "WHATSAPP_APP_SECRET", "webhook-test-secret")
    monkeypatch.setattr(main_mod, "send_whatsapp_text", _fake_send_text)
    monkeypatch.setattr(main_mod, "send_whatsapp_template", _fake_send_template)
    # Set a tiny rate limit (1 req) to prove signed webhook is exempt
    monkeypatch.setattr(main_mod, "RATE_LIMIT_REQUESTS", 1)

    protected = "+919666600001"
    guardian = "+919666600002"
    main_mod.DEFAULT_GUARDIAN_STORE.link_guardian(protected, guardian, guardian_name="Priya")

    client = TestClient(main_mod.app)

    # Exhaust IP rate limit on a regular route
    assert client.get("/public/stats").status_code == 200
    assert client.get("/public/stats").status_code == 429

    # Signed WhatsApp webhook MUST still succeed (exempt from per-IP rate limit)
    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "id": "wamid.item9.001",
                                    "from": protected,
                                    "text": {
                                        "body": "SEBI advisor 3% daily returns guaranteed, send ₹20000 to scam@okaxis"
                                    },
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }
    raw = json.dumps(payload).encode("utf-8")
    sig = "sha256=" + hmac.new(b"webhook-test-secret", raw, hashlib.sha256).hexdigest()

    resp = client.post("/webhooks/whatsapp", content=raw, headers={"X-Hub-Signature-256": sig})
    assert resp.status_code == 200, f"Expected 200 for signed webhook despite IP rate limit, got {resp.status_code}"

    # Background task must have called send_whatsapp_text with the verdict reply + STOP comprehension check
    assert len(sent_texts) == 2
    assert sent_texts[0]["to"] == protected
    assert sent_texts[0]["body"]
    assert "1 =" in sent_texts[1]["body"] and "2 =" in sent_texts[1]["body"] and "3 =" in sent_texts[1]["body"]

    # Guardian must be notified via approved template (required outside 24h window) without leaking content
    assert len(sent_templates) == 1
    assert sent_templates[0]["to"] == guardian
    assert "scam@okaxis" not in json.dumps(sent_templates[0])
    main_mod.reset_rate_limiter()


# ---------------------------------------------------------------------------
# Item 11: DELETE MY DATA purges everything (households, alerts, queue, events, DB)
# ---------------------------------------------------------------------------
def test_item11_delete_my_data_purges_queue_events_and_db(tmp_path: Path) -> None:
    db_file = tmp_path / "kavach_delete.db"
    engine = create_engine(f"sqlite:///{db_file}", future=True, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    store = GuardianStore(session_factory=session_factory)
    elog = InMemoryEventLog(session_factory=session_factory)

    phone = "+919555500001"
    other_phone = "+919555500002"
    store.link_guardian(phone, "+919555500099")

    res_user = run_check_pipeline(
        text="SEBI registered 4% daily guaranteed returns pay ₹15000 to fraud@okaxis",
        sender_phone=phone,
        guardian_store=store,
        event_log=elog,
    )
    res_other = run_check_pipeline(
        text="Pay ₹1000 to unknown@ybl",
        sender_phone=other_phone,
        guardian_store=store,
        event_log=elog,
    )
    user_cid = res_user["check_id"]
    other_cid = res_other["check_id"]

    # Confirm user data is in queue and event log before deletion
    assert any(q["check_id"] == user_cid for q in store.operator_queue)
    assert any(e["check_id"] == user_cid for e in elog.list_all())

    del_res = run_check_pipeline(
        text="DELETE MY DATA",
        sender_phone=phone,
        guardian_store=store,
        event_log=elog,
    )
    assert del_res["command"] == "DELETE_MY_DATA"
    assert del_res["deleted"]["households_removed"] == 1
    assert del_res["deleted"]["alerts_removed"] >= 1
    assert del_res["deleted"]["queue_items_removed"] >= 1
    assert del_res["deleted"]["events_removed"] >= 1

    # User data must be gone from memory AND from a reloaded DB store
    assert not any(q["check_id"] == user_cid for q in store.operator_queue)
    assert not any(e["check_id"] == user_cid for e in elog.list_all())
    # Other user's data must remain untouched
    assert any(q["check_id"] == other_cid for q in store.operator_queue)
    assert any(e["check_id"] == other_cid for e in elog.list_all())

    reloaded_store = GuardianStore(session_factory=session_factory)
    reloaded_elog = InMemoryEventLog(session_factory=session_factory)
    assert hash_identifier(phone) not in reloaded_store.households
    assert not any(q["check_id"] == user_cid for q in reloaded_store.operator_queue)
    assert not any(e["check_id"] == user_cid for e in reloaded_elog.list_all())
    engine.dispose()


# ---------------------------------------------------------------------------
# Item 12: LANG sets the reply language for later checks
# ---------------------------------------------------------------------------
def test_item12_lang_command_sets_reply_language_for_later_checks() -> None:
    store = GuardianStore()
    elog = InMemoryEventLog()
    phone = "+919444400001"

    r_lang = run_check_pipeline(
        text="LANG HI",
        sender_phone=phone,
        guardian_store=store,
        event_log=elog,
    )
    assert r_lang["command"] == "LANG"
    assert r_lang["language"] == "hi"

    # Send an English scam message WITHOUT passing reply_lang
    r_check = run_check_pipeline(
        text="SEBI registered advisor 3% daily returns guaranteed, send ₹10000 to scam@okaxis",
        sender_phone=phone,
        guardian_store=store,
        event_log=elog,
    )
    assert r_check["reply_language"] == "hi"
    # Reply should contain Devanagari Hindi script
    assert any("\u0900" <= ch <= "\u097f" for ch in r_check["reply"])
