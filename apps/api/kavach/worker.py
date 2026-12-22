"""Background worker with Redis-backed WhatsApp job queue (BLPOP + retry/backoff + DLQ + SIGTERM) and 24h media purge."""

from __future__ import annotations

import json
import os
import signal
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import redis

from kavach.config import REDIS_URL, configure_logging
from kavach.intake.media import purge_expired_media

logger = configure_logging()
MEDIA_PURGE_INTERVAL_SECONDS = int(os.getenv("KAVACH_MEDIA_PURGE_INTERVAL_SECONDS", "3600"))
WHATSAPP_QUEUE_KEY = os.getenv("KAVACH_WHATSAPP_QUEUE_KEY", "kavach:queue:whatsapp")
WHATSAPP_DLQ_KEY = os.getenv("KAVACH_WHATSAPP_DLQ_KEY", "kavach:queue:whatsapp:dlq")
WHATSAPP_IDEM_PREFIX = "kavach:idem:wa:"
WORKER_MAX_ATTEMPTS = max(1, int(os.getenv("KAVACH_WORKER_MAX_ATTEMPTS", "3")))
WORKER_BACKOFF_BASE_SECONDS = float(os.getenv("KAVACH_WORKER_BACKOFF_BASE_SECONDS", "0.25"))

_REDIS_QUEUE_CLIENT: Any | None = None
_SHUTDOWN_EVENT = threading.Event()


def _handle_shutdown_signal(signum: int, _frame: Any) -> None:
    logger.info("Kavach worker received signal %s; finishing in-flight job before exit.", signum)
    _SHUTDOWN_EVENT.set()


def reset_shutdown_flag() -> None:
    _SHUTDOWN_EVENT.clear()


def _get_redis_client(override: Any | None = None) -> Any:
    if override is not None:
        return override
    if _REDIS_QUEUE_CLIENT is not None:
        return _REDIS_QUEUE_CLIENT
    return redis.Redis.from_url(REDIS_URL, decode_responses=True, socket_connect_timeout=2, socket_timeout=5)


def claim_webhook_message_id(
    message_id: str,
    *,
    redis_client: Any | None = None,
    ttl_seconds: int = 86400,
) -> bool | None:
    """Atomically claim a WhatsApp message_id via Redis SET NX EX.

    Returns True if newly claimed, False if already seen (duplicate), or None if Redis is unreachable.
    """
    if not message_id:
        return True
    try:
        client = _get_redis_client(redis_client)
        claimed = client.set(f"{WHATSAPP_IDEM_PREFIX}{message_id}", "1", nx=True, ex=ttl_seconds)
        return bool(claimed)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Redis idempotency check failed (falling back): %s", type(exc).__name__)
        return None


def enqueue_whatsapp_job(msg: dict[str, str], *, redis_client: Any | None = None) -> bool:
    """Push a WhatsApp message job onto the Redis list queue. Returns False if Redis is unreachable."""
    try:
        client = _get_redis_client(redis_client)
        payload = json.dumps(msg, ensure_ascii=False)
        client.rpush(WHATSAPP_QUEUE_KEY, payload)
        return True
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to enqueue WhatsApp job to Redis: %s", type(exc).__name__)
        return False


def consume_one_whatsapp_job(
    processor: Callable[[dict[str, str]], None],
    *,
    redis_client: Any | None = None,
    timeout: int = 2,
    max_attempts: int | None = None,
) -> bool:
    """Pop and process a single WhatsApp job from Redis with bounded retries + backoff before DLQ."""
    try:
        client = _get_redis_client(redis_client)
        popped = client.blpop(WHATSAPP_QUEUE_KEY, timeout=timeout)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Redis worker blpop error: %s", type(exc).__name__)
        return False

    if not popped:
        return False

    _, raw_payload = popped
    try:
        job = json.loads(raw_payload)
        if not isinstance(job, dict):
            raise ValueError("Queued job payload is not a JSON object.")
    except Exception as exc:  # noqa: BLE001
        logger.exception("Malformed WhatsApp job JSON; moving directly to DLQ")
        try:
            client.rpush(
                WHATSAPP_DLQ_KEY,
                json.dumps({"job": raw_payload, "attempts": 1, "error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False),
            )
        except Exception:  # noqa: BLE001
            logger.exception("Failed to push malformed job into Redis DLQ")
        return True

    attempts_limit = WORKER_MAX_ATTEMPTS if max_attempts is None else max(1, max_attempts)
    last_exc: Exception | None = None
    for attempt in range(1, attempts_limit + 1):
        try:
            processor(job)
            return True
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            logger.warning(
                "WhatsApp worker job attempt %d/%d failed (%s)",
                attempt,
                attempts_limit,
                type(exc).__name__,
            )
            if attempt < attempts_limit:
                time.sleep(WORKER_BACKOFF_BASE_SECONDS * (2 ** (attempt - 1)))

    logger.exception("WhatsApp worker job exhausted %d attempt(s); moving to DLQ", attempts_limit)
    try:
        dlq_item = json.dumps(
            {
                "job": job,
                "attempts": attempts_limit,
                "error": f"{type(last_exc).__name__}: {last_exc}" if last_exc else "unknown",
            },
            ensure_ascii=False,
        )
        client.rpush(WHATSAPP_DLQ_KEY, dlq_item)
    except Exception:  # noqa: BLE001
        logger.exception("Failed to push job into Redis DLQ")
    return True


def run_media_purge_once(*, base_dir: Path | None = None, ttl_hours: int | None = None) -> list[str]:
    """Run one expiry pass over temporary uploaded media and expired guardian alert private_content."""
    from kavach.guardian.store import DEFAULT_GUARDIAN_STORE

    deleted = purge_expired_media(base_dir=base_dir, ttl_hours=ttl_hours)
    if deleted:
        logger.info("Purged %d expired temporary media file(s).", len(deleted))
    purged_alerts = DEFAULT_GUARDIAN_STORE.purge_expired_private_content()
    if purged_alerts:
        logger.info("Purged private_content from %d expired guardian alert(s).", purged_alerts)
    return deleted


def run_worker_loop(
    processor: Callable[[dict[str, str]], None],
    *,
    redis_client: Any | None = None,
    poll_timeout: int = 2,
    max_iterations: int | None = None,
) -> None:
    """Run worker consumer + periodic media purge until SIGTERM/SIGINT or max_iterations."""
    last_purge = 0.0
    iterations = 0
    while not _SHUTDOWN_EVENT.is_set():
        now = time.monotonic()
        if now - last_purge >= max(60, MEDIA_PURGE_INTERVAL_SECONDS):
            run_media_purge_once()
            last_purge = now
        consume_one_whatsapp_job(processor, redis_client=redis_client, timeout=poll_timeout)
        iterations += 1
        if max_iterations is not None and iterations >= max_iterations:
            break


def main() -> None:
    from kavach.main import _process_whatsapp_message

    signal.signal(signal.SIGTERM, _handle_shutdown_signal)
    signal.signal(signal.SIGINT, _handle_shutdown_signal)
    logger.info(
        "Kavach worker ready (redis=%s, queue=%s, purge_interval=%ds)",
        REDIS_URL,
        WHATSAPP_QUEUE_KEY,
        MEDIA_PURGE_INTERVAL_SECONDS,
    )
    run_worker_loop(_process_whatsapp_message, poll_timeout=2)


if __name__ == "__main__":
    main()
