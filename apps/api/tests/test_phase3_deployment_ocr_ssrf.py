"""TDD regression tests for Phase 3 review blockers (Items 13-17).

Item 13: Docker config path fallback, Postgres driver in requirements.txt, CI Docker /ready smoke job.
Item 14: Real screenshot OCR handling (no fake decoding of binary PNG/JPG), WhatsApp media download,
         and voice-note unsupported reply instead of silent drop.
Item 15: Short-link expansion, RDAP domain age, Safe Browsing lookup with timeouts and SSRF protection.
Item 17: Scheduled periodic purge_expired_media() in FastAPI lifespan and worker.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from kavach import main as main_mod
from kavach.channels import whatsapp as wa_mod
from kavach.intake.ocr import read_image_text


# ---------------------------------------------------------------------------
# Item 13: Docker crash fix, Postgres driver, CI Docker /ready job
# ---------------------------------------------------------------------------
def test_item13_requirements_has_postgres_driver_and_ci_has_docker_ready_job() -> None:
    api_root = Path(__file__).resolve().parents[1]
    repo_root = api_root.parents[1]

    reqs = (api_root / "requirements.txt").read_text(encoding="utf-8").lower()
    assert "psycopg" in reqs, "Postgres driver (psycopg) must be listed in apps/api/requirements.txt"

    ci_yml = (repo_root / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "docker build" in ci_yml, "CI workflow must build the Docker image"
    assert "/ready" in ci_yml, "CI workflow must boot the container and verify /ready"


# ---------------------------------------------------------------------------
# Item 14: Real OCR handling, WhatsApp media download, voice-note reply
# ---------------------------------------------------------------------------
def test_item14_binary_png_never_returns_garbage_fake_utf8() -> None:
    # Minimal valid PNG header + non-text binary bytes
    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    res = read_image_text(png_bytes)
    assert "IHDR" not in res.text, "Binary PNG header must never be returned as UTF-8 OCR text"
    assert res.provider != "fake_ocr"


def test_item14_whatsapp_voice_note_replies_unsupported_instead_of_dropping(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    wa_mod.clear_seen_messages()
    main_mod.reset_rate_limiter()
    sent_texts: list[dict[str, Any]] = []

    def _fake_send_text(to_phone: str, body: str, **_kwargs: Any) -> dict[str, Any]:
        sent_texts.append({"to": to_phone, "body": body})
        return {"status": "sent", "sent": True}

    monkeypatch.setattr(wa_mod, "WHATSAPP_APP_SECRET", "voice-secret")
    monkeypatch.setattr(main_mod, "send_whatsapp_text", _fake_send_text)

    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "id": "wamid.audio.001",
                                    "from": "+919888800001",
                                    "type": "audio",
                                    "audio": {"id": "media_audio_1", "mime_type": "audio/ogg; codecs=opus"},
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }
    raw = json.dumps(payload).encode("utf-8")
    sig = "sha256=" + hmac.new(b"voice-secret", raw, hashlib.sha256).hexdigest()

    client = TestClient(main_mod.app)
    resp = client.post("/webhooks/whatsapp", content=raw, headers={"X-Hub-Signature-256": sig})
    assert resp.status_code == 200
    assert len(resp.json()["processed"]) == 1
    assert len(sent_texts) == 1, "Voice note must receive an unsupported-media reply instead of being silently dropped"
    assert "voice" in sent_texts[0]["body"].lower() or "audio" in sent_texts[0]["body"].lower()


def test_item14_whatsapp_image_message_downloads_and_runs_pipeline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    wa_mod.clear_seen_messages()
    main_mod.reset_rate_limiter()
    sent_texts: list[dict[str, Any]] = []
    downloaded_ids: list[str] = []

    def _fake_send_text(to_phone: str, body: str, **_kwargs: Any) -> dict[str, Any]:
        sent_texts.append({"to": to_phone, "body": body})
        return {"status": "sent", "sent": True}

    def _fake_download(media_id: str, **_kwargs: Any) -> tuple[bytes, str]:
        downloaded_ids.append(media_id)
        return (b"SEBI advisor 3% daily returns guaranteed pay Rs 20000 to scam@okaxis", "image/jpeg")

    monkeypatch.setattr(wa_mod, "WHATSAPP_APP_SECRET", "img-secret")
    monkeypatch.setattr(main_mod, "send_whatsapp_text", _fake_send_text)
    monkeypatch.setattr(main_mod, "download_whatsapp_media", _fake_download)

    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "id": "wamid.img.001",
                                    "from": "+919888800002",
                                    "type": "image",
                                    "image": {"id": "media_img_42", "mime_type": "image/jpeg"},
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }
    raw = json.dumps(payload).encode("utf-8")
    sig = "sha256=" + hmac.new(b"img-secret", raw, hashlib.sha256).hexdigest()

    client = TestClient(main_mod.app)
    resp = client.post("/webhooks/whatsapp", content=raw, headers={"X-Hub-Signature-256": sig})
    assert resp.status_code == 200
    assert downloaded_ids == ["media_img_42"]
    assert len(sent_texts) == 2
    assert sent_texts[0]["to"] == "+919888800002"


# ---------------------------------------------------------------------------
# Item 15: Short-link expansion, RDAP domain age, Safe Browsing + SSRF guard
# ---------------------------------------------------------------------------
def test_item15_ssrf_guard_blocks_private_loopback_and_metadata_ips() -> None:
    from kavach.checks.network import is_safe_public_url

    blocked_urls = [
        "http://127.0.0.1/admin",
        "http://localhost:8000/health",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.1/internal",
        "http://192.168.1.1/router",
        "http://172.16.0.5/service",
        "http://[::1]/secret",
        "file:///etc/passwd",
        "ftp://example.com/file",
    ]
    for url in blocked_urls:
        assert is_safe_public_url(url) is False, f"SSRF guard must block {url}"

    # Public IP literal is allowed
    assert is_safe_public_url("https://93.184.216.34/page") is True


def test_item15_unshorten_rdap_and_safe_browsing_adapters_work_with_mocks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import httpx
    from kavach.checks import network as net_mod

    # 1. Unshorten follows 301 Location when target is public, blocks private redirect (using pinned IP + Host header)
    def _fake_resolve(host: str, port: int | None) -> list[Any]:
        if host == "bit.ly":
            return [(2, 1, 6, "", ("67.199.248.10", port or 443))]
        return []

    def _fake_head(url: str, **kwargs: Any) -> httpx.Response:
        headers = kwargs.get("headers") or {}
        if headers.get("Host") == "bit.ly" and url.endswith("/ok"):
            return httpx.Response(301, headers={"Location": "https://93.184.216.34/landing"})
        if headers.get("Host") == "bit.ly" and url.endswith("/ssrf"):
            return httpx.Response(302, headers={"Location": "http://169.254.169.254/latest/meta-data/"})
        return httpx.Response(200)

    monkeypatch.setattr(httpx, "head", _fake_head)
    assert net_mod.unshorten_url_http("https://bit.ly/ok", resolve_fn=_fake_resolve) == "https://93.184.216.34/landing"
    assert net_mod.unshorten_url_http("https://bit.ly/ssrf", resolve_fn=_fake_resolve) is None

    # 2. RDAP parses registration date into age_days
    def _fake_get(url: str, **_kwargs: Any) -> httpx.Response:
        if "rdap.org/domain/newscam.xyz" in url:
            return httpx.Response(
                200,
                json={"events": [{"eventAction": "registration", "eventDate": "2026-04-01T00:00:00Z"}]},
            )
        return httpx.Response(404)

    monkeypatch.setattr(httpx, "get", _fake_get)
    age = net_mod.lookup_domain_age_rdap("newscam.xyz")
    assert isinstance(age, int) and age >= 0

    # 3. Safe Browsing returns None when key unset, True on threat match, False on empty match
    monkeypatch.setattr(net_mod, "SAFE_BROWSING_API_KEY", "")
    assert net_mod.lookup_safe_browsing("https://93.184.216.34/bad") is None

    def _fake_post(_url: str, **kwargs: Any) -> httpx.Response:
        body = kwargs.get("json") or {}
        entries = (body.get("threatInfo") or {}).get("threatEntries") or []
        target = entries[0]["url"] if entries else ""
        if "phish" in target:
            return httpx.Response(200, json={"matches": [{"threatType": "SOCIAL_ENGINEERING"}]})
        return httpx.Response(200, json={})

    monkeypatch.setattr(httpx, "post", _fake_post)
    assert net_mod.lookup_safe_browsing("https://93.184.216.34/phish", api_key="test-key") is True
    assert net_mod.lookup_safe_browsing("https://93.184.216.34/clean", api_key="test-key") is False


def test_item15_live_link_expansion_and_domain_age_enabled_by_default_in_production(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from kavach.checks import domain_age as da_mod
    from kavach.checks import network as net_mod
    from kavach.checks import url as url_mod
    from kavach.extract.entities import extract_entities

    monkeypatch.setenv("KAVACH_ENV", "production")
    monkeypatch.delenv("KAVACH_LIVE_NETWORK_CHECKS", raising=False)
    assert net_mod.is_live_network_checks_enabled() is True

    called: dict[str, list[str]] = {"unshorten": [], "rdap": []}

    def _spy_unshorten(u: str) -> str:
        called["unshorten"].append(u)
        return "https://sbi-kyc-fake.xyz/login"

    def _spy_rdap(d: str) -> int:
        called["rdap"].append(d)
        return 5

    monkeypatch.setattr(net_mod, "unshorten_url_http", _spy_unshorten)
    monkeypatch.setattr(net_mod, "lookup_domain_age_rdap", _spy_rdap)

    ext = extract_entities("Click https://bit.ly/demo123 now")
    url_res = url_mod.check_urls(ext)
    da_res = da_mod.check_domain_age(ext)
    assert called["unshorten"] == ["https://bit.ly/demo123"]
    assert called["rdap"] == ["bit.ly"]
    assert any(r.name == "url_brand_impersonation" and r.status == "failed" for r in url_res)
    assert any(r.name == "domain_age" and r.status == "failed" for r in da_res)


# ---------------------------------------------------------------------------
# Item 17: Scheduled purge_expired_media() runs on startup / lifespan & worker
# ---------------------------------------------------------------------------
def test_item17_lifespan_and_worker_purge_expired_media(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from kavach import worker as worker_mod
    from kavach.intake import media as media_mod

    expired_file = tmp_path / "old_upload.png"
    expired_file.write_bytes(b"old")
    old_ts = time.time() - (48 * 3600)
    os.utime(expired_file, (old_ts, old_ts))

    fresh_file = tmp_path / "fresh_upload.png"
    fresh_file.write_bytes(b"fresh")

    monkeypatch.setattr(media_mod, "MEDIA_DIR", tmp_path)

    # Worker helper purges expired files
    deleted = worker_mod.run_media_purge_once(base_dir=tmp_path)
    assert "old_upload.png" in deleted
    assert not expired_file.exists()
    assert fresh_file.exists()

    # FastAPI lifespan also schedules periodic media purge on startup
    expired_file2 = tmp_path / "old_upload_2.png"
    expired_file2.write_bytes(b"old2")
    os.utime(expired_file2, (old_ts, old_ts))

    with TestClient(main_mod.app):
        pass
    assert not expired_file2.exists(), "FastAPI lifespan must run purge_expired_media on startup"
