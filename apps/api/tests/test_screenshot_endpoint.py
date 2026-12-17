"""P5 tests: real POST /check/screenshot multipart OCR upload endpoint (scam PNG, blank PNG, disguised APK)."""

from __future__ import annotations

import io
import os

from fastapi.testclient import TestClient
from kavach import main as main_mod
from PIL import Image, ImageDraw, ImageFont


def _png_bytes(text: str) -> bytes:
    img = Image.new("RGB", (1100, 160), "white")
    if text:
        draw = ImageDraw.Draw(img)
        fp = r"C:\Windows\Fonts\arial.ttf"
        font = ImageFont.truetype(fp, 34) if os.path.exists(fp) else ImageFont.load_default(size=34)
        draw.text((25, 50), text, fill="black", font=font)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_screenshot_endpoint_runs_real_ocr_and_rejects_disguised_apk() -> None:
    main_mod.reset_rate_limiter()
    client = TestClient(main_mod.app)

    # 1. Real English scam PNG -> STOP
    scam_png = _png_bytes("SEBI advisor 3% daily returns pay 20000 to fast@okaxis")
    r_scam = client.post(
        "/check/screenshot",
        files={"file": ("scam.png", scam_png, "image/png")},
        data={"reply_lang": "en"},
    )
    assert r_scam.status_code == 200
    body = r_scam.json()
    assert body["verdict"] == "STOP"
    assert body["models_used"]["ocr"] != "fake_ocr"

    # 2. Blank PNG -> fail-safe PAUSE (could_not_read), never NO_MONEY
    blank_png = _png_bytes("")
    r_blank = client.post(
        "/check/screenshot",
        files={"file": ("blank.png", blank_png, "image/png")},
        data={"reply_lang": "en"},
    )
    assert r_blank.status_code == 200
    assert r_blank.json()["verdict"] == "PAUSE"

    # 3. Disguised APK renamed .png -> HTTP 400 rejected
    apk_bytes = b"PK\x03\x04\x14\x00dummyAndroidManifest.xmlclasses.dex"
    r_apk = client.post(
        "/check/screenshot",
        files={"file": ("fake.png", apk_bytes, "image/png")},
        data={"reply_lang": "en"},
    )
    assert r_apk.status_code == 400
    assert "APK" in r_apk.json()["detail"]
