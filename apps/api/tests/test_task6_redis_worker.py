"""Task 6 TDD tests: Redis-backed WhatsApp job queue enqueue, worker consume, and DLQ handling."""

from __future__ import annotations

import hashlib
import hmac
import json
from collections import defaultdict, deque
from typing import Any

import pytest
from fastapi.testclient import TestClient
from kavach import main as main_mod
from kavach import worker as worker_mod


class _InMemoryRedisQueue:
    """Minimal in-memory Redis list mock supporting rpush, blpop, llen, lrange."""

    def __init__(self) -> None:
        self._lists: dict[str, deque[str]] = defaultdict(deque)

    def rpush(self, key: str, value: str) -> int:
        self._lists[key].append(value)
        return len(self._lists[key])

    def blpop(self, key: str, timeout: int = 0) -> tuple[str, str] | None:
        _ = timeout
        if not self._lists[key]:
            return None
        return (key, self._lists[key].popleft())

    def llen(self, key: str) -> int:
        return len(self._lists[key])

    def lrange(self, key: str, start: int, end: int) -> list[str]:
        items = list(self._lists[key])
        return items[start : (None if end == -1 else end + 1)]


def test_task6_enqueue_and_consume_whatsapp_job_via_redis_queue() -> None:
    fake_redis = _InMemoryRedisQueue()
    processed: list[dict[str, str]] = []

    ok = worker_mod.enqueue_whatsapp_job(
        {"id": "wamid.q1", "from": "+919800000111", "type": "text", "text": "Pay Rs 50000 now"},
        redis_client=fake_redis,
    )
    assert ok is True
    assert fake_redis.llen(worker_mod.WHATSAPP_QUEUE_KEY) == 1

    did_work = worker_mod.consume_one_whatsapp_job(processed.append, redis_client=fake_redis, timeout=1)
    assert did_work is True
    assert len(processed) == 1
    assert processed[0]["id"] == "wamid.q1"
    assert fake_redis.llen(worker_mod.WHATSAPP_QUEUE_KEY) == 0


def test_task6_worker_moves_failed_job_to_dlq() -> None:
    fake_redis = _InMemoryRedisQueue()
    worker_mod.enqueue_whatsapp_job(
        {"id": "wamid.fail1", "from": "+919800000112", "type": "text", "text": "boom"},
        redis_client=fake_redis,
    )

    def _boom(_msg: dict[str, str]) -> None:
        raise RuntimeError("simulated worker crash")

    did_work = worker_mod.consume_one_whatsapp_job(_boom, redis_client=fake_redis, timeout=1)
    assert did_work is True
    assert fake_redis.llen(worker_mod.WHATSAPP_QUEUE_KEY) == 0
    assert fake_redis.llen(worker_mod.WHATSAPP_DLQ_KEY) == 1
    dlq_entry = json.loads(fake_redis.lrange(worker_mod.WHATSAPP_DLQ_KEY, 0, -1)[0])
    assert dlq_entry["job"]["id"] == "wamid.fail1"
    assert "RuntimeError" in dlq_entry["error"]


def test_task6_webhook_enqueues_to_redis_and_worker_consumes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import kavach.channels.whatsapp as wa_mod

    fake_redis = _InMemoryRedisQueue()
    sent: list[dict[str, Any]] = []

    def _record_sent(to: str, body: str) -> bool:
        sent.append({"to": to, "body": body})
        return True

    monkeypatch.setattr(wa_mod, "WHATSAPP_APP_SECRET", "task6-secret")
    monkeypatch.setattr(main_mod, "USE_REDIS_QUEUE", True)
    monkeypatch.setattr(worker_mod, "_REDIS_QUEUE_CLIENT", fake_redis)
    monkeypatch.setattr(main_mod, "send_whatsapp_text", _record_sent)

    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "id": "wamid.redis.e2e.01",
                                    "from": "+919800000113",
                                    "type": "text",
                                    "text": {"body": "SEBI guaranteed 3% daily returns pay Rs 25000 to scam@okaxis"},
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }
    raw = json.dumps(payload).encode("utf-8")
    sig = "sha256=" + hmac.new(b"task6-secret", raw, hashlib.sha256).hexdigest()

    client = TestClient(main_mod.app)
    resp = client.post("/webhooks/whatsapp", content=raw, headers={"X-Hub-Signature-256": sig})
    assert resp.status_code == 200
    body = resp.json()
    assert body["processed"][0]["queue"] == "redis"
    # Not processed in-process yet!
    assert len(sent) == 0
    assert fake_redis.llen(worker_mod.WHATSAPP_QUEUE_KEY) == 1

    # Now worker consumes the queued job
    did_work = worker_mod.consume_one_whatsapp_job(
        main_mod._process_whatsapp_message,
        redis_client=fake_redis,
        timeout=1,
    )
    assert did_work is True
    assert len(sent) >= 1
    assert sent[0]["to"] == "+919800000113"
