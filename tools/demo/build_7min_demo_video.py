"""Build a genuine, narrated ~7-minute Kavach demo video (demo_assets/KAVACH_7min_Demo.mp4).

Combines:
1. Synthesized voiceover narration from the exact 6-segment spoken script in docs/DEMO_7MIN.md
   (edge-tts en-IN-NeerjaNeural, with Windows SAPI fallback).
2. Genuine headless Chromium screen recordings via Playwright against live http://127.0.0.1:3000
   and http://127.0.0.1:8000, paced to match each segment's exact audio duration.
3. Bundled imageio-ffmpeg H.264 + AAC muxing into a single playable MP4.
"""

from __future__ import annotations

import asyncio
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import imageio_ffmpeg
from playwright.sync_api import Page, sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
DEMO_DOC = REPO_ROOT / "docs" / "DEMO_7MIN.md"
DEMO_ASSETS = REPO_ROOT / "demo_assets"
BILL_PATH = DEMO_ASSETS / "synthetic_demo_bill.png"
OUT_MP4 = DEMO_ASSETS / "KAVACH_7min_Demo.mp4"
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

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


def _extract_spoken_segments() -> list[tuple[str, str]]:
    txt = DEMO_DOC.read_text(encoding="utf-8")
    segs = re.findall(r"### (Segment \d+[^\n]+).*?- \*\*Spoken script:\*\*\s*\n\s*> ([^\n]+)", txt, flags=re.S)
    assert len(segs) == 6, f"Expected 6 segments in DEMO_7MIN.md, found {len(segs)}"
    return [(title.strip(), spoken.strip()) for title, spoken in segs]


async def _synth_edge_tts(text: str, out_mp3: Path, voice: str = "en-IN-NeerjaNeural") -> None:
    import edge_tts

    comm = edge_tts.Communicate(text, voice=voice, rate="-8%")
    await comm.save(str(out_mp3))


def _synth_sapi_wav(text: str, out_wav: Path) -> None:
    ps_script = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.Rate = -1; "
        f"$s.SetOutputToWaveFile('{out_wav}'); "
        f"$s.Speak(@'\n{text}\n'@); "
        "$s.Dispose();"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=True)


def _probe_duration(media_path: Path) -> float:
    res = subprocess.run(
        [FFMPEG, "-i", str(media_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", res.stderr)
    if not m:
        return 0.0
    h, mn, s = int(m.group(1)), int(m.group(2)), float(m.group(3))
    return h * 3600 + mn * 60 + s


def _synthesize_all_audio(segments: list[tuple[str, str]], work_dir: Path) -> list[tuple[Path, float]]:
    audio_files: list[tuple[Path, float]] = []
    for idx, (_title, spoken) in enumerate(segments, start=1):
        mp3_path = work_dir / f"seg{idx}.mp3"
        try:
            asyncio.run(_synth_edge_tts(spoken, mp3_path))
            dur = _probe_duration(mp3_path)
            if dur > 1.0:
                audio_files.append((mp3_path, dur))
                continue
        except Exception:
            pass
        wav_path = work_dir / f"seg{idx}.wav"
        _synth_sapi_wav(spoken, wav_path)
        dur = _probe_duration(wav_path)
        audio_files.append((wav_path, dur))
    return audio_files


def _sleep_until(start_t: float, target_sec: float) -> None:
    rem = target_sec - (time.perf_counter() - start_t)
    if rem > 0.05:
        time.sleep(rem)


def _slide_html(title: str, subtitle: str, body_html: str, badge: str = "KAVACH · 7-MINUTE LIVE DEMO") -> str:
    return f"""<!doctype html>
<html>
<head><meta charset="utf-8" /></head>
<body style="margin:0;background:#0b172a;color:#f8fafc;font-family:'Segoe UI',Arial,sans-serif;width:1280px;height:720px;box-sizing:border-box;padding:44px 56px;display:flex;flex-direction:column;justify-content:space-between;">
  <div>
    <div style="display:inline-block;padding:6px 14px;border-radius:999px;background:#1e3a5f;color:#7dd3fc;font-size:14px;font-weight:700;letter-spacing:0.06em;">{html.escape(badge)}</div>
    <h1 style="margin:16px 0 8px 0;font-size:38px;line-height:1.15;color:#ffffff;">{html.escape(title)}</h1>
    <p style="margin:0 0 26px 0;font-size:20px;color:#cbd5e1;">{html.escape(subtitle)}</p>
    {body_html}
  </div>
  <div style="display:flex;justify-content:space-between;font-size:14px;color:#94a3b8;border-top:1px solid #1e293b;padding-top:14px;">
    <span>Kavach — WhatsApp-first pause button for household money decisions</span>
    <span>Local live verification · Zero synthetic accuracy claims</span>
  </div>
</body>
</html>"""


def _record_segment(
    browser: Any,
    work_dir: Path,
    seg_idx: int,
    target_sec: float,
    runner: Any,
) -> Path:
    seg_vid_dir = work_dir / f"vid_seg{seg_idx}"
    seg_vid_dir.mkdir(parents=True, exist_ok=True)
    ctx = browser.new_context(
        viewport={"width": 1280, "height": 720},
        record_video_dir=str(seg_vid_dir),
        record_video_size={"width": 1280, "height": 720},
    )
    page = ctx.new_page()
    t0 = time.perf_counter()
    runner(page, t0, target_sec)
    _sleep_until(t0, target_sec)
    vid = page.video
    ctx.close()
    assert vid is not None
    return Path(vid.path())


def main() -> None:
    assert DEMO_DOC.exists(), f"Missing {DEMO_DOC}"
    assert BILL_PATH.exists(), f"Missing {BILL_PATH}"
    segments = _extract_spoken_segments()

    # Capture real preflight output for Segment 2
    env = dict(os.environ)
    env["KAVACH_ENV"] = "development"
    pf_out = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "demo" / "preflight.py")],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()

    with tempfile.TemporaryDirectory() as tmp:
        work_dir = Path(tmp)
        print("1/3 Synthesizing 6 voiceover segments...")
        audio_list = _synthesize_all_audio(segments, work_dir)
        for i, (ap, dur) in enumerate(audio_list, start=1):
            print(f"  Segment {i}: {ap.name} -> {dur:.2f}s")

        # Record each segment's genuine Playwright browser video synced to its exact audio duration
        print("2/3 Recording 6 live Playwright segments (1280x720)...")
        muxed_segments: list[Path] = []

        with sync_playwright() as p:
            launch_kwargs: dict[str, Any] = {"headless": True}
            if Path(CHROME_PATH).exists():
                launch_kwargs["executable_path"] = CHROME_PATH
            browser = p.chromium.launch(**launch_kwargs)

            # Segment 1: Live /en homepage tour (font controls, message box, 1930 banner)
            def seg1(page: Page, t0: float, dur: float) -> None:
                page.goto("http://127.0.0.1:3000/en", wait_until="networkidle")
                _sleep_until(t0, dur * 0.25)
                # Demonstrate A+ font resize and A reset live
                inc = page.get_by_role("button", name="A+ Increase text size")
                if inc.count() > 0:
                    inc.click()
                    time.sleep(2.5)
                    page.get_by_role("button", name="A Reset text size to default").click()
                _sleep_until(t0, dur * 0.55)
                page.evaluate("window.scrollTo({top: 680, behavior: 'smooth'})")
                _sleep_until(t0, dur * 0.85)
                page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")

            # Segment 2: Architecture diagram + real preflight.py output
            def seg2(page: Page, t0: float, dur: float) -> None:
                arch_body = """
                <div style="display:grid;grid-template-columns:1.15fr 0.85fr;gap:24px;">
                  <pre style="margin:0;background:#0f172a;border:2px solid #334155;border-radius:16px;padding:22px;font-family:Consolas,monospace;font-size:15px;line-height:1.5;color:#e2e8f0;">Input (text / screenshot)
   │
   ▼
Normalizer (obfuscation &amp; script check)
   │  apps/api/kavach/extract/entities.py
   ▼
17 Deterministic Rules + Entity Checks
   │  apps/api/rules/scam_rules.yaml
   ▼
Deterministic Verdict Engine
   │  STOP / PAUSE / CHECK / NO_MONEY_OR_DATA_REQUEST
   │
   ├──► [OPTIONAL-OFF by default: provider=fake]
   │    Gated LLM Second Opinion (qwen2.5:3b)
   │    • Runs ONLY after rules
   │    • Raise-risk-only + verbatim quote required
   ▼
Plain-Language Explanation + Safety Validator</pre>
                  <div style="background:#0f172a;border:2px solid #0284c7;border-radius:16px;padding:18px;overflow:hidden;">
                    <div style="color:#38bdf8;font-family:Consolas,monospace;font-size:13px;font-weight:700;margin-bottom:8px;">$ python tools/demo/preflight.py (LIVE)</div>
                    <pre style="margin:0;font-family:Consolas,monospace;font-size:11.5px;line-height:1.35;color:#cbd5e1;white-space:pre-wrap;">""" + html.escape(pf_out[:1250]) + """</pre>
                  </div>
                </div>"""
                page.set_content(_slide_html("Architecture: Rules Decide First, Model Is Bounded", "Deterministic pipeline with an optional, raise-risk-only LLM second opinion", arch_body, "SEGMENT 2 · ARCHITECTURE"))
                _sleep_until(t0, dur)

            # Segment 3: Live 4 Demo Moves on /en and /ta
            def seg3(page: Page, t0: float, dur: float) -> None:
                # Move (a) — English electricity scam
                page.goto("http://127.0.0.1:3000/en", wait_until="networkidle")
                time.sleep(1.2)
                page.fill("#senior-message-input", MOVE_A_TEXT)
                time.sleep(1.5)
                page.get_by_role("button", name="Check Message").click()
                page.locator('[data-verdict="PAUSE"]').first.wait_for(timeout=15000)
                page.evaluate("window.scrollTo({top: 260, behavior: 'smooth'})")
                _sleep_until(t0, dur * 0.27)

                # Move (b) — Genuine bank OTP
                page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
                page.get_by_role("button", name="Clear").click()
                time.sleep(0.8)
                page.fill("#senior-message-input", MOVE_B_TEXT)
                time.sleep(1.2)
                page.get_by_role("button", name="Check Message").click()
                page.locator('[data-result-tone="calm"]').first.wait_for(timeout=15000)
                page.evaluate("window.scrollTo({top: 260, behavior: 'smooth'})")
                _sleep_until(t0, dur * 0.52)

                # Move (c) — Real screenshot upload of synthetic_demo_bill.png
                file_input = page.locator('input[type="file"]').first
                file_input.scroll_into_view_if_needed()
                time.sleep(1.0)
                file_input.set_input_files(str(BILL_PATH))
                time.sleep(1.0)
                ss_section = page.locator('section[aria-label="Check a screenshot"]')
                ss_section.locator('button[type="submit"], button:has-text("Check"), button:has-text("Scan")').first.click()
                ss_section.locator("[data-verdict]").first.wait_for(timeout=20000)
                ss_section.scroll_into_view_if_needed()
                _sleep_until(t0, dur * 0.75)

                # Move (d) — Tamil /ta + Listen + Share with Family
                page.goto("http://127.0.0.1:3000/ta", wait_until="networkidle")
                time.sleep(1.0)
                page.fill("#senior-message-input", MOVE_D_TEXT)
                time.sleep(1.0)
                page.get_by_role("button", name="செய்தியைச் சரிபார்க்கவும்").click()
                page.locator('[data-verdict="PAUSE"]').first.wait_for(timeout=15000)
                page.evaluate("window.scrollTo({top: 300, behavior: 'smooth'})")
                time.sleep(1.5)
                listen_btn = page.locator('button[aria-label*="Listen"], button:has-text("கேளுங்கள்")').first
                if listen_btn.count() > 0:
                    listen_btn.click()
                    time.sleep(1.5)
                page.get_by_role("button", name="குடும்பத்துடன் பகிரவும்").click()
                page.locator('div[role="region"]').first.wait_for(timeout=5000)
                page.locator('div[role="region"]').first.scroll_into_view_if_needed()

            # Segment 4: /en/check live workspace + 3-Way Ablation Slide (SYNTHETIC DEV DATA)
            def seg4(page: Page, t0: float, dur: float) -> None:
                page.goto("http://127.0.0.1:3000/en/check", wait_until="networkidle")
                _sleep_until(t0, dur * 0.35)
                ablation_body = """
                <div style="background:#7c2d12;border:1px solid #f97316;border-radius:12px;padding:12px 18px;margin-bottom:18px;font-size:16px;color:#ffedd5;">
                  <strong>LABEL: SYNTHETIC DEV DATA</strong> (10-case heldout_v2 slice, CPU Intel i5-1334U) — NOT real-world accuracy
                </div>
                <table style="width:100%;border-collapse:collapse;font-size:17px;background:#0f172a;border:1px solid #334155;">
                  <thead>
                    <tr style="background:#1e293b;color:#7dd3fc;text-align:left;">
                      <th style="padding:14px;">Configuration</th>
                      <th style="padding:14px;">Model</th>
                      <th style="padding:14px;">Valid JSON</th>
                      <th style="padding:14px;">Mean Latency</th>
                      <th style="padding:14px;">Recall</th>
                      <th style="padding:14px;">Benign FPR</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr style="border-top:1px solid #334155;">
                      <td style="padding:14px;"><strong>A. Deterministic Only</strong></td>
                      <td style="padding:14px;">none (17 rules)</td>
                      <td style="padding:14px;">N/A</td>
                      <td style="padding:14px;">&lt; 5 ms</td>
                      <td style="padding:14px;">83.3% (5/6)</td>
                      <td style="padding:14px;">0.0% (0/4)</td>
                    </tr>
                    <tr style="border-top:1px solid #334155;">
                      <td style="padding:14px;"><strong>B. LLM Only</strong></td>
                      <td style="padding:14px;">qwen2.5:3b (640 tok)</td>
                      <td style="padding:14px;">80.0% (8/10)</td>
                      <td style="padding:14px;">48,518 ms</td>
                      <td style="padding:14px;">83.3% (5/6)</td>
                      <td style="padding:14px;">0.0% (0/4)</td>
                    </tr>
                    <tr style="border-top:1px solid #334155;background:#0c2d48;">
                      <td style="padding:14px;color:#38bdf8;"><strong>C. Combined Hybrid</strong></td>
                      <td style="padding:14px;">Rules + qwen2.5:3b</td>
                      <td style="padding:14px;">80.0% (20% fallback)</td>
                      <td style="padding:14px;">48,518 ms</td>
                      <td style="padding:14px;color:#4ade80;"><strong>100.0% (6/6)</strong></td>
                      <td style="padding:14px;color:#4ade80;"><strong>0.0% (0/4)</strong></td>
                    </tr>
                  </tbody>
                </table>
                <div style="margin-top:20px;display:grid;grid-template-columns:repeat(3,1fr);gap:14px;font-size:15px;">
                  <div style="background:#1e293b;padding:14px;border-radius:12px;"><strong>Raise-Risk Only</strong><br/>LLM can escalate with verbatim quote, never lower a verdict.</div>
                  <div style="background:#1e293b;padding:14px;border-radius:12px;"><strong>Zero Banned Words</strong><br/>Deterministic validator blocks reassurance wording in all 5 locales.</div>
                  <div style="background:#1e293b;padding:14px;border-radius:12px;"><strong>Clean Fallback</strong><br/>Timeouts or broken JSON preserve deterministic rule verdict.</div>
                </div>"""
                page.set_content(_slide_html("The Role of the LLM: Bounded Hybrid Guardrails", "Why rules run first, why default is off on CPU, and what our synthetic ablation showed", ablation_body, "SEGMENT 4 · LLM ARCHITECTURE & ABLATION"))

            # Segment 5: Honest Limits Slide
            def seg5(page: Page, t0: float, dur: float) -> None:
                limits_body = """
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:18px;font-size:18px;line-height:1.45;">
                  <div style="background:#1e293b;border-left:5px solid #f59e0b;border-radius:12px;padding:18px;">
                    <strong style="color:#fbbf24;">1. No Real-World Accuracy Number</strong><br/>
                    All evaluations use synthetic dev data. Both internal holdout splits overlap with tuned scenarios (contaminated). Unbiased accuracy requires human-blind data.
                  </div>
                  <div style="background:#1e293b;border-left:5px solid #f59e0b;border-radius:12px;padding:18px;">
                    <strong style="color:#fbbf24;">2. Homepage Is Rule-Based Today</strong><br/>
                    Local LLM inference takes ~48.5s on CPU and needs GPU hosting to stay under 2 seconds.
                  </div>
                  <div style="background:#1e293b;border-left:5px solid #ef4444;border-radius:12px;padding:18px;">
                    <strong style="color:#f87171;">3. Audio / Voice-Note ASR Not Built</strong><br/>
                    Audio tab is honestly disabled (`ASR_PROVIDER=fake` / planned).
                  </div>
                  <div style="background:#1e293b;border-left:5px solid #ef4444;border-radius:12px;padding:18px;">
                    <strong style="color:#f87171;">4. Live Credentials &amp; Native Review Pending</strong><br/>
                    Live Meta WhatsApp, SMS OTP, and Linux Postgres/Redis/Tesseract are mock-verified locally; ta/hi/te/ml copy is machine-drafted.
                  </div>
                </div>"""
                page.set_content(_slide_html("Honest Limits: What Kavach Has Not Proved Yet", "Transparent engineering boundaries from KAVACH_REMAINING_ISSUES.md", limits_body, "SEGMENT 5 · HONEST LIMITS"))
                _sleep_until(t0, dur)

            # Segment 6: Live 1930 Emergency Card on /en + Closing Roadmap Slide
            def seg6(page: Page, t0: float, dur: float) -> None:
                page.goto("http://127.0.0.1:3000/en", wait_until="networkidle")
                page.locator('section[aria-label="Emergency Cybercrime Help"]').scroll_into_view_if_needed()
                _sleep_until(t0, dur * 0.50)
                next_body = """
                <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:18px;font-size:17px;line-height:1.45;">
                  <div style="background:#1e293b;border-top:4px solid #38bdf8;border-radius:12px;padding:20px;">
                    <strong style="color:#7dd3fc;">1. Human-Blind Eval</strong><br/>
                    Collect N ≥ 200 consented, redacted real-world messages from volunteers for an unbiased benchmark.
                  </div>
                  <div style="background:#1e293b;border-top:4px solid #38bdf8;border-radius:12px;padding:20px;">
                    <strong style="color:#7dd3fc;">2. Native-Speaker Review</strong><br/>
                    Review Tamil, Hindi, Telugu, and Malayalam UI &amp; privacy strings with native speakers.
                  </div>
                  <div style="background:#1e293b;border-top:4px solid #38bdf8;border-radius:12px;padding:20px;">
                    <strong style="color:#7dd3fc;">3. Senior Usability Testing</strong><br/>
                    Run supervised sessions with 5–10 senior citizens on older Android handsets.
                  </div>
                </div>
                <div style="margin-top:24px;background:#7f1d1d;border:2px solid #ef4444;border-radius:14px;padding:18px 22px;font-size:18px;">
                  <strong>Official Emergency Channels (verified via https://i4c.mha.gov.in/):</strong>
                  Call <strong>1930</strong> · Report at <strong>https://cybercrime.gov.in/</strong> · <em>A freeze is not guaranteed, but fast reporting improves the chance.</em>
                </div>"""
                page.set_content(_slide_html("What's Next & Official 1930 Cybercrime Help", "Real human evidence next — and immediate recovery links on every screen", next_body, "SEGMENT 6 · ROADMAP & 1930 HELP"))

            runners = [seg1, seg2, seg3, seg4, seg5, seg6]
            for idx, (runner, (audio_path, audio_dur)) in enumerate(zip(runners, audio_list, strict=True), start=1):
                print(f"  Recording Segment {idx} ({audio_dur:.1f}s)...")
                raw_webm = _record_segment(browser, work_dir, idx, audio_dur + 0.6, runner)
                seg_mp4 = work_dir / f"mux_seg{idx}.mp4"
                subprocess.run(
                    [
                        FFMPEG,
                        "-y",
                        "-i",
                        str(raw_webm),
                        "-i",
                        str(audio_path),
                        "-c:v",
                        "libx264",
                        "-preset",
                        "veryfast",
                        "-crf",
                        "23",
                        "-pix_fmt",
                        "yuv420p",
                        "-r",
                        "25",
                        "-c:a",
                        "aac",
                        "-b:a",
                        "128k",
                        "-ar",
                        "44100",
                        "-ac",
                        "2",
                        "-shortest",
                        str(seg_mp4),
                    ],
                    check=True,
                    capture_output=True,
                )
                muxed_segments.append(seg_mp4)

            browser.close()

        # 3. Concatenate all 6 muxed segments cleanly into demo_assets/KAVACH_7min_Demo.mp4
        print("3/3 Concatenating all 6 segments into KAVACH_7min_Demo.mp4...")
        concat_file = work_dir / "concat.txt"
        concat_file.write_text(
            "\n".join(f"file '{p.as_posix()}'" for p in muxed_segments) + "\n",
            encoding="utf-8",
        )
        OUT_MP4.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                FFMPEG,
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_file),
                "-c",
                "copy",
                "-movflags",
                "+faststart",
                str(OUT_MP4),
            ],
            check=True,
            capture_output=True,
        )

    final_dur = _probe_duration(OUT_MP4)
    summary = {
        "output_path": str(OUT_MP4),
        "exists": OUT_MP4.exists(),
        "size_mb": round(OUT_MP4.stat().st_size / (1024 * 1024), 2),
        "duration_seconds": round(final_dur, 2),
        "duration_mm_ss": f"{int(final_dur // 60)}m {int(final_dur % 60):02d}s",
        "segment_audio_durations": [round(d, 2) for _, d in audio_list],
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
