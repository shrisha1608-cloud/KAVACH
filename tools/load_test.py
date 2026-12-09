"""Realistic concurrent load test for Kavach FastAPI pipeline (5-language mixed workload)."""

from __future__ import annotations

import json
import math
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
API_DIR = REPO_ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from kavach.channels.simulator import run_check_pipeline  # noqa: E402
from kavach.events.log import InMemoryEventLog  # noqa: E402
from kavach.guardian.store import GuardianStore  # noqa: E402
from kavach.observability.metrics import DEFAULT_METRICS  # noqa: E402

WORKLOAD: list[dict[str, str]] = [
    {"lang": "en", "text": "SEBI-registered advisor, 3% daily returns, pay ₹25000 to trade.profit@okaxis"},
    {"lang": "ta", "text": "சிபிஐ அதிகாரி: டிஜிட்டல் அரெஸ்ட் வாரண்ட் உள்ளது, ₹50000 உடனே அனுப்பவும்."},
    {"lang": "hi", "text": "आपका केवाईसी समाप्त हो गया है, खाता बंद हो जाएगा, तुरंत क्लिक करें https://sbi-kyc-help.xyz"},
    {"lang": "te", "text": "₹2500 డబ్బు పొందడానికి QR స్కాన్ చేయండి వెంటనే."},
    {"lang": "ml", "text": "ജോലി രജിസ്ട്രേഷൻ ഫീസ് ₹3000 ഉടൻ അയയ്ക്കുക job@okhdfcbank"},
    {"lang": "en", "text": "Dinner is at 8 PM at Amma's house on Sunday."},
    {"lang": "en", "text": "Please send ₹2000 for society maintenance bill to society.treasurer@oksbi"},
    {"lang": "en", "text": "Customer care refund helpline: share your OTP to reverse ₹12000 immediately."},
]


def _pct(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil((q / 100.0) * len(ordered)) - 1))
    return round(float(ordered[idx]), 2)


def run_load_test(total_requests: int = 200, workers: int = 8) -> dict[str, Any]:
    DEFAULT_METRICS.reset()
    elog = InMemoryEventLog()
    gstore = GuardianStore()

    def _one(idx: int) -> tuple[bool, float, str]:
        sample = WORKLOAD[idx % len(WORKLOAD)]
        t0 = time.perf_counter()
        try:
            res = run_check_pipeline(
                text=sample["text"],
                reply_lang=sample["lang"],
                sender_phone=f"+9190000{idx % 50:05d}",
                event_log=elog,
                guardian_store=gstore,
            )
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return True, elapsed_ms, str(res["verdict"])
        except Exception:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return False, elapsed_ms, "ERROR"

    t_start = time.perf_counter()
    latencies: list[float] = []
    errors = 0
    verdict_counts: dict[str, int] = {}

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for ok, ms, verdict in pool.map(_one, range(total_requests)):
            latencies.append(ms)
            if not ok:
                errors += 1
            verdict_counts[verdict] = verdict_counts.get(verdict, 0) + 1

    wall_s = time.perf_counter() - t_start
    result: dict[str, Any] = {
        "total_requests": total_requests,
        "concurrency": workers,
        "wall_time_seconds": round(wall_s, 3),
        "throughput_req_per_sec": round(total_requests / wall_s, 2) if wall_s > 0 else 0.0,
        "error_count": errors,
        "error_rate": round(errors / total_requests, 4) if total_requests else 0.0,
        "p50_ms": _pct(latencies, 50),
        "p95_ms": _pct(latencies, 95),
        "p99_ms": _pct(latencies, 99),
        "max_ms": round(max(latencies), 2) if latencies else 0.0,
        "verdict_distribution": verdict_counts,
        "operational_telemetry": DEFAULT_METRICS.snapshot(),
    }
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    run_load_test()
