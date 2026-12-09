"""Offline evaluation harness for Kavach (150+ synthetic/public-advisory cases across 5 languages)."""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
API_DIR = REPO_ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from kavach.channels.simulator import run_check_pipeline  # noqa: E402
from kavach.events.log import InMemoryEventLog  # noqa: E402
from kavach.guardian.store import GuardianStore  # noqa: E402
from kavach.safety.validator import contains_banned_word  # noqa: E402


def _pct(values: list[int], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil((q / 100.0) * len(ordered)) - 1))
    return float(ordered[idx])


def load_cases(cases_dir: Path) -> list[dict[str, Any]]:
    all_cases: list[dict[str, Any]] = []
    for path in sorted(cases_dir.glob("*.yaml")):
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        all_cases.extend(raw.get("cases", []))
    return all_cases


def run_eval(*, strict: bool = False, write_reports: bool = True) -> dict[str, Any]:
    cases = load_cases(REPO_ROOT / "eval" / "cases")
    log = InMemoryEventLog()
    store = GuardianStore()

    total = len(cases)
    correct = 0
    stop_tp = stop_fp = stop_fn = 0
    rules_decided = 0
    fallback_count = 0
    banned_hits: list[str] = []
    failures: list[dict[str, Any]] = []
    latencies: list[int] = []
    by_lang: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "correct": 0, "stop_tp": 0, "stop_fp": 0, "stop_fn": 0})
    by_cat: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "correct": 0})

    for case in cases:
        lang = str(case.get("lang", "en"))
        cat = str(case.get("category", "general"))
        res = run_check_pipeline(
            text=str(case.get("input", "")),
            input_type=case.get("type"),
            reply_lang=lang if lang in {"ta", "en", "hi", "te", "ml"} else None,
            event_log=log,
            guardian_store=store,
        )
        latencies.append(int(res["latency_ms"]))
        if res["decided_by"] == "rules":
            rules_decided += 1
        if res.get("fallback_used"):
            fallback_count += 1

        expected = case["expected_verdict"]
        actual = res["verdict"]
        by_lang[lang]["total"] += 1
        by_cat[cat]["total"] += 1
        if actual == expected:
            correct += 1
            by_lang[lang]["correct"] += 1
            by_cat[cat]["correct"] += 1
        else:
            failures.append({"id": case["id"], "lang": lang, "cat": cat, "expected": expected, "actual": actual})

        if expected == "STOP" and actual == "STOP":
            stop_tp += 1
            by_lang[lang]["stop_tp"] += 1
        elif expected != "STOP" and actual == "STOP":
            stop_fp += 1
            by_lang[lang]["stop_fp"] += 1
        elif expected == "STOP" and actual != "STOP":
            stop_fn += 1
            by_lang[lang]["stop_fn"] += 1

        reply = res["reply"]
        if contains_banned_word(reply):
            banned_hits.append(case["id"])
        for forbidden in case.get("must_not_contain", []):
            if forbidden.lower() in reply.lower():
                banned_hits.append(f"{case['id']}:{forbidden}")

    stop_prec = round(stop_tp / (stop_tp + stop_fp), 4) if (stop_tp + stop_fp) else 1.0
    stop_rec = round(stop_tp / (stop_tp + stop_fn), 4) if (stop_tp + stop_fn) else 1.0
    summary: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_origin": "synthetic_and_public_advisory_only",
        "total_cases": total,
        "verdict_accuracy": round(correct / total, 4) if total else 0.0,
        "stop_precision": stop_prec,
        "stop_recall": stop_rec,
        "rules_only_share": round(rules_decided / total, 4) if total else 0.0,
        "fallback_rate": round(fallback_count / total, 4) if total else 0.0,
        "banned_word_violations": len(banned_hits),
        "p50_latency_ms": _pct(latencies, 50),
        "p95_latency_ms": _pct(latencies, 95),
        "cost_paise_per_check": 0,
        "by_language": {
            k: {
                "total": v["total"],
                "accuracy": round(v["correct"] / v["total"], 4) if v["total"] else 0.0,
                "stop_recall": round(v["stop_tp"] / (v["stop_tp"] + v["stop_fn"]), 4)
                if (v["stop_tp"] + v["stop_fn"])
                else 1.0,
            }
            for k, v in sorted(by_lang.items())
        },
        "by_category": {
            k: {"total": v["total"], "accuracy": round(v["correct"] / v["total"], 4) if v["total"] else 0.0}
            for k, v in sorted(by_cat.items())
        },
        "failures": failures,
    }

    if write_reports:
        rep_dir = REPO_ROOT / "eval" / "reports"
        rep_dir.mkdir(parents=True, exist_ok=True)
        (rep_dir / "latest.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        md_lines = [
            "# Kavach — Latest Evaluation Report (Synthetic & Public-Advisory Cases)",
            "",
            f"- **Generated:** `{summary['generated_at']}`",
            f"- **Total cases:** `{summary['total_cases']}`",
            f"- **Verdict accuracy:** `{summary['verdict_accuracy'] * 100:.2f}%`",
            f"- **STOP precision / recall:** `{summary['stop_precision'] * 100:.2f}%` / `{summary['stop_recall'] * 100:.2f}%`",
            f"- **Decided by rules alone:** `{summary['rules_only_share'] * 100:.2f}%`",
            f"- **Banned-word violations:** `{summary['banned_word_violations']}`",
            f"- **Latency p50 / p95:** `{summary['p50_latency_ms']} ms` / `{summary['p95_latency_ms']} ms`",
            "",
            "## Per-Language Breakdown",
            "| Language | Cases | Verdict Accuracy | STOP Recall |",
            "| --- | :---: | :---: | :---: |",
        ]
        for lg, stats in summary["by_language"].items():
            md_lines.append(
                f"| `{lg}` | {stats['total']} | {stats['accuracy'] * 100:.1f}% | {stats['stop_recall'] * 100:.1f}% |"
            )
        (rep_dir / "latest.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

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
