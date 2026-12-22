"""Round A Follow-up 2 TDD tests for Item 3 (retention + phone_e164 encryption) and Item 4 (/check/text edge cases)."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from kavach import config as cfg_mod
from kavach import main as main_mod
from kavach.db.models import Base, Guardian, GuardianAlert
from kavach.guardian.store import GuardianStore
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker


def test_item3_private_content_expires_automatically_after_ttl(tmp_path: Path) -> None:
    """GuardianAlert.private_content must expire and be purged after PRIVATE_CONTENT_TTL_HOURS (default 24h)."""
    assert getattr(cfg_mod, "PRIVATE_CONTENT_TTL_HOURS", None) == 24

    db_url = f"sqlite:///{tmp_path / 'retention.db'}"
    engine = create_engine(db_url, future=True)
    Base.metadata.create_all(bind=engine)
    sf = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

    store = GuardianStore(session_factory=sf)
    store.link_guardian("+919800001111", "+919800002222", guardian_name="Daughter")
    alert = store.maybe_create_stop_alert(
        protected_phone="+919800001111",
        check_id="chk_exp_1",
        verdict="STOP",
        scam_type="otp_scam",
        private_content="SECRET_RAW_SCAM_MESSAGE_999",
        checked=["rule_otp"],
        not_checked=[],
    )
    assert alert is not None
    # Backdate sent_at to 25 hours ago
    old_ts = datetime.now(timezone.utc) - timedelta(hours=25)
    alert.sent_at = old_ts.isoformat()
    store._persist_alert(alert)

    purged = store.purge_expired_private_content(ttl_hours=24)
    assert purged == 1
    assert store.alerts[alert.id]._private_content == ""

    # Confirm DB row is also purged
    with sf() as db:
        row = db.scalar(select(GuardianAlert).where(GuardianAlert.id == alert.id))
        assert row is not None
        assert row.private_content == ""


def test_item3_guardian_phone_e164_is_encrypted_at_rest_in_db(tmp_path: Path) -> None:
    """Guardian.phone_e164 cannot be one-way hashed (needed for outbound WhatsApp), so it must be encrypted at rest."""
    db_url = f"sqlite:///{tmp_path / 'enc.db'}"
    engine = create_engine(db_url, future=True)
    Base.metadata.create_all(bind=engine)
    sf = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

    store = GuardianStore(session_factory=sf)
    store.link_guardian("+919811112222", "+919876543210", guardian_name="Son")

    # Raw DB column must NOT contain plaintext phone number
    with sf() as db:
        g_row = db.scalar(select(Guardian))
        assert g_row is not None
        assert g_row.phone_e164 is not None
        assert "+919876543210" not in g_row.phone_e164
        assert g_row.phone_e164.startswith("enc:v1:")

    # Reloading store from DB decrypts cleanly for outbound delivery
    reloaded = GuardianStore(session_factory=sf)
    hhs = list(reloaded.households.values())
    assert len(hhs) == 1
    assert hhs[0].guardian_phone_e164 == "+919876543210"


def test_item4_check_text_edge_cases_and_no_raw_message_logging(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """POST /check/text must handle empty, over-length, non-UTF8, rate limits, and never log raw message text."""
    main_mod.reset_rate_limiter()
    client = TestClient(main_mod.app)

    # 1. Empty / whitespace-only text -> 422 validation error (never 500)
    r_empty = client.post("/check/text", json={"text": "   ", "reply_lang": "en"})
    assert r_empty.status_code == 422

    # 2. Over-length text (> 10,000 chars) -> 422 / 413 rejected
    r_long = client.post("/check/text", json={"text": "A" * 12000, "reply_lang": "en"})
    assert r_long.status_code in {413, 422}

    # 3. Non-UTF8 raw body -> 400 or 422 (never 500)
    r_bad_utf8 = client.post(
        "/check/text",
        content=b'{"text": "\xff\xfe\xfd", "reply_lang": "en"}',
        headers={"Content-Type": "application/json"},
    )
    assert r_bad_utf8.status_code in {400, 422}

    # 4. No raw-message logging
    canary = "CANARY_SECRET_RAW_TEXT_77319"
    with caplog.at_level(logging.DEBUG, logger="kavach"):
        r_ok = client.post(
            "/check/text",
            json={"text": f"{canary} pay Rs 5000 to scam@okaxis", "reply_lang": "en"},
        )
    assert r_ok.status_code == 200
    combined_logs = "\n".join(rec.getMessage() for rec in caplog.records)
    assert canary not in combined_logs

    # 5. Rate limit hit -> 429
    main_mod.reset_rate_limiter()
    monkeypatch.setattr(main_mod, "RATE_LIMIT_REQUESTS", 2)
    assert client.post("/check/text", json={"text": "Hello 1", "reply_lang": "en"}).status_code == 200
    assert client.post("/check/text", json={"text": "Hello 2", "reply_lang": "en"}).status_code == 200
    r_429 = client.post("/check/text", json={"text": "Hello 3", "reply_lang": "en"})
    assert r_429.status_code == 429
    main_mod.reset_rate_limiter()
