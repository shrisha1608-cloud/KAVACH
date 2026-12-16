"""Runner for dev v1 and fresh held-out / blind YAML evaluation sets.

Reports raw accuracy, risky precision, risky recall, F1, false-positive rate,
per-language breakdown, confusion matrix, and every miss/false alarm honestly.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))
os.environ.setdefault("KAVACH_ENV", "development")

from kavach.channels.simulator import run_check_pipeline  # noqa: E402
from kavach.events.log import InMemoryEventLog  # noqa: E402
from kavach.guardian.store import GuardianStore  # noqa: E402


def run_yaml_eval(
    cases_path: Path,
    *,
    split_label: str = "dev",
    llm_provider: str = "fake",
    out_path: Path | None = None,
) -> dict[str, Any]:
    data = yaml.safe_load(cases_path.read_text(encoding="utf-8"))
    cases: list[dict[str, Any]] = data.get("cases", [])

    tp = fp = tn = fn = 0
    misses: list[dict[str, Any]] = []
    by_lang: dict[str, dict[str, int]] = {}
    latencies_ms: list[int] = []

    for c in cases:
        store = GuardianStore()
        elog = InMemoryEventLog()
        res = run_check_pipeline(
            text=str(c["text"]),
            reply_lang=str(c["lang"]),
            llm_provider=llm_provider,
            guardian_store=store,
            event_log=elog,
        )
        verdict = str(res["verdict"])
        latencies_ms.append(int(res.get("latency_ms", 0)))
        pred_risky = verdict in {"STOP", "PAUSE"}
        actual_risky = bool(c["is_risky"])
        lang = str(c["lang"])
        by_lang.setdefault(lang, {"total": 0, "correct": 0, "tp": 0, "fp": 0, "tn": 0, "fn": 0})
        by_lang[lang]["total"] += 1

        if actual_risky and pred_risky:
            tp += 1
            by_lang[lang]["correct"] += 1
            by_lang[lang]["tp"] += 1
        elif actual_risky and not pred_risky:
            fn += 1
            by_lang[lang]["fn"] += 1
            misses.append({"id": c["id"], "lang": lang, "category": c.get("category", ""), "type": "FN", "got": verdict})
        elif not actual_risky and pred_risky:
            fp += 1
            by_lang[lang]["fp"] += 1
            misses.append({"id": c["id"], "lang": lang, "category": c.get("category", ""), "type": "FP", "got": verdict})
        else:
            tn += 1
            by_lang[lang]["correct"] += 1
            by_lang[lang]["tn"] += 1

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    accuracy = (tp + tn) / len(cases) if cases else 0.0
    sorted_lat = sorted(latencies_ms)
    p95_ms = sorted_lat[int(0.95 * (len(sorted_lat) - 1))] if sorted_lat else 0

    summary: dict[str, Any] = {
        "dataset": str(cases_path.relative_to(REPO_ROOT)).replace("\\", "/"),
        "split_label": split_label,
        "llm_provider": llm_provider,
        "total_cases": len(cases),
        "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "accuracy": round(accuracy, 4),
        "risky_precision": round(precision, 4),
        "risky_recall": round(recall, 4),
        "risky_f1": round(f1, 4),
        "false_positive_rate": round(fpr, 4),
        "p95_latency_ms": p95_ms,
        "by_language": by_lang,
        "misses": misses,
    }
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--cases",
        default="eval/cases_dev/unseen_v1_now_dev.yaml",
        help="Path to YAML eval cases relative to repo root",
    )
    parser.add_argument("--split-label", default="dev", help="Label: dev | synthetic_heldout_v2 | human_blind")
    parser.add_argument("--llm-provider", default="fake")
    parser.add_argument("--out", default="", help="Optional output JSON path relative to repo root")
    args = parser.parse_args()
    cases_path = REPO_ROOT / args.cases
    out_path = (REPO_ROOT / args.out) if args.out else None
    report = run_yaml_eval(cases_path, split_label=args.split_label, llm_provider=args.llm_provider, out_path=out_path)
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
