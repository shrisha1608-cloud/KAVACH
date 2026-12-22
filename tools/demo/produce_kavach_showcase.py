"""Produce a 1920x1080, 6-part, multi-layout, subtitled, music-scored KAVACH showcase video for UnleashLLM.

Outputs:
  - demo_assets/KAVACH_UnleashLLM_Showcase_1080p.mp4
  - demo_assets/KAVACH_UnleashLLM_Showcase_1080p.srt

Layouts used across the 6 parts:
  - Layout A: Full-Screen Live Application (95-100% screen)
  - Layout B: Picture-in-Picture (82% live app + unobtrusive narrator/context card)
  - Layout C: Split-Screen (balanced left/right comparison or live app + evidence)
  - Layout D: Full-Screen Animated Architecture (step-by-step CSS-animated pipeline)
  - Layout E: Feature Callout Zoom (smooth CSS zoom highlight onto specific UI result card)
"""

from __future__ import annotations

import asyncio
import html
import json
import math
import os
import re
import struct
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path
from typing import Any

import imageio_ffmpeg
from playwright.sync_api import Page, sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
DEMO_ASSETS = REPO_ROOT / "demo_assets"
BILL_PATH = DEMO_ASSETS / "synthetic_demo_bill.png"
OUT_MP4 = DEMO_ASSETS / "KAVACH_UnleashLLM_Showcase_1080p.mp4"
OUT_SRT = DEMO_ASSETS / "KAVACH_UnleashLLM_Showcase_1080p.srt"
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

# Six timed parts (~920 words total -> ~7:00 at natural narration pacing). Zero banned reassurance words.
PARTS: list[dict[str, str]] = [
    {
        "id": "part1_intro",
        "title": "Part 1: Product Introduction",
        "spoken": (
            "Meet Kavach — built for the UnleashLLM hackathon. "
            "Every day across India, senior citizens and first-time digital payment users receive urgent WhatsApp messages and SMS threats: "
            "your electricity will be cut tonight, your bank KYC is expiring, share this OTP immediately. "
            "In that sixty-second panic, families lose life savings before anyone can double-check. "
            "Kavach is a pause button for household money decisions. "
            "It helps older adults slow down, inspect warning signs in plain language, and involve a trusted family member before paying."
        ),
    },
    {
        "id": "part2_app_tour",
        "title": "Part 2: Understanding the Application",
        "spoken": (
            "Here is the live Kavach application running locally. "
            "The interface is designed around one clear task for seniors: paste a suspicious message or upload a screenshot. "
            "At the top, users can switch across five Indian languages — English, Tamil, Hindi, Telugu, and Malayalam — "
            "and adjust text size with one-tap A-minus, A, and A-plus controls that persist on their device. "
            "Below the quick-check box sits screenshot upload, an immediate nineteen-thirty cybercrime help card for anyone who already paid, "
            "and links to the full conversation workspace, consent-gated Family Guardian dashboard, and plain-language privacy notice."
        ),
    },
    {
        "id": "part3_live_demo",
        "title": "Part 3: Full Application Demonstration",
        "spoken": (
            "Now let us walk through four real checks against our live backend. Every sample is synthetic and created specifically for this demonstration. "
            "First, a user pastes an urgent electricity disconnection threat demanding rupees fourteen fifty or a six-digit OTP, and clicks Check Message. "
            "Within milliseconds, Kavach returns Pause: verify first, flags the urgency pressure, and advises confirming on an official utility number before acting. "
            "Second, what about a genuine bank message? We clear the box and paste a State Bank OTP alert that explicitly says never share this OTP. "
            "Kavach does not cry wolf. It displays a calm, neutral card — No warning signs found — while honestly reminding the user that no automated tool can prove zero risk. "
            "Third, let us test real screenshot upload. We select our fictional electricity disconnection bill image and submit it to the backend. "
            "Kavach extracts the bill text, detects the urgency and payment pressure, and flags Pause: verify first — so seniors do not have to retype screenshots. "
            "Fourth, let us switch to the Tamil interface. We paste a Tamil bank KYC suspension scam and run the check. "
            "Kavach responds in Tamil with a clear Pause verdict. A senior can tap Listen to hear the guidance read aloud using device voice fallback, "
            "or tap Share with Family. Notice the explicit confirmation panel: it prepares a concise WhatsApp summary while excluding the raw suspicious message text for privacy."
        ),
    },
    {
        "id": "part4_llm_architecture",
        "title": "Part 4: How Kavach Uses LLMs",
        "spoken": (
            "Now let us look under the hood at how Kavach integrates language models — and where it intentionally does not. "
            "First, an important technical truth: by default, Kavach runs with KAVACH_LLM_PROVIDER set to fake and makes zero LLM calls. "
            "Every message first passes through our obfuscation normalizer, seventeen deterministic scam rules, and a pure rule-based verdict engine. "
            "When an operator explicitly enables a supported model such as local Ollama qwen2.5-3b or an OpenAI-compatible endpoint, "
            "the LLM operates strictly as a secondary layer after the rules, gated to uncertain or no-signal cases. "
            "A deterministic escalation gate enforces three strict rules: the model can only raise risk and never lower a rule verdict; "
            "every risk claim must cite a verbatim quote verified in the original input; "
            "and if the model times out or outputs invalid JSON, Kavach falls back cleanly to the deterministic verdict. "
            "An optional grounded explainer and Layer-2 judge sit behind a deterministic safety validator that blocks banned reassurance wording across all five locales. "
            "On our ten-case synthetic dev ablation slice, deterministic rules alone scored five of six recall in under five milliseconds; "
            "qwen2.5-3b alone took forty-eight seconds on CPU with a twenty percent fallback rate; "
            "and combining both reached six of six recall with zero false positives on difficult benign notices — showing how hybrid guardrails complement rules."
        ),
    },
    {
        "id": "part5_strengths_limits",
        "title": "Part 5: Technical Strengths and Honest Limitations",
        "spoken": (
            "Let us summarize both our engineering strengths and our honest current limitations. "
            "On the engineering side: five-language UI parity, seventeen deterministic rules, bounded raise-risk-only LLM escalation, "
            "automatic twenty-four-hour expiry for private alert content, authenticated at-rest encryption for guardian phone numbers, "
            "ten-of-ten jest-axe accessibility checks, and over three hundred automated backend and frontend tests. "
            "Equally important are our limitations. We do not claim a real-world accuracy number yet: every benchmark so far used synthetic dev data, "
            "and our internal holdout splits overlap with tuned scenarios. "
            "Voice-note ASR is not built yet, so the audio tab is honestly disabled. "
            "Live WhatsApp Cloud API, SMS OTP gateways, and Linux Postgres, Redis, and Tesseract integration tests remain pending external credentials and CI, "
            "and our four Indian-language bundles are machine-drafted and awaiting native-speaker review."
        ),
    },
    {
        "id": "part6_closing",
        "title": "Part 6: Closing",
        "spoken": (
            "Next, we are focusing on real human evidence: collecting two hundred consented, redacted messages for an unbiased human-blind evaluation, "
            "completing native-speaker language reviews, and running supervised usability sessions with senior citizens. "
            "And whenever someone has already transferred money, every screen in Kavach connects directly to India's official National Cyber Crime Helpline nineteen thirty "
            "and cybercrime.gov.in — verified from the Ministry of Home Affairs I4C portal — with an honest reminder that a freeze is never guaranteed. "
            "Kavach: Pause. Verify. Protect. Built for UnleashLLM. Thank you for watching."
        ),
    },
]


def _fmt_srt_time(seconds: float) -> str:
    ms = max(0, int(round(seconds * 1000)))
    h = ms // 3_600_000
    ms %= 3_600_000
    m = ms // 60_000
    ms %= 60_000
    s = ms // 1000
    ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _probe_duration(media_path: Path) -> float:
    res = subprocess.run([FFMPEG, "-i", str(media_path)], capture_output=True, text=True, check=False)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", res.stderr)
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


async def _synth_edge_with_cues(text: str, out_mp3: Path, voice: str = "en-IN-NeerjaNeural") -> list[tuple[float, float, str]]:
    import edge_tts

    comm = edge_tts.Communicate(text, voice=voice, rate="+2%")
    cues: list[tuple[float, float, str]] = []
    with out_mp3.open("wb") as fh:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                fh.write(chunk["data"])
            elif ctype in {"SentenceBoundary", "WordBoundary"}:
                offset_s = float(chunk.get("offset", 0)) / 10_000_000.0
                dur_s = float(chunk.get("duration", 0)) / 10_000_000.0
                txt = str(chunk.get("text", "")).strip()
                if txt:
                    cues.append((offset_s, offset_s + dur_s, txt))
    return cues


def _chunk_sentences_for_srt(text: str, total_dur: float) -> list[tuple[float, float, str]]:
    """Fallback proportional sentence chunking (max ~12 words per subtitle line)."""
    raw_sents = [s.strip() for s in re.split(r"(?<=[.!?—:])\s+", text) if s.strip()]
    chunks: list[str] = []
    for s in raw_sents:
        words = s.split()
        if len(words) <= 14:
            chunks.append(s)
        else:
            for i in range(0, len(words), 12):
                chunks.append(" ".join(words[i : i + 12]))
    total_chars = max(1, sum(len(c) for c in chunks))
    out: list[tuple[float, float, str]] = []
    cur = 0.0
    for c in chunks:
        seg_d = total_dur * (len(c) / total_chars)
        out.append((cur, min(total_dur, cur + seg_d), c))
        cur += seg_d
    return out


def _group_word_cues(cues: list[tuple[float, float, str]], total_dur: float, fallback_text: str) -> list[tuple[float, float, str]]:
    if not cues:
        return _chunk_sentences_for_srt(fallback_text, total_dur)
    # If SentenceBoundary cues are already multi-word, split long ones gently; if WordBoundary, group into ~10-word lines
    avg_words = sum(len(c[2].split()) for c in cues) / max(1, len(cues))
    if avg_words > 2.5:
        out: list[tuple[float, float, str]] = []
        for st, en, txt in cues:
            words = txt.split()
            if len(words) <= 14:
                out.append((st, en, txt))
            else:
                n = math.ceil(len(words) / 12)
                dt = (en - st) / n
                for i in range(n):
                    part = " ".join(words[i * 12 : (i + 1) * 12])
                    out.append((st + i * dt, st + (i + 1) * dt, part))
        return out
    grouped: list[tuple[float, float, str]] = []
    buf_words: list[str] = []
    buf_start = cues[0][0]
    buf_end = cues[0][1]
    for st, en, word in cues:
        if not buf_words:
            buf_start = st
        buf_words.append(word)
        buf_end = en
        if len(buf_words) >= 10 or word.endswith((".", "!", "?", "—")):
            grouped.append((buf_start, buf_end, " ".join(buf_words)))
            buf_words = []
    if buf_words:
        grouped.append((buf_start, buf_end, " ".join(buf_words)))
    return grouped


def _generate_ambient_music_wav(out_wav: Path, duration_sec: float, sr: int = 22050) -> None:
    """Generate a gentle, royalty-free ambient synth chord bed (Cmaj7 -> Am7 -> Fmaj7 -> G6)."""
    chords = [
        [261.63, 329.63, 392.00, 493.88],  # Cmaj7
        [220.00, 261.63, 329.63, 392.00],  # Am7
        [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        [196.00, 246.94, 293.66, 329.63],  # G6
    ]
    bar_sec = 8.0
    total_samples = int(duration_sec * sr)
    fade_samples = int(3.0 * sr)

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        chunk_size = sr
        for start in range(0, total_samples, chunk_size):
            end = min(total_samples, start + chunk_size)
            buf = bytearray()
            for n in range(start, end):
                t = n / sr
                chord_idx = int(t // bar_sec) % len(chords)
                bar_pos = (t % bar_sec) / bar_sec
                # Smooth crossfade envelope within each 8s bar
                bar_env = math.sin(math.pi * bar_pos) ** 0.45
                # Global fade in/out
                g_env = 1.0
                if n < fade_samples:
                    g_env = n / fade_samples
                elif n > total_samples - fade_samples:
                    g_env = max(0.0, (total_samples - n) / fade_samples)
                val = 0.0
                for f in chords[chord_idx]:
                    val += math.sin(2.0 * math.pi * f * t) + 0.15 * math.sin(2.0 * math.pi * (f * 0.5) * t)
                sample = int(max(-1.0, min(1.0, (val / 5.5) * bar_env * g_env * 0.35)) * 32767)
                buf.extend(struct.pack("<hh", sample, sample))
            wf.writeframes(bytes(buf))


def _sleep_until(t0: float, target_sec: float) -> None:
    rem = target_sec - (time.perf_counter() - t0)
    if rem > 0.05:
        time.sleep(rem)


def _inject_pip_overlay(page: Page, badge: str, heading: str, sub: str) -> None:
    """Layout B: unobtrusive bottom-right narrator/context pill while keeping ~85% of the live app visible."""
    page.evaluate(
        """([badge, heading, sub]) => {
            let el = document.getElementById('kavach-demo-pip');
            if (!el) {
                el = document.createElement('div');
                el.id = 'kavach-demo-pip';
                Object.assign(el.style, {
                    position: 'fixed', right: '28px', bottom: '86px', width: '360px',
                    background: 'rgba(11, 23, 42, 0.92)', color: '#f8fafc',
                    border: '1px solid rgba(56, 189, 248, 0.55)', borderRadius: '18px',
                    padding: '16px 20px', zIndex: '99999',
                    boxShadow: '0 18px 42px rgba(2, 6, 23, 0.45)',
                    fontFamily: 'Segoe UI, Inter, sans-serif',
                    transition: 'opacity 0.4s ease'
                });
                document.body.appendChild(el);
            }
            el.innerHTML = `
                <div style="display:flex;align-items:center;gap:8px;margin-bottom:6px;">
                  <span style="width:9px;height:9px;border-radius:50%;background:#38bdf8;display:inline-block;"></span>
                  <span style="font-size:11px;font-weight:700;letter-spacing:0.08em;color:#7dd3fc;">${badge}</span>
                </div>
                <div style="font-size:16px;font-weight:700;color:#ffffff;margin-bottom:4px;">${heading}</div>
                <div style="font-size:13px;color:#cbd5e1;line-height:1.4;">${sub}</div>
            `;
        }""",
        [badge, heading, sub],
    )


def _remove_pip_overlay(page: Page) -> None:
    page.evaluate("() => { const el = document.getElementById('kavach-demo-pip'); if (el) el.remove(); }")


def _zoom_callout(page: Page, selector: str, scale: float = 1.14) -> None:
    """Layout E: smooth feature callout zoom & highlight ring onto a specific UI element."""
    page.evaluate(
        """([sel, sc]) => {
            const target = document.querySelector(sel);
            if (!target) return;
            target.scrollIntoView({ behavior: 'smooth', block: 'center' });
            target.style.transition = 'transform 0.55s cubic-bezier(0.22,1,0.36,1), box-shadow 0.55s ease';
            target.style.transform = `scale(${sc})`;
            target.style.transformOrigin = 'center center';
            target.style.boxShadow = '0 0 0 6px rgba(56, 189, 248, 0.55), 0 24px 60px rgba(15, 23, 42, 0.28)';
            target.style.position = 'relative';
            target.style.zIndex = '50';
        }""",
        [selector, scale],
    )


def _reset_zoom_callout(page: Page, selector: str) -> None:
    page.evaluate(
        """(sel) => {
            const target = document.querySelector(sel);
            if (!target) return;
            target.style.transform = 'scale(1)';
            target.style.boxShadow = '';
            target.style.zIndex = '';
        }""",
        selector,
    )


def _record_part(browser: Any, work_dir: Path, idx: int, dur_sec: float, runner: Any) -> Path:
    vdir = work_dir / f"vid_p{idx}"
    vdir.mkdir(parents=True, exist_ok=True)
    ctx = browser.new_context(
        viewport={"width": 1920, "height": 1080},
        record_video_dir=str(vdir),
        record_video_size={"width": 1920, "height": 1080},
    )
    page = ctx.new_page()
    t0 = time.perf_counter()
    runner(page, t0, dur_sec)
    _sleep_until(t0, dur_sec)
    vid = page.video
    ctx.close()
    assert vid is not None
    return Path(vid.path())


def main() -> None:
    assert BILL_PATH.exists(), f"Missing {BILL_PATH}"
    # Capture live preflight & /en/check screenshot for Split-Screen Layout C
    env = dict(os.environ)
    env["KAVACH_ENV"] = "development"
    pf_json = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "demo" / "preflight.py")],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()

    with tempfile.TemporaryDirectory() as tmp:
        work_dir = Path(tmp)

        print("1/4 Synthesizing neural narration + exact subtitle cues for all 6 parts...")
        part_audio: list[tuple[Path, float, list[tuple[float, float, str]]]] = []
        for idx, part in enumerate(PARTS, start=1):
            mp3 = work_dir / f"part{idx}.mp3"
            raw_cues = asyncio.run(_synth_edge_with_cues(part["spoken"], mp3))
            dur = _probe_duration(mp3)
            cues = _group_word_cues(raw_cues, dur, part["spoken"])
            part_audio.append((mp3, dur, cues))
            print(f"  Part {idx} ({part['id']}): {dur:.2f}s · {len(cues)} subtitle cues")

        total_audio_sec = sum(d for _, d, _ in part_audio)
        print(f"  Total narration duration: {total_audio_sec:.2f}s ({int(total_audio_sec//60)}m {int(total_audio_sec%60):02d}s)")

        # Build master synchronized SRT file
        srt_lines: list[str] = []
        srt_idx = 1
        offset_cursor = 0.0
        for _mp3, dur, cues in part_audio:
            for st, en, txt in cues:
                srt_lines.append(str(srt_idx))
                srt_lines.append(f"{_fmt_srt_time(offset_cursor + st)} --> {_fmt_srt_time(offset_cursor + min(dur, en))}")
                srt_lines.append(txt)
                srt_lines.append("")
                srt_idx += 1
            offset_cursor += dur
        OUT_SRT.parent.mkdir(parents=True, exist_ok=True)
        OUT_SRT.write_text("\n".join(srt_lines), encoding="utf-8")

        # Generate subtle ambient background music WAV
        print("2/4 Generating subtle ambient background music bed (-24 dB)...")
        music_wav = work_dir / "ambient_bed.wav"
        _generate_ambient_music_wav(music_wav, total_audio_sec + 4.0)

        print("3/4 Recording 6 multi-layout 1920x1080 live segments in Chromium...")
        muxed_parts: list[Path] = []
        with sync_playwright() as p:
            launch_kwargs: dict[str, Any] = {"headless": True}
            if Path(CHROME_PATH).exists():
                launch_kwargs["executable_path"] = CHROME_PATH
            browser = p.chromium.launch(**launch_kwargs)

            # PART 1 (0:00-0:40): Cinematic Product Introduction (1920x1080 animated SVG + typography)
            def run_part1(page: Page, t0: float, dur: float) -> None:
                intro_html = """<!doctype html>
<html><head><meta charset="utf-8"/><style>
  @keyframes fadeUp { from { opacity:0; transform:translateY(28px); } to { opacity:1; transform:translateY(0); } }
  @keyframes pulseGlow { 0%,100% { filter:drop-shadow(0 0 24px rgba(16,185,129,0.35)); } 50% { filter:drop-shadow(0 0 42px rgba(56,189,248,0.65)); } }
  body { margin:0; width:1920px; height:1080px; overflow:hidden; background:radial-gradient(circle at 25% 20%, #173459 0%, #0b172a 55%, #060d19 100%); color:#f8fafc; font-family:'Segoe UI',system-ui,sans-serif; display:flex; flex-direction:column; justify-content:center; align-items:center; text-align:center; }
  .pill { animation:fadeUp 0.9s ease both; display:inline-flex; align-items:center; gap:10px; padding:10px 22px; border-radius:999px; background:rgba(16,185,129,0.14); border:1px solid rgba(16,185,129,0.45); color:#6ee7b7; font-size:18px; font-weight:700; letter-spacing:0.12em; margin-bottom:32px; }
  .shield { animation:fadeUp 1.0s ease 0.15s both, pulseGlow 4s ease-in-out infinite; margin-bottom:28px; }
  h1 { animation:fadeUp 1.0s ease 0.3s both; font-size:96px; font-weight:800; letter-spacing:0.06em; margin:0; background:linear-gradient(90deg,#ffffff 0%,#7dd3fc 55%,#6ee7b7 100%); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
  .tag { animation:fadeUp 1.0s ease 0.5s both; font-size:34px; font-weight:600; color:#e2e8f0; margin:16px 0 44px 0; letter-spacing:0.03em; }
  .cards { animation:fadeUp 1.0s ease 0.9s both; display:grid; grid-template-columns:repeat(3,380px); gap:28px; margin-top:8px; }
  .card { background:rgba(15,23,42,0.75); border:1px solid rgba(148,163,184,0.22); border-radius:20px; padding:26px 28px; text-align:left; }
  .card h3 { margin:0 0 8px 0; font-size:22px; color:#7dd3fc; }
  .card p { margin:0; font-size:17px; color:#cbd5e1; line-height:1.5; }
</style></head><body>
  <div class="pill">UNLEASHLLM HACKATHON · PRODUCT SHOWCASE</div>
  <svg class="shield" width="116" height="128" viewBox="0 0 116 128" fill="none">
    <path d="M58 6L108 26V60C108 92 86 114 58 122C30 114 8 92 8 60V26L58 6Z" fill="url(#g1)" stroke="#6ee7b7" stroke-width="4"/>
    <path d="M40 64L53 77L78 48" stroke="#ffffff" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
    <defs><linearGradient id="g1" x1="8" y1="6" x2="108" y2="122" gradientUnits="userSpaceOnUse"><stop stop-color="#0f2942"/><stop offset="1" stop-color="#0d9488"/></linearGradient></defs>
  </svg>
  <h1>KAVACH</h1>
  <div class="tag">Pause. Verify. Protect. — A Pause Button for Household Money Decisions</div>
  <div class="cards">
    <div class="card"><h3>The 60-Second Panic</h3><p>Urgent electricity-cut, KYC-freeze, and OTP scams pressure seniors into acting before family can verify.</p></div>
    <div class="card"><h3>Built for Indian Families</h3><p>Senior-first 18px interface in English, Tamil, Hindi, Telugu, and Malayalam with one-tap font &amp; voice controls.</p></div>
    <div class="card"><h3>Honest Safety Guardrails</h3><p>Deterministic rules decide first, optional LLM only raises risk, and zero banned reassurance wording is allowed.</p></div>
  </div>
</body></html>"""
                page.set_content(intro_html)
                _sleep_until(t0, dur)

            # PART 2 (0:40-1:30): Understanding the Application (Layout B PiP -> Layout A Full-Screen)
            def run_part2(page: Page, t0: float, dur: float) -> None:
                page.goto("http://127.0.0.1:3000/en", wait_until="networkidle")
                _inject_pip_overlay(
                    page,
                    "LAYOUT B · LIVE APPLICATION TOUR",
                    "Senior-First Interface",
                    "18px readable defaults, 5 Indian locales, one-tap A-/A/A+ text sizing, and a single prominent check box.",
                )
                _sleep_until(t0, dur * 0.30)
                # Live A+ resize & reset demonstration
                inc = page.get_by_role("button", name="A+ Increase text size")
                if inc.count() > 0:
                    inc.click()
                    time.sleep(2.4)
                    page.get_by_role("button", name="A Reset text size to default").click()
                _sleep_until(t0, dur * 0.50)
                # Transition to Layout A: Full-Screen App (remove PiP pill)
                _remove_pip_overlay(page)
                page.evaluate("window.scrollTo({top: 640, behavior: 'smooth'})")
                _sleep_until(t0, dur * 0.78)
                page.evaluate("window.scrollTo({top: 1180, behavior: 'smooth'})")
                _sleep_until(t0, dur * 0.94)
                page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")

            # PART 3 (1:30-3:40): Full Application Demonstration (Layout A Full-Screen + Layout E Callout Zoom)
            def run_part3(page: Page, t0: float, dur: float) -> None:
                page.goto("http://127.0.0.1:3000/en", wait_until="networkidle")
                time.sleep(1.5)

                # Move (a): Suspicious English electricity scam -> Layout E Callout Zoom on PAUSE card
                page.fill("#senior-message-input", MOVE_A_TEXT)
                time.sleep(1.6)
                page.get_by_role("button", name="Check Message").click()
                page.locator('[data-verdict="PAUSE"]').first.wait_for(timeout=15000)
                time.sleep(1.2)
                _zoom_callout(page, '[data-result-tone="warning"]', scale=1.08)
                _sleep_until(t0, dur * 0.25)
                _reset_zoom_callout(page, '[data-result-tone="warning"]')

                # Move (b): Genuine bank OTP -> Layout E Callout Zoom on calm card
                page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
                page.get_by_role("button", name="Clear").click()
                time.sleep(0.9)
                page.fill("#senior-message-input", MOVE_B_TEXT)
                time.sleep(1.4)
                page.get_by_role("button", name="Check Message").click()
                page.locator('[data-result-tone="calm"]').first.wait_for(timeout=15000)
                time.sleep(1.0)
                _zoom_callout(page, '[data-result-tone="calm"]', scale=1.08)
                _sleep_until(t0, dur * 0.50)
                _reset_zoom_callout(page, '[data-result-tone="calm"]')

                # Move (c): Real screenshot upload of synthetic_demo_bill.png
                ss_section = page.locator('section[aria-label="Check a screenshot"]')
                ss_section.scroll_into_view_if_needed()
                time.sleep(1.2)
                page.locator('input[type="file"]').first.set_input_files(str(BILL_PATH))
                time.sleep(1.2)
                ss_section.locator('button[type="submit"], button:has-text("Check"), button:has-text("Scan")').first.click()
                ss_section.locator("[data-verdict]").first.wait_for(timeout=20000)
                time.sleep(1.0)
                _zoom_callout(page, 'section[aria-label="Check a screenshot"]', scale=1.05)
                _sleep_until(t0, dur * 0.74)
                _reset_zoom_callout(page, 'section[aria-label="Check a screenshot"]')

                # Move (d): Tamil /ta + Listen + Share with Family confirmation modal
                page.goto("http://127.0.0.1:3000/ta", wait_until="networkidle")
                time.sleep(1.2)
                page.fill("#senior-message-input", MOVE_D_TEXT)
                time.sleep(1.2)
                page.get_by_role("button", name="செய்தியைச் சரிபார்க்கவும்").click()
                page.locator('[data-verdict="PAUSE"]').first.wait_for(timeout=15000)
                time.sleep(1.2)
                listen_btn = page.locator('button[aria-label*="Listen"], button:has-text("கேளுங்கள்")').first
                if listen_btn.count() > 0:
                    listen_btn.click()
                    time.sleep(1.8)
                page.get_by_role("button", name="குடும்பத்துடன் பகிரவும்").click()
                page.locator('div[role="region"]').first.wait_for(timeout=5000)
                time.sleep(0.8)
                _zoom_callout(page, 'div[role="region"]', scale=1.07)

            # Capture a clean live screenshot of /en/check for Part 4 Split-Screen Layout C
            chk_snap = work_dir / "check_workspace_live.png"
            tmp_p = browser.new_page(viewport={"width": 1280, "height": 900})
            tmp_p.goto("http://127.0.0.1:3000/en/check", wait_until="networkidle")
            time.sleep(0.6)
            tmp_p.screenshot(path=str(chk_snap), full_page=False)
            tmp_p.close()
            import base64
            chk_b64 = base64.b64encode(chk_snap.read_bytes()).decode("ascii")

            # PART 4 (3:40-5:15): Layout D Full-Screen Animated Architecture -> Layout C Split-Screen
            def run_part4(page: Page, t0: float, dur: float) -> None:
                arch_html = """<!doctype html>
<html><head><meta charset="utf-8"/><style>
  @keyframes nodePulse { 0%,100% { border-color:rgba(148,163,184,0.3); box-shadow:none; } 50% { border-color:#38bdf8; box-shadow:0 0 28px rgba(56,189,248,0.35); } }
  @keyframes flowArrow { 0% { opacity:0.35; transform:translateX(-4px); } 50% { opacity:1; transform:translateX(4px); } 100% { opacity:0.35; transform:translateX(-4px); } }
  body { margin:0; width:1920px; height:1080px; background:linear-gradient(135deg,#071120 0%,#0f233f 100%); color:#f8fafc; font-family:'Segoe UI',system-ui,sans-serif; padding:56px 72px; box-sizing:border-box; }
  .kicker { color:#7dd3fc; font-size:17px; font-weight:700; letter-spacing:0.12em; margin-bottom:10px; }
  h1 { margin:0 0 10px 0; font-size:48px; }
  .sub { color:#cbd5e1; font-size:22px; margin:0 0 38px 0; }
  .truth { background:rgba(180,83,9,0.22); border:2px solid #f59e0b; border-radius:14px; padding:16px 24px; font-size:20px; color:#fef3c7; margin-bottom:36px; }
  .flow { display:flex; align-items:center; justify-content:space-between; gap:14px; margin-bottom:38px; }
  .node { flex:1; background:#0f172a; border:2px solid rgba(148,163,184,0.3); border-radius:18px; padding:24px 20px; min-height:210px; animation:nodePulse 5s ease-in-out infinite; }
  .n1 { animation-delay:0s; } .n2 { animation-delay:1s; } .n3 { animation-delay:2s; } .n4 { animation-delay:3s; border-style:dashed; background:#10223b; } .n5 { animation-delay:4s; }
  .num { font-size:13px; font-weight:700; color:#38bdf8; letter-spacing:0.08em; margin-bottom:8px; }
  .node h3 { margin:0 0 10px 0; font-size:22px; color:#fff; }
  .node p { margin:0; font-size:16px; color:#cbd5e1; line-height:1.45; }
  .arrow { font-size:32px; color:#38bdf8; animation:flowArrow 2.2s ease-in-out infinite; }
  .guardrails { display:grid; grid-template-columns:repeat(4,1fr); gap:20px; }
  .g { background:rgba(15,23,42,0.85); border:1px solid rgba(56,189,248,0.28); border-radius:16px; padding:20px 22px; }
  .g strong { display:block; font-size:19px; color:#6ee7b7; margin-bottom:6px; }
  .g span { font-size:15.5px; color:#cbd5e1; line-height:1.45; }
</style></head><body>
  <div class="kicker">LAYOUT D · FULL-SCREEN ARCHITECTURE</div>
  <h1>Hybrid Architecture: Rules Decide First, LLM Is Bounded</h1>
  <p class="sub">Deterministic verification runs on every message; optional LLM reasoning is gated, raise-risk-only, and grounded.</p>
  <div class="truth"><strong>Technical Truth:</strong> Default configuration sets <code>KAVACH_LLM_PROVIDER=fake</code> and makes <strong>zero LLM calls</strong>. When explicitly enabled (Ollama / OpenAI-compatible), the LLM runs strictly after the rule engine.</div>
  <div class="flow">
    <div class="node n1"><div class="num">STAGE 1</div><h3>Normalizer</h3><p>Obfuscation cleanup, script-mismatch check, entity extraction (UPI, links, OTP patterns).<br/><code>extract/entities.py</code></p></div>
    <div class="arrow">➜</div>
    <div class="node n2"><div class="num">STAGE 2</div><h3>17 Scam Rules</h3><p>Parallel deterministic rules &amp; official-biller checks in &lt;5 ms.<br/><code>rules/scam_rules.yaml</code></p></div>
    <div class="arrow">➜</div>
    <div class="node n3"><div class="num">STAGE 3</div><h3>Verdict Engine</h3><p>Pure rules decide STOP, PAUSE, CHECK, or NO_MONEY_OR_DATA_REQUEST.<br/><code>verdict/engine.py</code></p></div>
    <div class="arrow">➜</div>
    <div class="node n4"><div class="num">STAGE 4 · OPTIONAL-OFF</div><h3>Gated LLM Layer</h3><p>Runs only when enabled &amp; only on uncertain/no-signal cases. Escalation gate is raise-risk-only.<br/><code>scam_classifier.py</code></p></div>
    <div class="arrow">➜</div>
    <div class="node n5"><div class="num">STAGE 5</div><h3>Validator &amp; Fallback</h3><p>Optional explainer + Layer-2 judge behind deterministic banned-word &amp; fallback validator.<br/><code>safety/validator.py</code></p></div>
  </div>
  <div class="guardrails">
    <div class="g"><strong>Raise-Risk Only</strong><span>LLM can escalate PAUSE→STOP or no-signal→PAUSE, never downgrade a rule verdict.</span></div>
    <div class="g"><strong>Verbatim Quotes</strong><span>Every model risk claim must match a verbatim span in the raw user message.</span></div>
    <div class="g"><strong>Zero Banned Words</strong><span>Deterministic validator blocks reassurance words across all 5 languages.</span></div>
    <div class="g"><strong>Graceful Fallback</strong><span>Timeouts, HTTP errors, or malformed JSON preserve the rule verdict cleanly.</span></div>
  </div>
</body></html>"""
                page.set_content(arch_html)
                _sleep_until(t0, dur * 0.56)

                # Transition to Layout C: Split-Screen (Left: live /en/check app, Right: Synthetic Dev Ablation)
                split_html = f"""<!doctype html>
<html><head><meta charset="utf-8"/><style>
  body {{ margin:0; width:1920px; height:1080px; background:#0b172a; color:#f8fafc; font-family:'Segoe UI',system-ui,sans-serif; padding:48px 60px; box-sizing:border-box; }}
  .kicker {{ color:#7dd3fc; font-size:16px; font-weight:700; letter-spacing:0.12em; margin-bottom:8px; }}
  h1 {{ margin:0 0 26px 0; font-size:40px; }}
  .grid {{ display:grid; grid-template-columns:1.05fr 0.95fr; gap:36px; height:810px; }}
  .panel {{ background:#0f172a; border:1px solid rgba(148,163,184,0.28); border-radius:20px; padding:24px; display:flex; flex-direction:column; }}
  .panel h2 {{ margin:0 0 14px 0; font-size:22px; color:#7dd3fc; }}
  img {{ width:100%; height:690px; object-fit:cover; object-position:top; border-radius:12px; border:1px solid #334155; }}
  .warn {{ background:rgba(180,83,9,0.25); border:1px solid #f59e0b; border-radius:10px; padding:12px 16px; font-size:15px; color:#fef3c7; margin-bottom:18px; }}
  table {{ width:100%; border-collapse:collapse; font-size:17px; margin-bottom:20px; }}
  th, td {{ padding:14px 12px; border-bottom:1px solid #1e293b; text-align:left; }}
  th {{ color:#7dd3fc; background:#16243b; }}
  .hi {{ background:rgba(14,116,144,0.25); }}
  .note {{ font-size:16px; color:#cbd5e1; line-height:1.55; background:#16243b; padding:18px; border-radius:14px; }}
</style></head><body>
  <div class="kicker">LAYOUT C · SPLIT-SCREEN EVIDENCE</div>
  <h1>Opt-In LLM Workspace &amp; Measured Synthetic Ablation</h1>
  <div class="grid">
    <div class="panel">
      <h2>Live /en/check Workspace (fake vs ollama selector)</h2>
      <img src="data:image/png;base64,{chk_b64}" alt="Live Kavach /en/check workspace" />
    </div>
    <div class="panel">
      <h2>3-Way Ablation (docs/ADVANCED_LLM_INTELLIGENCE_REPORT.md)</h2>
      <div class="warn"><strong>LABEL: SYNTHETIC DEV DATA</strong> (10-case heldout_v2 slice, CPU i5-1334U) — NOT real-world accuracy.</div>
      <table>
        <thead><tr><th>Configuration</th><th>Latency</th><th>Recall</th><th>Benign FPR</th></tr></thead>
        <tbody>
          <tr><td><strong>A. Deterministic Only</strong><br/><span style="font-size:14px;color:#94a3b8;">17 rules, no LLM</span></td><td>&lt; 5 ms</td><td>83.3% (5/6)</td><td>0.0% (0/4)</td></tr>
          <tr><td><strong>B. LLM Only (qwen2.5:3b)</strong><br/><span style="font-size:14px;color:#94a3b8;">80% valid JSON · 20% fallback</span></td><td>48.5 s CPU</td><td>83.3% (5/6)</td><td>0.0% (0/4)</td></tr>
          <tr class="hi"><td><strong style="color:#6ee7b7;">C. Combined Hybrid</strong><br/><span style="font-size:14px;color:#cbd5e1;">Rules + Gated qwen2.5:3b</span></td><td>48.5 s CPU</td><td><strong style="color:#6ee7b7;">100% (6/6)</strong></td><td><strong style="color:#6ee7b7;">0.0% (0/4)</strong></td></tr>
        </tbody>
      </table>
      <div class="note">
        <strong>Why Hybrid Beats LLM-Only:</strong><br/>
        • The gated LLM caught a non-money Aadhaar callback scam that deterministic rules missed.<br/>
        • Deterministic rules covered the case where the CPU model timed out / fell back.<br/>
        • Default stays <code>fake</code> on CPU so seniors never wait 48 seconds; GPU hosting enables sub-2s hybrid inference.
      </div>
    </div>
  </div>
</body></html>"""
                page.set_content(split_html)

            # PART 5 (5:15-6:15): Layout C Split-Screen (Strengths vs Honest Limitations)
            def run_part5(page: Page, t0: float, dur: float) -> None:
                p5_html = """<!doctype html>
<html><head><meta charset="utf-8"/><style>
  body { margin:0; width:1920px; height:1080px; background:#0b172a; color:#f8fafc; font-family:'Segoe UI',system-ui,sans-serif; padding:56px 72px; box-sizing:border-box; }
  .kicker { color:#7dd3fc; font-size:17px; font-weight:700; letter-spacing:0.12em; margin-bottom:10px; }
  h1 { margin:0 0 34px 0; font-size:46px; }
  .grid { display:grid; grid-template-columns:1fr 1fr; gap:40px; }
  .col { background:#0f172a; border-radius:22px; padding:32px 34px; border:1px solid rgba(148,163,184,0.25); }
  .col.good { border-top:6px solid #10b981; }
  .col.lim { border-top:6px solid #f59e0b; }
  h2 { margin:0 0 22px 0; font-size:28px; }
  .good h2 { color:#6ee7b7; } .lim h2 { color:#fbbf24; }
  ul { margin:0; padding-left:24px; font-size:20px; line-height:1.65; color:#e2e8f0; }
  li { margin-bottom:14px; }
</style></head><body>
  <div class="kicker">LAYOUT C · ENGINEERING REALITY CHECK</div>
  <h1>Verified Strengths &amp; Honest Current Limitations</h1>
  <div class="grid">
    <div class="col good">
      <h2>Verified Engineering Strengths</h2>
      <ul>
        <li><strong>5-Language Parity:</strong> English, Tamil, Hindi, Telugu, and Malayalam UI &amp; privacy notice with strict key-parity tests.</li>
        <li><strong>Rule-First Safety:</strong> 17 deterministic rules + raise-risk-only LLM gate + zero banned reassurance wording across all 5 locales.</li>
        <li><strong>Privacy &amp; Retention:</strong> Automatic 24-hour expiry on alert <code>private_content</code> and authenticated at-rest encryption (<code>enc:v1</code>) on guardian phone numbers.</li>
        <li><strong>Automated Verification:</strong> 231 backend pytest + 71 frontend Vitest + 10/10 <code>jest-axe</code> accessibility passes + 18 mobile Lighthouse runs (A11y 100).</li>
      </ul>
    </div>
    <div class="col lim">
      <h2>Honest Current Limitations</h2>
      <ul>
        <li><strong>No Real-World Accuracy Claim:</strong> All evaluations use synthetic dev data; both internal holdout splits overlap with tuned scenarios (contaminated).</li>
        <li><strong>Voice-Note ASR Not Built:</strong> Audio tab is honestly disabled (<code>ASR_PROVIDER=fake</code> / planned).</li>
        <li><strong>External Integrations Pending:</strong> Live Meta WhatsApp Cloud API, SMS OTP gateways, and Linux Postgres/Redis/Tesseract integration tests are mock-verified locally.</li>
        <li><strong>Machine-Drafted Indian Locales:</strong> Tamil, Hindi, Telugu, and Malayalam copy awaits native-speaker review and supervised senior usability sessions.</li>
      </ul>
    </div>
  </div>
</body></html>"""
                page.set_content(p5_html)
                _sleep_until(t0, dur)

            # PART 6 (6:15-7:00): Layout B live 1930 Emergency Card -> Full-Screen Cinematic Closing
            def run_part6(page: Page, t0: float, dur: float) -> None:
                page.goto("http://127.0.0.1:3000/en", wait_until="networkidle")
                page.locator('section[aria-label="Emergency Cybercrime Help"]').scroll_into_view_if_needed()
                _inject_pip_overlay(
                    page,
                    "VERIFIED OFFICIAL CHANNELS",
                    "Helpline 1930 & cybercrime.gov.in",
                    "Verified directly from https://i4c.mha.gov.in/ (MHA / I4C). A freeze is not guaranteed, but fast reporting helps.",
                )
                _sleep_until(t0, dur * 0.48)

                outro_html = """<!doctype html>
<html><head><meta charset="utf-8"/><style>
  @keyframes fadeUp { from { opacity:0; transform:translateY(24px); } to { opacity:1; transform:translateY(0); } }
  body { margin:0; width:1920px; height:1080px; background:radial-gradient(circle at 50% 35%, #163256 0%, #0b172a 60%, #050b14 100%); color:#f8fafc; font-family:'Segoe UI',system-ui,sans-serif; display:flex; flex-direction:column; justify-content:center; align-items:center; text-align:center; }
  .shield { animation:fadeUp 0.9s ease both; margin-bottom:26px; }
  h1 { animation:fadeUp 0.9s ease 0.2s both; font-size:88px; font-weight:800; letter-spacing:0.08em; margin:0; background:linear-gradient(90deg,#ffffff,#7dd3fc,#6ee7b7); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
  .tag { animation:fadeUp 0.9s ease 0.4s both; font-size:36px; font-weight:600; color:#e2e8f0; margin:14px 0 36px 0; }
  .road { animation:fadeUp 0.9s ease 0.6s both; display:flex; gap:24px; margin-bottom:44px; }
  .pill { background:rgba(15,23,42,0.8); border:1px solid rgba(56,189,248,0.35); border-radius:14px; padding:16px 24px; font-size:18px; color:#cbd5e1; }
  .pill strong { color:#7dd3fc; display:block; margin-bottom:4px; }
  .badge { animation:fadeUp 0.9s ease 0.8s both; padding:12px 28px; border-radius:999px; background:rgba(16,185,129,0.16); border:1px solid rgba(16,185,129,0.5); color:#6ee7b7; font-size:20px; font-weight:700; letter-spacing:0.12em; }
</style></head><body>
  <svg class="shield" width="110" height="122" viewBox="0 0 116 128" fill="none">
    <path d="M58 6L108 26V60C108 92 86 114 58 122C30 114 8 92 8 60V26L58 6Z" fill="url(#g2)" stroke="#6ee7b7" stroke-width="4"/>
    <path d="M40 64L53 77L78 48" stroke="#ffffff" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
    <defs><linearGradient id="g2" x1="8" y1="6" x2="108" y2="122" gradientUnits="userSpaceOnUse"><stop stop-color="#0f2942"/><stop offset="1" stop-color="#0d9488"/></linearGradient></defs>
  </svg>
  <h1>KAVACH</h1>
  <div class="tag">Pause. Verify. Protect.</div>
  <div class="road">
    <div class="pill"><strong>Next 1: Human-Blind Eval</strong>200+ consented, redacted messages</div>
    <div class="pill"><strong>Next 2: Native Review</strong>Tamil · Hindi · Telugu · Malayalam</div>
    <div class="pill"><strong>Next 3: Senior Usability</strong>5–10 supervised Android sessions</div>
  </div>
  <div class="badge">UNLEASHLLM HACKATHON · THANK YOU</div>
</body></html>"""
                page.set_content(outro_html)

            runners = [run_part1, run_part2, run_part3, run_part4, run_part5, run_part6]
            for idx, (runner, (mp3_path, dur, _cues)) in enumerate(zip(runners, part_audio, strict=True), start=1):
                print(f"  Recording Part {idx}/6 ({dur:.1f}s) at 1920x1080...")
                raw_webm = _record_part(browser, work_dir, idx, dur + 0.5, runner)
                seg_mp4 = work_dir / f"seg{idx}.mp4"
                fade_out_st = max(0.5, dur - 0.45)
                vf = f"scale=1920:1080:flags=lanczos,fps=25,fade=t=in:st=0:d=0.4,fade=t=out:st={fade_out_st:.2f}:d=0.45"
                subprocess.run(
                    [
                        FFMPEG,
                        "-y",
                        "-i",
                        str(raw_webm),
                        "-i",
                        str(mp3_path),
                        "-vf",
                        vf,
                        "-c:v",
                        "libx264",
                        "-preset",
                        "veryfast",
                        "-crf",
                        "21",
                        "-pix_fmt",
                        "yuv420p",
                        "-c:a",
                        "aac",
                        "-b:a",
                        "160k",
                        "-ar",
                        "44100",
                        "-ac",
                        "2",
                        "-t",
                        f"{dur:.3f}",
                        str(seg_mp4),
                    ],
                    check=True,
                    capture_output=True,
                )
                muxed_parts.append(seg_mp4)

            browser.close()

        # 4. Concat all 6 parts, mix ambient music bed (-24 dB), and burn synchronized subtitles
        print("4/4 Concatenating, mixing ambient music bed & burning synchronized English subtitles...")
        concat_txt = work_dir / "concat.txt"
        concat_txt.write_text("\n".join(f"file '{p.as_posix()}'" for p in muxed_parts) + "\n", encoding="utf-8")
        joined_mp4 = work_dir / "joined.mp4"
        subprocess.run(
            [FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(joined_mp4)],
            check=True,
            capture_output=True,
        )

        # Escape Windows path for ffmpeg subtitles filter (e.g. D\:/kavach/demo_assets/...)
        srt_escaped = OUT_SRT.as_posix().replace(":", r"\:")
        sub_style = (
            "FontName=Segoe UI,FontSize=18,PrimaryColour=&H00FFFFFF,"
            "BackColour=&H990B172A,BorderStyle=4,Outline=0,Shadow=0,MarginV=24,Alignment=2"
        )
        subprocess.run(
            [
                FFMPEG,
                "-y",
                "-i",
                str(joined_mp4),
                "-i",
                str(music_wav),
                "-filter_complex",
                f"[0:v]subtitles='{srt_escaped}':force_style='{sub_style}'[v];"
                f"[1:a]volume=0.06[bg];[0:a][bg]amix=inputs=2:duration=first:dropout_transition=2[a]",
                "-map",
                "[v]",
                "-map",
                "[a]",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "20",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                "44100",
                "-ac",
                "2",
                "-movflags",
                "+faststart",
                str(OUT_MP4),
            ],
            check=True,
            capture_output=True,
        )

    final_dur = _probe_duration(OUT_MP4)
    print(
        json.dumps(
            {
                "output_mp4": str(OUT_MP4),
                "output_srt": str(OUT_SRT),
                "resolution": "1920x1080",
                "size_mb": round(OUT_MP4.stat().st_size / (1024 * 1024), 2),
                "duration_seconds": round(final_dur, 2),
                "duration_mm_ss": f"{int(final_dur // 60)}m {int(final_dur % 60):02d}s",
                "part_durations": [round(d, 2) for _, d, _ in part_audio],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
