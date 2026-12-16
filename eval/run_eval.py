"""Offline evaluation harness for Kavach (dev + heldout_synthetic splits, P/R/F1/FPR/FNR & calibration)."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys

os.environ.setdefault("KAVACH_ENV", "development")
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

_SEVERITY_ORDER = {
    "CANNOT_READ_INPUT": 0,
    "NO_MONEY_OR_DATA_REQUEST": 1,
    "PROCEED_AFTER_NAMED_CHECK": 2,
    "PAUSE": 3,
    "STOP": 4,
}


def _pct(values: list[int], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil((q / 100.0) * len(ordered)) - 1))
    return float(ordered[idx])


def _binary_metrics(tp: int, fp: int, fn: int, tn: int) -> dict[str, float]:
    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    fnr = fn / (fn + tp) if (fn + tp) else 0.0
    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "fpr": round(fpr, 4),
        "fnr": round(fnr, 4),
    }


def load_cases(cases_dir: Path) -> list[dict[str, Any]]:
    all_cases: list[dict[str, Any]] = []
    for path in sorted(cases_dir.glob("*.yaml")):
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        split = str(raw.get("split", "dev"))
        for case in raw.get("cases", []):
            item = dict(case)
            item.setdefault("split", split)
            all_cases.append(item)
    return all_cases


def run_eval(*, strict: bool = False, write_reports: bool = True) -> dict[str, Any]:
    cases = load_cases(REPO_ROOT / "eval" / "cases")
    log = InMemoryEventLog()
    store = GuardianStore()

    total = len(cases)
    correct = 0
    stop_tp = stop_fp = stop_fn = stop_tn = 0
    risk_tp = risk_fp = risk_fn = risk_tn = 0  # Actionable risk: STOP or PAUSE
    rules_decided = 0
    fallback_count = 0
    banned_hits: list[str] = []
    failures: list[dict[str, Any]] = []
    latencies: list[int] = []

    by_split: dict[str, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "correct": 0, "stop_tp": 0, "stop_fp": 0, "stop_fn": 0, "stop_tn": 0}
    )
    by_lang: dict[str, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "correct": 0, "stop_tp": 0, "stop_fp": 0, "stop_fn": 0, "stop_tn": 0}
    )
    by_cat: dict[str, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "correct": 0, "stop_tp": 0, "stop_fp": 0, "stop_fn": 0, "stop_tn": 0}
    )
    expected_dist: dict[str, int] = defaultdict(int)
    actual_dist: dict[str, int] = defaultdict(int)
    over_alert = 0
    under_alert = 0

    for case in cases:
        lang = str(case.get("lang", "en"))
        cat = str(case.get("category", "general"))
        split = str(case.get("split", "dev"))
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

        expected = str(case["expected_verdict"])
        actual = str(res["verdict"])
        expected_dist[expected] += 1
        actual_dist[actual] += 1

        if _SEVERITY_ORDER.get(actual, 0) > _SEVERITY_ORDER.get(expected, 0):
            over_alert += 1
        elif _SEVERITY_ORDER.get(actual, 0) < _SEVERITY_ORDER.get(expected, 0):
            under_alert += 1

        for bucket in (by_split[split], by_lang[lang], by_cat[cat]):
            bucket["total"] += 1
            if actual == expected:
                bucket["correct"] += 1
            if expected == "STOP" and actual == "STOP":
                bucket["stop_tp"] += 1
            elif expected != "STOP" and actual == "STOP":
                bucket["stop_fp"] += 1
            elif expected == "STOP" and actual != "STOP":
                bucket["stop_fn"] += 1
            else:
                bucket["stop_tn"] += 1

        if actual == expected:
            correct += 1
        else:
            failures.append(
                {
                    "id": case["id"],
                    "split": split,
                    "lang": lang,
                    "cat": cat,
                    "expected": expected,
                    "actual": actual,
                }
            )

        if expected == "STOP" and actual == "STOP":
            stop_tp += 1
        elif expected != "STOP" and actual == "STOP":
            stop_fp += 1
        elif expected == "STOP" and actual != "STOP":
            stop_fn += 1
        else:
            stop_tn += 1

        exp_risk = expected in {"STOP", "PAUSE"}
        act_risk = actual in {"STOP", "PAUSE"}
        if exp_risk and act_risk:
            risk_tp += 1
        elif not exp_risk and act_risk:
            risk_fp += 1
        elif exp_risk and not act_risk:
            risk_fn += 1
        else:
            risk_tn += 1

        reply = str(res["reply"])
        if contains_banned_word(reply):
            banned_hits.append(str(case["id"]))
        for forbidden in case.get("must_not_contain", []):
            if str(forbidden).lower() in reply.lower():
                banned_hits.append(f"{case['id']}:{forbidden}")

    stop_metrics = _binary_metrics(stop_tp, stop_fp, stop_fn, stop_tn)
    actionable_risk_metrics = _binary_metrics(risk_tp, risk_fp, risk_fn, risk_tn)

    def _summarize_group(group: dict[str, dict[str, int]]) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for k, v in sorted(group.items()):
            bm = _binary_metrics(v["stop_tp"], v["stop_fp"], v["stop_fn"], v["stop_tn"])
            out[k] = {
                "total": v["total"],
                "accuracy": round(v["correct"] / v["total"], 4) if v["total"] else 0.0,
                "stop_precision": bm["precision"],
                "stop_recall": bm["recall"],
                "stop_f1": bm["f1"],
                "stop_fpr": bm["fpr"],
                "stop_fnr": bm["fnr"],
            }
        return out

    dev_failures = [f for f in failures if f["split"] == "dev"]
    summary: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_origin": "synthetic_dev_and_heldout_stress_only",
        "total_cases": total,
        "verdict_accuracy": round(correct / total, 4) if total else 0.0,
        "stop_precision": stop_metrics["precision"],
        "stop_recall": stop_metrics["recall"],
        "stop_f1": stop_metrics["f1"],
        "stop_fpr": stop_metrics["fpr"],
        "stop_fnr": stop_metrics["fnr"],
        "actionable_risk_metrics": actionable_risk_metrics,
        "calibration": {
            "expected_distribution": dict(sorted(expected_dist.items())),
            "actual_distribution": dict(sorted(actual_dist.items())),
            "over_alert_count": over_alert,
            "under_alert_count": under_alert,
            "over_alert_rate": round(over_alert / total, 4) if total else 0.0,
            "under_alert_rate": round(under_alert / total, 4) if total else 0.0,
        },
        "rules_only_share": round(rules_decided / total, 4) if total else 0.0,
        "fallback_rate": round(fallback_count / total, 4) if total else 0.0,
        "banned_word_violations": len(banned_hits),
        "p50_latency_ms": _pct(latencies, 50),
        "p95_latency_ms": _pct(latencies, 95),
        "cost_paise_per_check": 0,
        "by_split": _summarize_group(by_split),
        "by_language": _summarize_group(by_lang),
        "by_category": _summarize_group(by_cat),
        "failures": failures,
    }

    if write_reports:
        rep_dir = REPO_ROOT / "eval" / "reports"
        rep_dir.mkdir(parents=True, exist_ok=True)
        (rep_dir / "latest.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        md_lines = [
            "# Kavach — Latest Evaluation Report (Synthetic Dev + Held-Out Stress Cases)",
            "",
            "> **Honesty Note:** All cases in this suite are synthetic or derived from public advisories. "
            "They do not represent real-world pilot accuracy.",
            "",
            f"- **Generated:** `{summary['generated_at']}`",
            f"- **Total cases:** `{summary['total_cases']}`",
            f"- **Overall verdict accuracy:** `{summary['verdict_accuracy'] * 100:.2f}%`",
            f"- **STOP Precision / Recall / F1:** "
            f"`{summary['stop_precision'] * 100:.2f}%` / `{summary['stop_recall'] * 100:.2f}%` / "
            f"`{summary['stop_f1'] * 100:.2f}%`",
            f"- **STOP FPR / FNR:** `{summary['stop_fpr'] * 100:.2f}%` / `{summary['stop_fnr'] * 100:.2f}%`",
            f"- **Actionable Risk (STOP+PAUSE) P / R / F1:** "
            f"`{actionable_risk_metrics['precision'] * 100:.2f}%` / "
            f"`{actionable_risk_metrics['recall'] * 100:.2f}%` / "
            f"`{actionable_risk_metrics['f1'] * 100:.2f}%`",
            f"- **Calibration (Over-alert / Under-alert):** "
            f"`{over_alert}` (`{summary['calibration']['over_alert_rate'] * 100:.2f}%`) / "
            f"`{under_alert}` (`{summary['calibration']['under_alert_rate'] * 100:.2f}%`)",
            f"- **Decided by rules alone:** `{summary['rules_only_share'] * 100:.2f}%`",
            f"- **Banned-word violations:** `{summary['banned_word_violations']}`",
            f"- **Latency p50 / p95:** `{summary['p50_latency_ms']} ms` / `{summary['p95_latency_ms']} ms`",
            "",
            "## Split Breakdown (Dev vs Held-Out Synthetic Stress)",
            "| Split | Cases | Verdict Accuracy | STOP Precision | STOP Recall | STOP F1 | STOP FNR |",
            "| --- | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
        for sp, stats in summary["by_split"].items():
            md_lines.append(
                f"| `{sp}` | {stats['total']} | {stats['accuracy'] * 100:.1f}% | "
                f"{stats['stop_precision'] * 100:.1f}% | {stats['stop_recall'] * 100:.1f}% | "
                f"{stats['stop_f1'] * 100:.1f}% | {stats['stop_fnr'] * 100:.1f}% |"
            )
        md_lines.extend(
            [
                "",
                "## Per-Language Breakdown",
                "| Language | Cases | Verdict Accuracy | STOP Precision | STOP Recall | STOP F1 |",
                "| --- | :---: | :---: | :---: | :---: | :---: |",
            ]
        )
        for lg, stats in summary["by_language"].items():
            md_lines.append(
                f"| `{lg}` | {stats['total']} | {stats['accuracy'] * 100:.1f}% | "
                f"{stats['stop_precision'] * 100:.1f}% | {stats['stop_recall'] * 100:.1f}% | "
                f"{stats['stop_f1'] * 100:.1f}% |"
            )
        if failures:
            md_lines.extend(
                [
                    "",
                    "## Honest Failure Analysis (Unmodified Expected Labels)",
                    "| Case ID | Split | Category | Expected | Actual |",
                    "| --- | --- | --- | :---: | :---: |",
                ]
            )
            for f in failures:
                md_lines.append(
                    f"| `{f['id']}` | `{f['split']}` | `{f['cat']}` | `{f['expected']}` | `{f['actual']}` |"
                )
        (rep_dir / "latest.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(json.dumps(summary, indent=2))
    if strict and (banned_hits or dev_failures):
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
