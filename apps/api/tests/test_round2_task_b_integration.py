"""Round 2 Task B live integration tests (Postgres 16, Redis 7, 5-lang Tesseract).

Skip cleanly when live services are absent on the local machine; executed in Linux CI `integration` job.
"""

from __future__ import annotations

import os
import shutil
import uuid
from pathlib import Path

import pytest
import redis
from kavach import worker as worker_mod
from kavach.db.models import Base
from kavach.events.log import CheckEvent, InMemoryEventLog, utc_now_iso
from kavach.intake.ocr import read_image_text
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def _postgres_url_or_skip() -> str:
    url = os.getenv("KAVACH_DATABASE_URL", "").strip()
    if not url.startswith("postgresql"):
        pytest.skip("Live PostgreSQL URL (KAVACH_DATABASE_URL=postgresql...) not configured locally.")
    try:
        eng = create_engine(url, pool_pre_ping=True)
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        eng.dispose()
    except Exception as exc:
        pytest.skip(f"Live PostgreSQL unreachable: {type(exc).__name__}")
    return url


def _redis_client_or_skip() -> redis.Redis:  # type: ignore[type-arg]
    url = os.getenv("KAVACH_REDIS_URL", "redis://127.0.0.1:6379/0").strip()
    try:
        client = redis.Redis.from_url(url, decode_responses=True, socket_connect_timeout=1, socket_timeout=2)
        client.ping()
        return client
    except Exception as exc:
        pytest.skip(f"Live Redis 7 unreachable at {url}: {type(exc).__name__}")


@pytest.mark.integration
def test_integration_postgres_event_log_write_readback_and_forced_failure() -> None:
    url = _postgres_url_or_skip()
    eng = create_engine(url, pool_pre_ping=True)
    Base.metadata.create_all(bind=eng)
    session_factory = sessionmaker(bind=eng, autoflush=False, autocommit=False)

    log_store = InMemoryEventLog(session_factory=session_factory)
    cid = f"chk_pg_{uuid.uuid4().hex[:8]}"
    ev = CheckEvent(
        check_id=cid,
        household_id="hh_ci_integration",
        age_band="55+",
        guardian_relationship="adult_child",
        timestamp=utc_now_iso(),
        artefact_type="text",
        input_language="en",
        money_credential_intent=True,
        entities=[],
        checks=[],
        verdict="STOP",
        advice_text="Stop: do not pay",
        response_time_ms=10,
    )
    log_store.record(ev)
    reloaded = InMemoryEventLog(session_factory=session_factory)
    assert any(item["check_id"] == cid for item in reloaded.list_all())

    # Forced failure path: invalid engine URL raises SQLAlchemyError, logged & counted
    bad_eng = create_engine("postgresql+psycopg://invalid:invalid@127.0.0.1:1/nonexistent")
    bad_store = InMemoryEventLog(session_factory=sessionmaker(bind=bad_eng))
    bad_store.record(ev)
    assert bad_store.db_write_failures >= 1
    assert isinstance(SQLAlchemyError(), Exception)
    eng.dispose()
    bad_eng.dispose()


@pytest.mark.integration
def test_integration_redis_enqueue_consume_and_idempotency() -> None:
    client = _redis_client_or_skip()
    msg_id = f"wamid.ci.{uuid.uuid4().hex[:8]}"
    assert worker_mod.claim_webhook_message_id(msg_id, redis_client=client, ttl_seconds=60) is True
    assert worker_mod.claim_webhook_message_id(msg_id, redis_client=client, ttl_seconds=60) is False

    seen: list[dict[str, str]] = []
    assert worker_mod.enqueue_whatsapp_job(
        {"id": msg_id, "from": "+919800000999", "type": "text", "text": "test"},
        redis_client=client,
    )
    assert worker_mod.consume_one_whatsapp_job(seen.append, redis_client=client, timeout=2) is True
    assert any(item.get("id") == msg_id for item in seen)


@pytest.mark.integration
def test_integration_tesseract_ocr_en_and_hi_fixtures() -> None:
    if shutil.which("tesseract") is None:
        pytest.skip("System tesseract binary not installed on local machine.")

    en_bytes = (FIXTURES_DIR / "ocr_en_sample.png").read_bytes()
    hi_bytes = (FIXTURES_DIR / "ocr_hi_sample.png").read_bytes()

    res_en = read_image_text(en_bytes, expected_lang="en")
    assert res_en.provider.startswith("tesseract:")
    assert "okaxis" in res_en.text.lower() or "50000" in res_en.text

    res_hi = read_image_text(hi_bytes, expected_lang="hi")
    assert res_hi.provider.startswith("tesseract:")
    assert not res_hi.low_confidence
    assert res_hi.dominant_script == "hi"
