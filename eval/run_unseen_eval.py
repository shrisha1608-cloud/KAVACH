"""Runner for the separate 50-case unseen paraphrase evaluation set (Item 18).

Reports raw recall, precision, F1, false-positive rate, and exact misses honestly without tuning.
NOTE: This set is synthetic/agent-authored and does NOT replace a human-written real-world dataset.
"""

from __future__ import annotations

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


def run_unseen_eval() -> dict[str, Any]:
    cases_path = REPO_ROOT / "eval" / "cases_unseen" / "unseen_eval.yaml"
    data = yaml.safe_load(cases_path.read_text(encoding="utf-8"))
    cases: list[dict[str, Any]] = data.get("cases", [])

    tp = fp = tn = fn = 0
    misses: list[dict[str, Any]] = []
    by_lang: dict[str, dict[str, int]] = {}

    for c in cases:
        store = GuardianStore()
        elog = InMemoryEventLog()
        res = run_check_pipeline(
            text=str(c["text"]),
            reply_lang=str(c["lang"]),
            llm_provider="fake",
            guardian_store=store,
            event_log=elog,
        )
        verdict = str(res["verdict"])
        pred_risky = verdict in {"STOP", "PAUSE"}
        actual_risky = bool(c["is_risky"])
        lang = str(c["lang"])
        by_lang.setdefault(lang, {"total": 0, "correct": 0})
        by_lang[lang]["total"] += 1

        if actual_risky and pred_risky:
            tp += 1
            by_lang[lang]["correct"] += 1
        elif actual_risky and not pred_risky:
            fn += 1
            misses.append({"id": c["id"], "lang": lang, "category": c["category"], "type": "FN", "got": verdict})
        elif not actual_risky and pred_risky:
            fp += 1
            misses.append({"id": c["id"], "lang": lang, "category": c["category"], "type": "FP", "got": verdict})
        else:
            tn += 1
            by_lang[lang]["correct"] += 1

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    accuracy = (tp + tn) / len(cases) if cases else 0.0

    summary: dict[str, Any] = {
        "dataset": "eval/cases_unseen/unseen_eval.yaml",
        "synthetic": True,
        "human_written_dataset_still_needed": True,
        "total_cases": len(cases),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "accuracy": round(accuracy, 4),
        "risky_precision": round(precision, 4),
        "risky_recall": round(recall, 4),
        "risky_f1": round(f1, 4),
        "false_positive_rate": round(fpr, 4),
        "by_language": by_lang,
        "misses": misses,
    }
    out_path = REPO_ROOT / "eval" / "reports" / "unseen_latest.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


if __name__ == "__main__":
    report = run_unseen_eval()
    print(json.dumps(report, indent=2, ensure_ascii=False))
