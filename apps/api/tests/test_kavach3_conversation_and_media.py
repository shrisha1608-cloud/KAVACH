"""KAVACH 3.0 Phase D & E tests: contradictory identities, payment redirection, benign chats, PNG/JPEG/WebP/low-res OCR."""

from __future__ import annotations

import io
import os

from fastapi.testclient import TestClient
from kavach import main as main_mod
from kavach.extract.conversation import ConversationTurn, analyze_conversation
from PIL import Image, ImageDraw, ImageFont


def _render_image(text: str, fmt: str = "PNG", size: tuple[int, int] = (1100, 160)) -> bytes:
    img = Image.new("RGB", size, "white")
    if text:
        draw = ImageDraw.Draw(img)
        fp = r"C:\Windows\Fonts\arial.ttf"
        font = ImageFont.truetype(fp, 34) if os.path.exists(fp) else ImageFont.load_default(size=34)
        draw.text((25, 50), text, fill="black", font=font)
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


def test_conversation_contradictory_identities_and_payment_redirection() -> None:
    # Contradictory identity switch: SBI -> CBI + urgent demand
    res_id = analyze_conversation(
        [
            ConversationTurn(sender="contact", text="Hello, I am calling from SBI customer desk about your account."),
            ConversationTurn(sender="contact", text="This is CBI cyber crime officer, stay on call urgently."),
        ]
    )
    assert res_id.verdict == "STOP"
    assert any(c.kind == "contradictory_identities" for c in res_id.contradictions)

    # Payment redirection: Turn 1 refund -> Turn 2 personal UPI
    res_redir = analyze_conversation(
        [
            ConversationTurn(sender="contact", text="Your parcel refund of Rs 1500 is ready for processing."),
            ConversationTurn(sender="contact", text="Approve collect request on refund.desk@okaxis now."),
        ]
    )
    assert res_redir.verdict == "STOP"
    assert any(c.kind == "payment_redirection" for c in res_redir.contradictions)


def test_legitimate_conversation_with_scam_vocabulary_stays_benign() -> None:
    res = analyze_conversation(
        [
            ConversationTurn(
                sender="contact",
                text="News update: RBI and SEBI issued an awareness circular warning citizens about digital arrest scams.",
            ),
            ConversationTurn(
                sender="user",
                text="Thanks for sharing, bank reminder says never tell anyone your OTP or PIN.",
            ),
        ]
    )
    assert res.verdict == "NO_MONEY_OR_DATA_REQUEST"
    assert res.multi_stage_social_engineering is False
    assert res.contradictions == []


def test_screenshot_endpoint_supports_jpeg_webp_lowres_and_benign_financial_image() -> None:
    main_mod.reset_rate_limiter()
    client = TestClient(main_mod.app)

    # 1. JPEG scam screenshot -> STOP
    jpg = _render_image("SEBI advisor 3% daily returns pay 20000 to fast@okaxis", fmt="JPEG")
    r_jpg = client.post("/check/screenshot", files={"file": ("scam.jpg", jpg, "image/jpeg")}, data={"reply_lang": "en"})
    assert r_jpg.status_code == 200 and r_jpg.json()["verdict"] == "STOP"

    # 2. WebP scam screenshot -> STOP
    webp = _render_image("SEBI advisor 3% daily returns pay 20000 to fast@okaxis", fmt="WEBP")
    r_webp = client.post("/check/screenshot", files={"file": ("scam.webp", webp, "image/webp")}, data={"reply_lang": "en"})
    assert r_webp.status_code == 200 and r_webp.json()["verdict"] == "STOP"

    # 3. Tiny low-resolution unreadable PNG -> fail-safe PAUSE (never NO_MONEY)
    lowres = _render_image("", fmt="PNG", size=(24, 12))
    r_low = client.post("/check/screenshot", files={"file": ("tiny.png", lowres, "image/png")}, data={"reply_lang": "en"})
    assert r_low.status_code == 200 and r_low.json()["verdict"] == "PAUSE"

    # 4. Legitimate bank credit alert screenshot -> NO_MONEY_OR_DATA_REQUEST
    benign_png = _render_image("Your A/c XX4321 has been credited with Rs 5000. Available balance Rs 20000.", fmt="PNG")
    r_ok = client.post("/check/screenshot", files={"file": ("credit.png", benign_png, "image/png")}, data={"reply_lang": "en"})
    assert r_ok.status_code == 200 and r_ok.json()["verdict"] == "NO_MONEY_OR_DATA_REQUEST"
