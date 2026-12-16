"""WhatsApp Cloud API webhook verification, HMAC-SHA256 signature check, replay protection, and bounded idempotency."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
import urllib.error
import urllib.request
from collections import OrderedDict
from typing import Any

from kavach.config import (
    ENVIRONMENT,
    WHATSAPP_ACCESS_TOKEN,
    WHATSAPP_APP_SECRET,
    WHATSAPP_PHONE_NUMBER_ID,
    WHATSAPP_VERIFY_TOKEN,
)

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
        if env != "development":
            return False
        return True  # Explicit development mode only when app secret is unset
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
    """Extract normalized text, image, and audio records from a WhatsApp Cloud API webhook payload."""
    out: list[dict[str, str]] = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for msg in value.get("messages", []):
                msg_id = str(msg.get("id", ""))
                sender = str(msg.get("from", ""))
                ts = str(msg.get("timestamp", "")).strip()
                msg_type = str(msg.get("type", "text")).strip().lower()
                if not sender:
                    continue
                if msg_type == "image" or (msg.get("image") and not msg.get("text")):
                    img = msg.get("image") or {}
                    media_id = str(img.get("id", "")).strip()
                    if media_id:
                        out.append(
                            {
                                "id": msg_id,
                                "from": sender,
                                "type": "image",
                                "media_id": media_id,
                                "mime_type": str(img.get("mime_type", "image/jpeg")),
                                "text": str(img.get("caption", "")).strip(),
                                "timestamp": ts,
                            }
                        )
                elif msg_type == "audio" or msg.get("audio"):
                    aud = msg.get("audio") or {}
                    out.append(
                        {
                            "id": msg_id,
                            "from": sender,
                            "type": "audio",
                            "media_id": str(aud.get("id", "")).strip(),
                            "mime_type": str(aud.get("mime_type", "audio/ogg")),
                            "text": "",
                            "timestamp": ts,
                        }
                    )
                else:
                    text = str((msg.get("text") or {}).get("body", "")).strip()
                    if text:
                        out.append(
                            {
                                "id": msg_id,
                                "from": sender,
                                "type": "text",
                                "text": text,
                                "timestamp": ts,
                            }
                        )
    return out


def download_whatsapp_media(
    media_id: str,
    *,
    access_token: str | None = None,
    timeout: float = 10.0,
) -> tuple[bytes, str] | None:
    """Download media bytes from Meta WhatsApp Cloud API (two-step lookup + binary fetch)."""
    token = WHATSAPP_ACCESS_TOKEN if access_token is None else access_token
    if not token or not media_id:
        return None
    meta_url = f"https://graph.facebook.com/v21.0/{media_id}"
    req = urllib.request.Request(meta_url, headers={"Authorization": f"Bearer {token}"}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            meta = json.loads(resp.read().decode("utf-8") or "{}")
        dl_url = str(meta.get("url", "")).strip()
        mime = str(meta.get("mime_type", "application/octet-stream")).strip()
        if not dl_url:
            return None
        dl_req = urllib.request.Request(dl_url, headers={"Authorization": f"Bearer {token}"}, method="GET")
        with urllib.request.urlopen(dl_req, timeout=timeout) as dl_resp:
            data = dl_resp.read()
        return data, mime
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
        return None


def send_whatsapp_text(
    to_phone: str,
    body: str,
    *,
    access_token: str | None = None,
    phone_number_id: str | None = None,
    timeout: float = 5.0,
) -> dict[str, Any]:
    """Send an outbound text reply via Meta WhatsApp Cloud API v21.0 (dry-run when credentials unset)."""
    token = WHATSAPP_ACCESS_TOKEN if access_token is None else access_token
    pn_id = WHATSAPP_PHONE_NUMBER_ID if phone_number_id is None else phone_number_id
    if not token or not pn_id:
        return {"status": "dry_run", "sent": False, "reason": "whatsapp_credentials_not_configured"}

    url = f"https://graph.facebook.com/v21.0/{pn_id}/messages"
    payload = json.dumps(
        {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to_phone,
            "type": "text",
            "text": {"preview_url": False, "body": body[:4096]},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp_data = json.loads(resp.read().decode("utf-8") or "{}")
        return {"status": "sent", "sent": True, "response": resp_data}
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        return {"status": "error", "sent": False, "reason": type(exc).__name__}


def send_whatsapp_template(
    to_phone: str,
    template_name: str,
    *,
    language_code: str = "en",
    body_params: list[str] | None = None,
    access_token: str | None = None,
    phone_number_id: str | None = None,
    timeout: float = 5.0,
) -> dict[str, Any]:
    """Send an approved WhatsApp template message (required by Meta outside the 24-hour customer window)."""
    token = WHATSAPP_ACCESS_TOKEN if access_token is None else access_token
    pn_id = WHATSAPP_PHONE_NUMBER_ID if phone_number_id is None else phone_number_id
    if not token or not pn_id:
        return {
            "status": "dry_run",
            "sent": False,
            "reason": "whatsapp_credentials_not_configured",
            "template": template_name,
        }

    template_obj: dict[str, Any] = {
        "name": template_name,
        "language": {"code": language_code},
    }
    if body_params:
        template_obj["components"] = [
            {
                "type": "body",
                "parameters": [{"type": "text", "text": str(p)[:256]} for p in body_params],
            }
        ]

    url = f"https://graph.facebook.com/v21.0/{pn_id}/messages"
    payload = json.dumps(
        {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to_phone,
            "type": "template",
            "template": template_obj,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp_data = json.loads(resp.read().decode("utf-8") or "{}")
        return {"status": "sent", "sent": True, "response": resp_data}
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        return {"status": "error", "sent": False, "reason": type(exc).__name__}
