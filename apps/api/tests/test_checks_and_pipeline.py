"""Unit tests for intake, extraction, deterministic checks, simulator, auth/RBAC, and API."""

from __future__ import annotations

from fastapi.testclient import TestClient
from kavach.channels.simulator import run_check_pipeline
from kavach.checks.domain_age import check_domain_age
from kavach.checks.safe_browsing import check_safe_browsing
from kavach.checks.url import check_urls
from kavach.events.log import InMemoryEventLog
from kavach.extract.entities import extract_entities
from kavach.intake.normalise import normalise_input
from kavach.main import app


def test_intake_normalises_types_and_tamil_language():
    a_apk = normalise_input(text="Install update", filename="bank-kyc.apk")
    assert a_apk.input_type == "apk"
    a_qr = normalise_input(text="upi://pay?pa=merchant@okaxis&am=500")
    assert a_qr.input_type == "qr"
    a_ta = normalise_input(text="உடனே பணம் அனுப்புங்கள் தினசரி லாபம் 3%")
    assert a_ta.language == "ta"


def test_amma_demo_scenario_stops_and_logs_redacted_upi():
    log = InMemoryEventLog()
    res = run_check_pipeline(
        text="SEBI-registered advisor, 3% daily returns, pay to trade.profit@okaxis",
        reply_lang="ta",
        event_log=log,
    )
    assert res["verdict"] == "STOP"
    assert res["decided_by"] == "rules"
    assert "நிறுத்துங்கள்: பணம் அனுப்ப வேண்டாம்" in res["reply"]
    assert "https://siportal.sebi.gov.in/intermediary/sebi-check" in res["reply"]
    events = log.list_all()
    assert len(events) == 1
    upi_ents = [e for e in events[0]["entities"] if e["kind"] == "upi"]
    assert upi_ents and upi_ents[0]["value_redacted"] == "tr***@okaxis"


def test_url_domain_age_and_safe_browsing_adapters():
    ext = extract_entities("Update KYC at https://bit.ly/fakekyc")
    res_unavail = check_urls(ext)
    assert res_unavail[0].status == "unavailable"

    res_imp = check_urls(ext, unshorten_fn=lambda _u: "https://sbi-kyc-update.xyz/login")
    assert res_imp[0].name == "url_brand_impersonation"
    assert res_imp[0].status == "failed"

    ext_young = extract_entities("Pay at https://newbroker.example")
    assert check_domain_age(ext_young, domain_age_fn=lambda _d: 15)[0].status == "failed"
    assert check_domain_age(ext_young, domain_age_fn=lambda _d: 400)[0].status == "passed"
    assert check_safe_browsing(ext_young, safe_browsing_fn=lambda _u: True)[0].status == "failed"
    assert check_safe_browsing(ext_young, safe_browsing_fn=lambda _u: False)[0].status == "passed"


def test_api_health_otp_rbac_and_simulator():
    client = TestClient(app)
    assert client.get("/health").json()["service"] == "kavach"

    # Request & verify guardian OTP (dev mode)
    r_req = client.post("/auth/otp/request", json={"phone": "+919876543210", "role": "guardian"})
    assert r_req.status_code == 200
    r_ver = client.post("/auth/otp/verify", json={"phone": "+919876543210", "code": "123456"})
    assert r_ver.status_code == 200
    guardian_token = r_ver.json()["access_token"]

    # Guardian cannot access admin registry-access
    assert (
        client.get(
            "/admin/registry-access", headers={"Authorization": f"Bearer {guardian_token}"}
        ).status_code
        == 403
    )

    # Admin can access registry-access and sees SEBI Check as deep_link_only
    client.post("/auth/otp/request", json={"phone": "+919000000001", "role": "admin"})
    admin_token = client.post(
        "/auth/otp/verify", json={"phone": "+919000000001", "code": "123456"}
    ).json()["access_token"]
    r_reg = client.get(
        "/admin/registry-access", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert r_reg.status_code == 200
    assert r_reg.json()["registries"]["sebi_check"]["access"] == "deep_link_only"

    # Simulator endpoint works end-to-end
    r_sim = client.post(
        "/simulate/message",
        json={"text": "CBI officer digital arrest warrant issued, transfer Rs 50000 immediately"},
    )
    assert r_sim.status_code == 200
    assert r_sim.json()["verdict"] == "STOP"
