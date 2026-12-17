"""KAVACH 3.0 Performance & Latency Benchmark (rules pipeline, conversation analysis, OCR, FastAPI endpoint)."""

from __future__ import annotations

import io
import json
import os
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))
os.environ.setdefault("KAVACH_ENV", "development")

from kavach import main as main_mod  # noqa: E402
from kavach.channels.simulator import run_check_pipeline  # noqa: E402
from kavach.events.log import InMemoryEventLog  # noqa: E402
from kavach.extract.conversation import ConversationTurn, analyze_conversation  # noqa: E402
from kavach.guardian.store import GuardianStore  # noqa: E402
from kavach.intake.ocr import read_image_text  # noqa: E402


def _pct(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    return round(s[min(len(s) - 1, int(q * (len(s) - 1)))], 2)


def run_benchmark() -> dict[str, Any]:
    samples = [
        "SEBI advisor 3% daily returns pay Rs 20000 to scam@okaxis",
        "आपका SBI खाता बंद हो जाएगा, KYC अपडेट करें https://sbi-kyc.xyz",
        "உங்கள் போனுக்கு வந்த 6 இலக்க கோடு சொல்லுங்க.",
        "News update: RBI and SEBI issued an awareness circular warning citizens about digital arrest scams.",
        "Good morning Amma, doctor appointment is confirmed for Thursday 10 AM.",
    ]

    tracemalloc.start()
    # 1. Rules-only pipeline (100 runs)
    pipe_ms: list[float] = []
    t_batch = time.perf_counter()
    for i in range(100):
        t0 = time.perf_counter()
        run_check_pipeline(
            text=samples[i % len(samples)],
            reply_lang="en",
            llm_provider="fake",
            guardian_store=GuardianStore(),
            event_log=InMemoryEventLog(),
        )
        pipe_ms.append((time.perf_counter() - t0) * 1000)
    batch_s = max(1e-6, time.perf_counter() - t_batch)
    throughput = round(100.0 / batch_s, 1)

    # 2. Multi-turn conversation analysis (30 runs)
    turns = [
        ConversationTurn("contact", "Hello, I am calling from SEBI compliance desk."),
        ConversationTurn("contact", "Your account faces urgent suspension, keep this confidential."),
        ConversationTurn("contact", "Pay Rs 15000 to verify@okaxis immediately."),
    ]
    conv_ms: list[float] = []
    for _ in range(30):
        t0 = time.perf_counter()
        analyze_conversation(turns, reply_lang="en")
        conv_ms.append((time.perf_counter() - t0) * 1000)

    # 3. Real PNG OCR processing time (3 runs)
    img = Image.new("RGB", (1000, 150), "white")
    ImageDraw.Draw(img).text((20, 50), "SEBI 3% daily returns fast@okaxis", fill="black", font=ImageFont.load_default(size=32))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()
    ocr_ms: list[float] = []
    ocr_provider = ""
    for _ in range(3):
        t0 = time.perf_counter()
        o = read_image_text(png_bytes)
        ocr_ms.append((time.perf_counter() - t0) * 1000)
        ocr_provider = o.provider

    # 4. FastAPI /sim/message HTTP response time (20 runs)
    main_mod.reset_rate_limiter()
    client = TestClient(main_mod.app)
    api_ms: list[float] = []
    for i in range(20):
        t0 = time.perf_counter()
        r = client.post("/sim/message", json={"text": samples[i % len(samples)], "reply_lang": "en"})
        assert r.status_code == 200
        api_ms.append((time.perf_counter() - t0) * 1000)

    current_mem, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    report: dict[str, Any] = {
        "rules_pipeline_100_runs": {
            "p50_ms": _pct(pipe_ms, 0.50),
            "p95_ms": _pct(pipe_ms, 0.95),
            "throughput_checks_per_sec": throughput,
        },
        "conversation_analysis_30_runs": {
            "p50_ms": _pct(conv_ms, 0.50),
            "p95_ms": _pct(conv_ms, 0.95),
        },
        "real_png_ocr_3_runs": {
            "provider": ocr_provider,
            "p50_ms": _pct(ocr_ms, 0.50),
            "p95_ms": _pct(ocr_ms, 0.95),
        },
        "fastapi_sim_message_20_runs": {
            "p50_ms": _pct(api_ms, 0.50),
            "p95_ms": _pct(api_ms, 0.95),
        },
        "llm_gated_cpu_reference": {
            "source": "eval/reports/three_way_heldout_v2.json",
            "model": "ollama:qwen2.5:3b (CPU)",
            "p95_ms": 24077,
            "default_enabled": False,
        },
        "tracemalloc_peak_mb": round(peak_mem / (1024 * 1024), 2),
        "tracemalloc_current_mb": round(current_mem / (1024 * 1024), 2),
    }
    out_path = REPO_ROOT / "eval" / "reports" / "perf_benchmark.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
