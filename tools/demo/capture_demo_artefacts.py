"""Execute all 4 Kavach demo moves in a real Chromium browser via Playwright and capture all 7 backup artefacts."""

from __future__ import annotations

import html
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import cv2
from PIL import Image
from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
DEMO_DIR = REPO_ROOT / "demo_assets"
BACKUP_DIR = DEMO_DIR / "backups"
BILL_PATH = DEMO_DIR / "synthetic_demo_bill.png"
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

MOVE_A_TEXT = (
    "SYNTHETIC DEMO: Urgent notice — your electricity meter will be disconnected tonight at 9 PM. "
    "Pay Rs 1,450 immediately to powerbill.desk@okaxis or share the 6-digit OTP sent to your phone."
)
MOVE_B_TEXT = (
    "SYNTHETIC DEMO: Your State Bank OTP for Rs 620 at Metro Pharmacy is 739204. "
    "Never share this OTP with anyone, including bank staff."
)
MOVE_D_TEXT = (
    "SYNTHETIC DEMO: உங்கள் வங்கி KYC இன்று முடக்கப்படும். "
    "உடனே Rs 2000 pay செய்யவும் அல்லது உங்கள் OTP எண்ணை பகிரவும் kyc.help@okaxis"
)


def _convert_webm_to_mp4(webm_path: Path, mp4_path: Path) -> dict[str, Any]:
    cap = cv2.VideoCapture(str(webm_path))
    if not cap.isOpened():
        return {"ok": False, "error": f"Could not open {webm_path}"}
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    if fps <= 1.0 or fps > 60.0:
        fps = 25.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(mp4_path), fourcc, fps, (width, height))
    frames = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        writer.write(frame)
        frames += 1
    cap.release()
    writer.release()

    # Verify the written mp4 opens cleanly
    verify_cap = cv2.VideoCapture(str(mp4_path))
    v_ok = verify_cap.isOpened()
    v_frames = int(verify_cap.get(cv2.CAP_PROP_FRAME_COUNT))
    verify_cap.release()
    return {
        "ok": bool(v_ok and frames > 0 and mp4_path.exists() and mp4_path.stat().st_size > 0),
        "frames": frames,
        "verified_frames": v_frames,
        "fps": round(fps, 2),
        "size": [width, height],
        "bytes": mp4_path.stat().st_size if mp4_path.exists() else 0,
    }


def main() -> None:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    assert BILL_PATH.exists(), f"Missing synthetic bill: {BILL_PATH}"

    # 1. Run preflight.py and capture real stdout
    env = dict(os.environ)
    env["KAVACH_ENV"] = "development"
    pf = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "demo" / "preflight.py")],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    preflight_output = pf.stdout.strip()
    preflight_json = json.loads(preflight_output)

    results: dict[str, Any] = {
        "preflight": preflight_json,
        "moves": {},
        "artefacts": {},
    }

    with tempfile.TemporaryDirectory() as tmp_vid_dir:
        with sync_playwright() as p:
            launch_kwargs: dict[str, Any] = {"headless": True}
            if Path(CHROME_PATH).exists():
                launch_kwargs["executable_path"] = CHROME_PATH
            browser = p.chromium.launch(**launch_kwargs)

            # Artefact 1: backup_01_preflight.png (real stdout rendered cleanly)
            pf_page = browser.new_page(viewport={"width": 1280, "height": 900})
            pf_html = f"""<!doctype html>
<html><body style="margin:0;background:#0b1220;color:#e2e8f0;font-family:Consolas,monospace;padding:28px;">
<div style="color:#38bdf8;font-size:18px;font-weight:700;margin-bottom:12px;">
$ python tools/demo/preflight.py
</div>
<pre style="font-size:15px;line-height:1.45;white-space:pre-wrap;margin:0;">{html.escape(preflight_output)}</pre>
</body></html>"""
            pf_page.set_content(pf_html)
            p1 = BACKUP_DIR / "backup_01_preflight.png"
            pf_page.screenshot(path=str(p1), full_page=True)
            pf_page.close()

            # Recorded browser context for Moves (a)-(d) -> backup_07_demo_recording.mp4
            context = browser.new_context(
                viewport={"width": 1280, "height": 900},
                record_video_dir=tmp_vid_dir,
                record_video_size={"width": 1280, "height": 720},
            )
            page = context.new_page()

            # Capture real API responses
            api_responses: list[dict[str, Any]] = []

            def _on_response(resp: Any) -> None:
                if "127.0.0.1:8000/check/" in resp.url:
                    try:
                        body = resp.json()
                    except Exception:
                        body = {"raw": resp.text()[:300]}
                    api_responses.append({"url": resp.url, "status": resp.status, "body": body})

            page.on("response", _on_response)

            # --- MOVE (a): English scam on /en ---
            page.goto("http://127.0.0.1:3000/en", wait_until="networkidle")
            page.fill("#senior-message-input", MOVE_A_TEXT)
            time.sleep(0.4)
            page.get_by_role("button", name="Check Message").click()
            page.locator('[data-verdict="PAUSE"]').first.wait_for(timeout=15000)
            time.sleep(0.6)
            p2 = BACKUP_DIR / "backup_02_move_a_scam_pause.png"
            page.screenshot(path=str(p2), full_page=False)
            results["moves"]["move_a_scam_en"] = {
                "route": "/en",
                "verdict_badge": page.locator('[data-verdict="PAUSE"]').first.inner_text(),
                "result_tone": page.locator("[data-result-tone]").first.get_attribute("data-result-tone"),
                "api_response": api_responses[-1] if api_responses else None,
            }

            # --- MOVE (b): Genuine bank OTP on /en ---
            page.get_by_role("button", name="Clear").click()
            page.fill("#senior-message-input", MOVE_B_TEXT)
            time.sleep(0.4)
            page.get_by_role("button", name="Check Message").click()
            page.locator('[data-result-tone="calm"]').first.wait_for(timeout=15000)
            time.sleep(0.6)
            p3 = BACKUP_DIR / "backup_03_move_b_otp_calm.png"
            page.screenshot(path=str(p3), full_page=False)
            results["moves"]["move_b_genuine_otp"] = {
                "route": "/en",
                "verdict_badge": page.locator('[data-verdict="NO_MONEY_OR_DATA_REQUEST"]').first.inner_text(),
                "result_tone": "calm",
                "api_response": api_responses[-1] if api_responses else None,
            }

            # --- MOVE (c): Real screenshot upload of synthetic_demo_bill.png on /en ---
            file_input = page.locator('input[type="file"]').first
            file_input.scroll_into_view_if_needed()
            file_input.set_input_files(str(BILL_PATH))
            time.sleep(0.4)
            # Click upload/check button inside screenshot section
            ss_section = page.locator('section[aria-label="Check a screenshot"]')
            ss_btn = ss_section.locator('button[type="submit"], button:has-text("Check"), button:has-text("Scan")').first
            ss_btn.click()
            ss_section.locator("[data-verdict]").first.wait_for(timeout=15000)
            time.sleep(0.6)
            ss_section.scroll_into_view_if_needed()
            p4 = BACKUP_DIR / "backup_04_move_c_screenshot_failsafe.png"
            page.screenshot(path=str(p4), full_page=False)
            results["moves"]["move_c_screenshot_upload"] = {
                "route": "/en",
                "uploaded_file": str(BILL_PATH.name),
                "verdict_badge": ss_section.locator("[data-verdict]").first.inner_text(),
                "api_response": api_responses[-1] if api_responses else None,
            }

            # --- MOVE (d): Tamil scam + Listen + Share with Family on /ta ---
            page.goto("http://127.0.0.1:3000/ta", wait_until="networkidle")
            page.fill("#senior-message-input", MOVE_D_TEXT)
            time.sleep(0.4)
            page.get_by_role("button", name="செய்தியைச் சரிபார்க்கவும்").click()
            page.locator('[data-verdict="PAUSE"]').first.wait_for(timeout=15000)
            time.sleep(0.5)

            # Click Listen (technical playback check — cannot verify physical audio output in headless browser)
            listen_btn = page.locator('button[aria-label*="Listen"], button:has-text("கேளுங்கள்")').first
            listen_clicked = False
            listen_note = ""
            if listen_btn.count() > 0:
                listen_btn.click()
                listen_clicked = True
                time.sleep(0.8)
                statuses = page.locator('[role="status"]').all_inner_texts()
                listen_note = " | ".join(s.strip() for s in statuses if s.strip())

            # Click Share with Family (Tamil) to open confirmation modal
            page.get_by_role("button", name="குடும்பத்துடன் பகிரவும்").click()
            share_region = page.locator('div[role="region"]').first
            share_region.wait_for(timeout=5000)
            share_preview = share_region.locator("pre").inner_text()
            wa_href = share_region.locator('a[href^="https://wa.me/"]').get_attribute("href") or ""
            time.sleep(0.8)
            p5 = BACKUP_DIR / "backup_05_move_d_tamil_share.png"
            page.screenshot(path=str(p5), full_page=True)
            results["moves"]["move_d_tamil_listen_share"] = {
                "route": "/ta",
                "verdict_badge": page.locator('[data-verdict="PAUSE"]').first.inner_text(),
                "listen_clicked": listen_clicked,
                "listen_status_text": listen_note,
                "physical_audio_verified": False,
                "share_modal_opened": True,
                "share_excludes_raw_message": ("kyc.help@okaxis" not in share_preview),
                "wa_url_present": wa_href.startswith("https://wa.me/?text="),
                "api_response": api_responses[-1] if api_responses else None,
            }

            # Close recorded context so Playwright finalizes the .webm video
            video_obj = page.video
            context.close()
            raw_webm = Path(video_obj.path()) if video_obj else None

            # --- Artefact 6: backup_06_check_llm_toggle.png on /en/check ---
            chk_page = browser.new_page(viewport={"width": 1280, "height": 900})
            chk_page.goto("http://127.0.0.1:3000/en/check", wait_until="networkidle")
            time.sleep(0.6)
            p6 = BACKUP_DIR / "backup_06_check_llm_toggle.png"
            chk_page.screenshot(path=str(p6), full_page=False)
            chk_page.close()

            browser.close()

        # Convert genuine Playwright recording to backup_07_demo_recording.mp4
        p7 = BACKUP_DIR / "backup_07_demo_recording.mp4"
        if raw_webm and raw_webm.exists():
            conv = _convert_webm_to_mp4(raw_webm, p7)
            results["artefacts"]["backup_07_demo_recording.mp4"] = conv
        else:
            results["artefacts"]["backup_07_demo_recording.mp4"] = {"ok": False, "error": "No Playwright video file created"}

    # Verify all 6 PNGs open cleanly with Pillow
    for png_name in (
        "backup_01_preflight.png",
        "backup_02_move_a_scam_pause.png",
        "backup_03_move_b_otp_calm.png",
        "backup_04_move_c_screenshot_failsafe.png",
        "backup_05_move_d_tamil_share.png",
        "backup_06_check_llm_toggle.png",
    ):
        pp = BACKUP_DIR / png_name
        with Image.open(pp) as im:
            results["artefacts"][png_name] = {
                "ok": True,
                "format": im.format,
                "size": list(im.size),
                "bytes": pp.stat().st_size,
            }

    report_path = BACKUP_DIR / "demo_moves_verification.json"
    report_path.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
