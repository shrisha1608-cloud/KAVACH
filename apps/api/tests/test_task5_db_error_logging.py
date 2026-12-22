"""Task 5 TDD tests: stop silently swallowing SQLAlchemyError in events/log.py and expose in /health."""

from __future__ import annotations

import logging
from typing import Any

import pytest
from fastapi.testclient import TestClient
from kavach import main as main_mod
from kavach.channels.simulator import run_check_pipeline
from kavach.events.log import InMemoryEventLog
from sqlalchemy.exc import OperationalError


class _FailingSession:
    def __enter__(self) -> _FailingSession:
        return self

    def __exit__(self, *_args: Any) -> None:
        return None

    def scalars(self, _stmt: Any) -> Any:
        class _Empty:
            def all(self) -> list[Any]:
                return []

        return _Empty()

    def merge(self, _obj: Any) -> None:
        raise OperationalError("INSERT INTO checks", {}, Exception("disk full"))

    def add(self, _obj: Any) -> None:
        pass

    def commit(self) -> None:
        pass


def test_task5_db_write_error_is_logged_counted_exposed_in_health_and_verdict_still_returns(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def _failing_factory() -> _FailingSession:
        return _FailingSession()

    log_store = InMemoryEventLog(session_factory=_failing_factory)  # type: ignore[arg-type]
    monkeypatch.setattr(main_mod, "DEFAULT_EVENT_LOG", log_store)

    secret_msg = "SEBI guaranteed 3% daily returns pay Rs 25000 to scam.user@okaxis phone 9876543210"
    with caplog.at_level(logging.ERROR, logger="kavach.events"):
        result = run_check_pipeline(
            text=secret_msg,
            reply_lang="en",
            sender_phone="+919876543210",
            event_log=log_store,
        )

    # 1. Verdict path still succeeds fail-safe
    assert result["verdict"] == "STOP"
    # 2. Failure counter incremented
    assert log_store.db_write_failures >= 1
    # 3. Logged with exception details, without PII or raw message text
    assert "db write failed" in caplog.text.lower()
    assert "9876543210" not in caplog.text
    assert "scam.user@okaxis" not in caplog.text
    # 4. /health exposes the failure counter and unhealthy flag
    client = TestClient(main_mod.app)
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["event_log_db_failures"] >= 1
    assert body["event_log_db_healthy"] is False
