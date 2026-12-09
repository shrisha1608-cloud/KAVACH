"""WhatsApp Cloud API webhook verification, HMAC-SHA256 signature check, replay protection, and bounded idempotency."""

from __future__ import annotations

import hashlib
import hmac
import time
from collections import OrderedDict
from typing import Any

from kavach.config import ENVIRONMENT, WHATSAPP_APP_SECRET, WHATSAPP_VERIFY_TOKEN

MAX_SEEN_MESSAGE_IDS = 10_000
MAX_WEBHOOK_AGE_SECONDS = 300

_SEEN_MESSAGE_IDS: OrderedDict[str, float] = OrderedDict()


def verify_webhook_challenge(mode: str | None, token: str | None, challenge: str | None) -> tuple[int, str]:
    """Handle Meta WhatsApp Cloud API GET webhook verification handshake."""
    if mode == "subscribe" and token and hmac.compare_digest(token, WHATSAPP_VERIFY_TOKEN):
        return 200, challenge or ""
    return 403, "Verification failed"


def verify_meta_signature(
    raw_body: bytes,
    signature_header: str | None,
    app_secret: str | None = None,
    *,
    environment: str | None = None,
) -> bool:
    """Verify X-Hub-Signature-256 HMAC header; fail closed in production if app secret is unset."""
    secret = WHATSAPP_APP_SECRET if app_secret is None else app_secret
    env = ENVIRONMENT if environment is None else environment
    if not secret:
        if env == "production":
            return False
        return True  # Dev mode when app secret is unset
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    provided = signature_header.split("=", 1)[1].strip()
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, provided)


def is_fresh_timestamp(
    ts_raw: str | int | None,
    *,
    max_age_seconds: int = MAX_WEBHOOK_AGE_SECONDS,
    now_ts: float | None = None,
) -> bool:
    """Reject stale replayed WhatsApp webhook messages older than max_age_seconds when timestamp is present."""
    if ts_raw is None or str(ts_raw).strip() == "":
        return True
    try:
        msg_ts = float(ts_raw)
    except (TypeError, ValueError):
        return False
    now = time.time() if now_ts is None else now_ts
    if abs(now - msg_ts) > max_age_seconds:
        return False
    return True


def is_duplicate_message(message_id: str) -> bool:
    """Ensure duplicate WhatsApp webhook deliveries are processed exactly once with bounded memory."""
    if not message_id:
        return False
    if message_id in _SEEN_MESSAGE_IDS:
        _SEEN_MESSAGE_IDS.move_to_end(message_id)
        return True
    _SEEN_MESSAGE_IDS[message_id] = time.time()
    while len(_SEEN_MESSAGE_IDS) > MAX_SEEN_MESSAGE_IDS:
        _SEEN_MESSAGE_IDS.popitem(last=False)
    return False


def clear_seen_messages() -> None:
    _SEEN_MESSAGE_IDS.clear()


def extract_whatsapp_messages(payload: dict[str, Any]) -> list[dict[str, str]]:
    """Extract normalized (id, from, text, timestamp) records from a WhatsApp Cloud API webhook payload."""
    out: list[dict[str, str]] = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for msg in value.get("messages", []):
                msg_id = str(msg.get("id", ""))
                sender = str(msg.get("from", ""))
                text = str((msg.get("text") or {}).get("body", "")).strip()
                ts = str(msg.get("timestamp", "")).strip()
                if sender and text:
                    out.append({"id": msg_id, "from": sender, "text": text, "timestamp": ts})
    return out
