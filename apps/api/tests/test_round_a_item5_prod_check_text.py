"""Round A Follow-up Item 5 TDD test: production POST /check/text works when ENVIRONMENT=production (while /sim/message returns 403)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from kavach import main as main_mod


def test_item5_check_text_works_in_production_while_sim_message_returns_403(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(main_mod, "ENVIRONMENT", "production")
    monkeypatch.delenv("KAVACH_ALLOW_SIMULATOR_IN_PROD", raising=False)

    client = TestClient(main_mod.app)

    # /sim/message is disabled in production
    r_sim = client.post("/sim/message", json={"text": "Share OTP now", "reply_lang": "en"})
    assert r_sim.status_code == 403

    # /check/text is the production verdict path using the same rules, limits, and logging
    r_prod = client.post(
        "/check/text",
        json={"text": "SEBI guaranteed 3% daily returns pay Rs 25000 to scam@okaxis", "reply_lang": "en"},
    )
    assert r_prod.status_code == 200
    body = r_prod.json()
    assert body["verdict"] == "STOP"
    assert body["safety_accepted"] is True
