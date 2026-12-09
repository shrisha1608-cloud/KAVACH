"""WhatsApp Cloud API webhook verification, HMAC-SHA256 signature check, and idempotency."""

from __future__ import annotations

import hashlib
import hmac
from typing import Any

from kavach.config import WHATSAPP_APP_SECRET, WHATSAPP_VERIFY_TOKEN

_SEEN_MESSAGE_IDS: set[str] = set()


def verify_webhook_challenge(mode: str | None, token: str | None, challenge: str | None) -> tuple[int, str]:
    """Handle Meta WhatsApp Cloud API GET webhook verification handshake."""
    if mode == "subscribe" and token and hmac.compare_digest(token, WHATSAPP_VERIFY_TOKEN):
        return 200, challenge or ""
    return 403, "Verification failed"


def verify_meta_signature(raw_body: bytes, signature_header: str | None, app_secret: str | None = None) -> bool:
    """Verify X-Hub-Signature-256 HMAC header from Meta WhatsApp Cloud API."""
    secret = WHATSAPP_APP_SECRET if app_secret is None else app_secret
    if not secret:
        return True  # Dev mode when app secret is unset
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    provided = signature_header.split("=", 1)[1].strip()
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, provided)


def is_duplicate_message(message_id: str) -> bool:
    """Ensure duplicate WhatsApp webhook deliveries are processed exactly once."""
    if not message_id:
        return False
    if message_id in _SEEN_MESSAGE_IDS:
        return True
    _SEEN_MESSAGE_IDS.add(message_id)
    return False


def clear_seen_messages() -> None:
    _SEEN_MESSAGE_IDS.clear()


def extract_whatsapp_messages(payload: dict[str, Any]) -> list[dict[str, str]]:
    """Extract normalized (id, from, text) records from a WhatsApp Cloud API webhook payload."""
    out: list[dict[str, str]] = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for msg in value.get("messages", []):
                msg_id = str(msg.get("id", ""))
                sender = str(msg.get("from", ""))
                text = str((msg.get("text") or {}).get("body", "")).strip()
                if sender and text:
                    out.append({"id": msg_id, "from": sender, "text": text})
    return out
