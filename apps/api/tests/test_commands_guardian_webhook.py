"""Integration tests for WhatsApp commands, guardian privacy/RBAC, recover pack, operator, and webhook."""

from __future__ import annotations

import hashlib
import hmac
import json

from fastapi.testclient import TestClient
from kavach.channels.whatsapp import clear_seen_messages
from kavach.guardian.store import DEFAULT_GUARDIAN_STORE
from kavach.main import app


def _login(client: TestClient, phone: str, role: str) -> dict[str, str]:
    client.post("/auth/otp/request", json={"phone": phone, "role": role})
    tok = client.post("/auth/otp/verify", json={"phone": phone, "code": "123456"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_guardian_privacy_share_cross_household_403_and_delete_my_data():
    DEFAULT_GUARDIAN_STORE.clear()
    client = TestClient(app)

    # Link Amma -> Priya
    r_add = client.post(
        "/sim/message",
        json={"sender_phone": "+919111111111", "text": "GUARDIAN ADD +919222222222"},
    )
    assert r_add.status_code == 200
    assert r_add.json()["alerts_enabled"] is True

    # Amma forwards scam -> STOP creates alert
    r_stop = client.post(
        "/sim/message",
        json={
            "sender_phone": "+919111111111",
            "text": "SEBI-registered advisor, 3% daily returns, pay to trade.profit@okaxis",
            "reply_lang": "ta",
        },
    )
    assert r_stop.json()["verdict"] == "STOP"
    alert_id = r_stop.json()["guardian_alert_id"]
    assert alert_id is not None

    # Priya logs in as guardian: sees alert WITHOUT content
    priya_headers = _login(client, "+919222222222", "guardian")
    r_detail = client.get(f"/guardian/alerts/{alert_id}", headers=priya_headers)
    assert r_detail.status_code == 200
    assert r_detail.json()["content_shared"] is False
    assert r_detail.json()["shared_content"] is None
    assert "trade.profit@okaxis" not in r_detail.text

    # Unrelated guardian from another household gets 403
    stranger_headers = _login(client, "+919333333333", "guardian")
    assert client.get(f"/guardian/alerts/{alert_id}", headers=stranger_headers).status_code == 403

    # Amma sends SHARE -> Priya can now view content for this incident only
    r_share = client.post(
        "/sim/message",
        json={"sender_phone": "+919111111111", "text": f"SHARE {r_stop.json()['check_id']}"},
    )
    assert r_share.json()["shared"] is True
    r_after = client.get(f"/guardian/alerts/{alert_id}", headers=priya_headers)
    assert r_after.json()["content_shared"] is True
    assert "trade.profit@okaxis" in r_after.json()["shared_content"]

    # Amma sends PAID -> recover pack with no-guarantee line
    r_paid = client.post(
        "/sim/message",
        json={"sender_phone": "+919111111111", "text": "PAID ₹20,000", "reply_lang": "en"},
    )
    assert r_paid.json()["command"] == "PAID"
    assert "not guaranteed" in r_paid.json()["reply"].lower()
    assert "1930" in r_paid.json()["reply"]

    # Operator review requires reason on override
    op_headers = _login(client, "+919444444444", "operator")
    cid = r_stop.json()["check_id"]
    assert (
        client.post(
            f"/operator/checks/{cid}/review",
            headers=op_headers,
            json={"final_verdict": "PAUSE", "notes": ""},
        ).status_code
        == 400
    )
    r_rev = client.post(
        f"/operator/checks/{cid}/review",
        headers=op_headers,
        json={"final_verdict": "STOP", "notes": "Confirmed investment scam"},
    )
    assert r_rev.status_code == 200

    # DELETE MY DATA removes household & alerts and writes audit log
    r_del = client.post(
        "/sim/message",
        json={"sender_phone": "+919111111111", "text": "DELETE MY DATA"},
    )
    assert r_del.json()["deleted"]["households_removed"] == 1
    assert r_del.json()["deleted"]["alerts_removed"] >= 1


def test_whatsapp_webhook_handshake_signature_and_idempotency(monkeypatch):
    clear_seen_messages()
    client = TestClient(app)

    # Handshake verification
    r_ok = client.get(
        "/webhooks/whatsapp",
        params={"hub.mode": "subscribe", "hub.verify_token": "dev-verify-token", "hub.challenge": "CHALLENGE_42"},
    )
    assert r_ok.status_code == 200
    assert r_ok.text == "CHALLENGE_42"

    r_bad_tok = client.get(
        "/webhooks/whatsapp",
        params={"hub.mode": "subscribe", "hub.verify_token": "wrong", "hub.challenge": "X"},
    )
    assert r_bad_tok.status_code == 403

    # Enforce HMAC signature
    import kavach.channels.whatsapp as wa_mod

    monkeypatch.setattr(wa_mod, "WHATSAPP_APP_SECRET", "test-secret")
    body_obj = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {"id": "wamid.123", "from": "+919555555555", "text": {"body": "Pay Rs 1000 to a@ybl"}}
                            ]
                        }
                    }
                ]
            }
        ]
    }
    raw = json.dumps(body_obj).encode("utf-8")
    assert client.post("/webhooks/whatsapp", content=raw, headers={"X-Hub-Signature-256": "sha256=bad"}).status_code == 401

    good_sig = "sha256=" + hmac.new(b"test-secret", raw, hashlib.sha256).hexdigest()
    r1 = client.post("/webhooks/whatsapp", content=raw, headers={"X-Hub-Signature-256": good_sig})
    assert r1.status_code == 200
    assert len(r1.json()["processed"]) == 1
    assert r1.json()["skipped_duplicates"] == 0

    # Duplicate delivery is ignored (idempotent)
    r2 = client.post("/webhooks/whatsapp", content=raw, headers={"X-Hub-Signature-256": good_sig})
    assert r2.status_code == 200
    assert len(r2.json()["processed"]) == 0
    assert r2.json()["skipped_duplicates"] == 1
