"""Offline evaluation harness for Kavach (synthetic & public-advisory cases only)."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
API_DIR = REPO_ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from kavach.channels.simulator import run_check_pipeline  # noqa: E402
from kavach.events.log import InMemoryEventLog  # noqa: E402
from kavach.safety.validator import contains_banned_word  # noqa: E402


def _p95(values: list[int]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, math.ceil(0.95 * len(ordered)) - 1)
    return float(ordered[idx])


def load_cases(cases_dir: Path) -> list[dict[str, Any]]:
    all_cases: list[dict[str, Any]] = []
    for path in sorted(cases_dir.glob("*.yaml")):
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        all_cases.extend(raw.get("cases", []))
    return all_cases


def run_eval(*, strict: bool = False) -> dict[str, Any]:
    cases = load_cases(REPO_ROOT / "eval" / "cases")
    log = InMemoryEventLog()

    total = len(cases)
    correct = 0
    stop_tp = stop_fp = stop_fn = 0
    rules_decided = 0
    banned_hits: list[str] = []
    failures: list[dict[str, Any]] = []
    latencies: list[int] = []

    for case in cases:
        res = run_check_pipeline(
            text=str(case.get("input", "")),
            input_type=case.get("type"),
            event_log=log,
        )
        latencies.append(int(res["latency_ms"]))
        if res["decided_by"] == "rules":
            rules_decided += 1

        expected = case["expected_verdict"]
        actual = res["verdict"]
        if actual == expected:
            correct += 1
        else:
            failures.append({"id": case["id"], "expected": expected, "actual": actual})

        if expected == "STOP" and actual == "STOP":
            stop_tp += 1
        elif expected != "STOP" and actual == "STOP":
            stop_fp += 1
        elif expected == "STOP" and actual != "STOP":
            stop_fn += 1

        reply = res["reply"]
        if contains_banned_word(reply):
            banned_hits.append(case["id"])
        for forbidden in case.get("must_not_contain", []):
            if forbidden.lower() in reply.lower():
                banned_hits.append(f"{case['id']}:{forbidden}")

    stop_prec = round(stop_tp / (stop_tp + stop_fp), 4) if (stop_tp + stop_fp) else 1.0
    stop_rec = round(stop_tp / (stop_tp + stop_fn), 4) if (stop_tp + stop_fn) else 1.0
    summary = {
        "total_cases": total,
        "verdict_accuracy": round(correct / total, 4) if total else 0.0,
        "stop_precision": stop_prec,
        "stop_recall": stop_rec,
        "rules_only_share": round(rules_decided / total, 4) if total else 0.0,
        "banned_word_violations": len(banned_hits),
        "p95_latency_ms": _p95(latencies),
        "cost_paise_per_check": 0,
        "failures": failures,
    }
    print(json.dumps(summary, indent=2))

    if strict and (banned_hits or failures or stop_rec < 1.0):
        sys.exit(1)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if args.demo:
        res = run_check_pipeline(
            text="SEBI-registered advisor, 3% daily returns, pay to trade.profit@okaxis",
            reply_lang="ta",
        )
        print(res["reply"])
        return
    run_eval(strict=args.strict)


if __name__ == "__main__":
    main()
