"""Round 2 Task E TDD tests: verify baseline HTTP security headers on API & auth responses."""

from __future__ import annotations

from fastapi.testclient import TestClient
from kavach import main as main_mod


def test_task_e_api_responses_include_security_headers() -> None:
    client = TestClient(main_mod.app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"
    assert resp.headers.get("referrer-policy") == "no-referrer"

    # Auth endpoints must also carry Cache-Control: no-store so tokens/OTPs are never cached
    auth_resp = client.post("/auth/otp/request", json={"phone": "+919800000499"})
    assert "no-store" in (auth_resp.headers.get("cache-control") or "").lower()
