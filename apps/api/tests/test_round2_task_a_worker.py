"""Round 2 Task A TDD tests: fakeredis worker, Redis SET NX idempotency, 3-attempt retry+DLQ, SIGTERM, Redis-down 200 fallback."""

from __future__ import annotations

import hashlib
import hmac
import json
import signal
from pathlib import Path
from typing import Any

import fakeredis
import pytest
from fastapi.testclient import TestClient
from kavach import main as main_mod
from kavach import worker as worker_mod
from kavach.config import REPO_ROOT


def test_task_a_docker_compose_starts_worker_service() -> None:
    compose = (Path(REPO_ROOT) / "docker-compose.yml").read_text(encoding="utf-8")
    assert "worker:" in compose
    assert 'command: ["python", "-m", "kavach.worker"]' in compose


def test_task_a_webhook_idempotency_via_fakeredis_set_nx_ttl() -> None:
    fake_r = fakeredis.FakeRedis(decode_responses=True)
    assert worker_mod.claim_webhook_message_id("wamid.idem.001", redis_client=fake_r, ttl_seconds=600) is True
    # Second delivery of same message_id must be rejected as duplicate
    assert worker_mod.claim_webhook_message_id("wamid.idem.001", redis_client=fake_r, ttl_seconds=600) is False
    assert fake_r.ttl(f"{worker_mod.WHATSAPP_IDEM_PREFIX}wamid.idem.001") > 0


def test_task_a_worker_retries_3_times_with_backoff_before_dlq(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_r = fakeredis.FakeRedis(decode_responses=True)
    sleeps: list[float] = []
    monkeypatch.setattr(worker_mod.time, "sleep", sleeps.append)

    # Case 1: fails twice, succeeds on 3rd attempt -> NO DLQ entry
    worker_mod.enqueue_whatsapp_job(
        {"id": "wamid.retry.ok", "from": "+919800000201", "type": "text", "text": "test"},
        redis_client=fake_r,
    )
    calls_ok = {"n": 0}

    def _flaky_ok(_msg: dict[str, str]) -> None:
        calls_ok["n"] += 1
        if calls_ok["n"] < 3:
            raise RuntimeError("transient error")

    assert worker_mod.consume_one_whatsapp_job(_flaky_ok, redis_client=fake_r, timeout=1) is True
    assert calls_ok["n"] == 3
    assert fake_r.llen(worker_mod.WHATSAPP_DLQ_KEY) == 0
    assert len(sleeps) == 2

    # Case 2: fails all 3 attempts -> pushed to DLQ with attempts=3
    sleeps.clear()
    worker_mod.enqueue_whatsapp_job(
        {"id": "wamid.retry.fail", "from": "+919800000202", "type": "text", "text": "test"},
        redis_client=fake_r,
    )
    calls_fail = {"n": 0}

    def _always_fail(_msg: dict[str, str]) -> None:
        calls_fail["n"] += 1
        raise RuntimeError("permanent error")

    assert worker_mod.consume_one_whatsapp_job(_always_fail, redis_client=fake_r, timeout=1) is True
    assert calls_fail["n"] == 3
    assert fake_r.llen(worker_mod.WHATSAPP_DLQ_KEY) == 1
    dlq_item = json.loads(fake_r.lrange(worker_mod.WHATSAPP_DLQ_KEY, 0, -1)[0])
    assert dlq_item["attempts"] == 3
    assert dlq_item["job"]["id"] == "wamid.retry.fail"


def test_task_a_graceful_sigterm_completes_inflight_job_without_loss() -> None:
    fake_r = fakeredis.FakeRedis(decode_responses=True)
    worker_mod.enqueue_whatsapp_job(
        {"id": "wamid.sigterm.01", "from": "+919800000203", "type": "text", "text": "inflight"},
        redis_client=fake_r,
    )
    completed: list[str] = []

    def _processor_triggers_sigterm(msg: dict[str, str]) -> None:
        worker_mod._handle_shutdown_signal(signal.SIGTERM, None)
        completed.append(msg["id"])

    worker_mod.reset_shutdown_flag()
    worker_mod.run_worker_loop(
        _processor_triggers_sigterm,
        redis_client=fake_r,
        poll_timeout=1,
        max_iterations=5,
    )
    assert completed == ["wamid.sigterm.01"]
    assert fake_r.llen(worker_mod.WHATSAPP_QUEUE_KEY) == 0
    worker_mod.reset_shutdown_flag()


def test_task_a_redis_down_at_webhook_time_returns_200_and_falls_back_safely(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import kavach.channels.whatsapp as wa_mod

    class _DeadRedis:
        def set(self, *_a: Any, **_kw: Any) -> Any:
            raise ConnectionError("redis unreachable")

        def rpush(self, *_a: Any, **_kw: Any) -> Any:
            raise ConnectionError("redis unreachable")

    sent: list[dict[str, Any]] = []
    def _record_sent(to: str, body: str) -> bool:
        sent.append({"to": to, "body": body})
        return True

    monkeypatch.setattr(wa_mod, "WHATSAPP_APP_SECRET", "task-a-secret")
    monkeypatch.setattr(main_mod, "ENVIRONMENT", "production")
    monkeypatch.setattr(main_mod, "USE_REDIS_QUEUE", True)
    monkeypatch.setattr(worker_mod, "_REDIS_QUEUE_CLIENT", _DeadRedis())
    monkeypatch.setattr(main_mod, "send_whatsapp_text", _record_sent)

    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "id": "wamid.redisdown.01",
                                    "from": "+919800000204",
                                    "type": "text",
                                    "text": {"body": "Pay Rs 50000 to scam@okaxis urgently"},
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }
    raw = json.dumps(payload).encode("utf-8")
    sig = "sha256=" + hmac.new(b"task-a-secret", raw, hashlib.sha256).hexdigest()

    client = TestClient(main_mod.app)
    resp = client.post("/webhooks/whatsapp", content=raw, headers={"X-Hub-Signature-256": sig})
    # Must return 200 to Meta even when Redis is down in production, falling back safely
    assert resp.status_code == 200
    body = resp.json()
    assert body["processed"][0]["queue"] == "in_process_fallback"
    assert len(sent) >= 1
