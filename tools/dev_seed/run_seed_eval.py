"""Run DEV_ONLY synthetic TUNE or HOLDOUT split through the real Kavach API pipeline (`run_check_pipeline`).

WARNING: Synthetic DEV_ONLY data. Never report numbers from this script as real-world or human-blind accuracy.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from kavach.channels.simulator import run_check_pipeline
from kavach.events.log import InMemoryEventLog
from kavach.guardian.store import GuardianStore
from tools.dev_seed.loader import default_seed_paths, load_dev_seed_files

RISKY_VERDICTS = {"STOP", "PAUSE", "PROCEED_AFTER_NAMED_CHECK"}


def evaluate_split(split_name: str, *, repo_root: Path | None = None) -> dict[str, Any]:
    root = repo_root or Path(__file__).resolve().parents[2]
    rows, errs = load_dev_seed_files(default_seed_paths(root))
    if errs:
        raise RuntimeError(f"Seed validation failed: {errs[0]}")

    split_data = json.loads((root / "data" / "dev_seed" / "split.json").read_text(encoding="utf-8"))
    allowed_ids = set(split_data["tune_ids"] if split_name == "tune" else split_data["holdout_ids"])
    subset = [r for r in rows if r["sample_id"] in allowed_ids]

    ev_log = InMemoryEventLog(session_factory=None)
    g_store = GuardianStore(session_factory=None)

    tp = fp = tn = fn = 0
    hn_total = hn_fp = 0
    banned_violations = 0
    by_lang: dict[str, dict[str, int]] = defaultdict(lambda: {"tp": 0, "fp": 0, "tn": 0, "fn": 0})
    missed_scams: list[dict[str, Any]] = []
    false_positives: list[dict[str, Any]] = []

    for row in subset:
        res = run_check_pipeline(
            text=row["message_text"],
            reply_lang=row["kavach_lang"],
            llm_provider="fake",
            event_log=ev_log,
            guardian_store=g_store,
        )
        verdict = str(res.get("verdict", ""))
        if not res.get("safety_accepted", True):
            banned_violations += 1

        predicted_risky = verdict in RISKY_VERDICTS
        matched_rules = [
            c["name"]
            for c in (res.get("checks") or [])
            if str(c.get("status", "")) == "failed"
        ]
        lang = row["language"]
        is_hn = row["scenario"].startswith("hard_negative:")

        if row["label"] == "SCAM":
            if predicted_risky:
                tp += 1
                by_lang[lang]["tp"] += 1
            else:
                fn += 1
                by_lang[lang]["fn"] += 1
                missed_scams.append(
                    {
                        "sample_id": row["sample_id"],
                        "language": lang,
                        "channel": row["channel"],
                        "scenario": row["scenario"],
                        "variations": row["variations"],
                        "verdict": verdict,
                        "matched_rules": matched_rules,
                        "entities": res.get("entities") or [],
                        "text": row["message_text"],
                    }
                )
        else:  # GENUINE
            if is_hn:
                hn_total += 1
            if predicted_risky:
                fp += 1
                by_lang[lang]["fp"] += 1
                if is_hn:
                    hn_fp += 1
                false_positives.append(
                    {
                        "sample_id": row["sample_id"],
                        "language": lang,
                        "channel": row["channel"],
                        "scenario": row["scenario"],
                        "variations": row["variations"],
                        "verdict": verdict,
                        "matched_rules": matched_rules,
                        "reasons": res.get("reasons") or [],
                        "entities": res.get("entities") or [],
                        "text": row["message_text"],
                    }
                )
            else:
                tn += 1
                by_lang[lang]["tn"] += 1

    per_lang_summary: dict[str, dict[str, Any]] = {}
    for lang, c in sorted(by_lang.items()):
        scam_n = c["tp"] + c["fn"]
        gen_n = c["fp"] + c["tn"]
        per_lang_summary[lang] = {
            **c,
            "scam_recall": round(c["tp"] / scam_n, 4) if scam_n else 0.0,
            "genuine_fpr": round(c["fp"] / gen_n, 4) if gen_n else 0.0,
        }

    return {
        "split": split_name.upper(),
        "dataset_label": f"synthetic dev data, {split_name.upper()} split",
        "total": len(subset),
        "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "scam_recall": round(tp / (tp + fn), 4) if (tp + fn) else 0.0,
        "genuine_fpr": round(fp / (fp + tn), 4) if (fp + tn) else 0.0,
        "hard_negative_total": hn_total,
        "hard_negative_fp": hn_fp,
        "hard_negative_fpr": round(hn_fp / hn_total, 4) if hn_total else 0.0,
        "banned_word_violations": banned_violations,
        "by_language": per_lang_summary,
        "missed_scams": missed_scams,
        "false_positives": false_positives,
    }


def render_markdown(report: dict[str, Any], title: str) -> str:
    label = report["dataset_label"]
    cm = report["confusion_matrix"]
    lines = [
        f"# {title}",
        "",
        f"> **Provenance Notice:** All numbers below are **{label}** (DEV_ONLY). They are NOT real-world or human-blind accuracy.",
        "",
        "## Summary Metrics",
        f"- **Dataset / Split:** `{label}` (`N = {report['total']}`)",
        f"- **SCAM Recall ({label}):** `{report['scam_recall'] * 100:.2f}%` (`TP={cm['tp']}, FN={cm['fn']}`)",
        f"- **GENUINE False-Positive Rate ({label}):** `{report['genuine_fpr'] * 100:.2f}%` (`FP={cm['fp']}, TN={cm['tn']}`)",
        f"- **Hard-Negative (`hard_negative:*`) FPR ({label}):** `{report['hard_negative_fpr'] * 100:.2f}%` (`{report['hard_negative_fp']}/{report['hard_negative_total']}`)",
        f"- **Banned-Word Violations:** `{report['banned_word_violations']}`",
        "",
        "## Confusion Matrix",
        "| Actual \\ Predicted | RISKY (STOP/PAUSE/CHECK) | NO_MONEY_OR_DATA_REQUEST |",
        "|---|---:|---:|",
        f"| **SCAM** | {cm['tp']} (TP) | {cm['fn']} (FN) |",
        f"| **GENUINE** | {cm['fp']} (FP) | {cm['tn']} (TN) |",
        "",
        "## Per-Language Breakdown",
        "| Language | TP | FN | SCAM Recall | FP | TN | GENUINE FPR |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for lang, stats in report["by_language"].items():
        lines.append(
            f"| {lang} | {stats['tp']} | {stats['fn']} | {stats['scam_recall'] * 100:.2f}% | "
            f"{stats['fp']} | {stats['tn']} | {stats['genuine_fpr'] * 100:.2f}% |"
        )

    lines.extend(["", f"## Missed SCAM Rows ({len(report['missed_scams'])})", ""])
    for item in report["missed_scams"]:
        snippet = item["text"].replace("\n", " / ")[:140]
        lines.append(
            f"- `{item['sample_id']}` [{item['language']}] ({item['channel']}, scenario=`{item['scenario']}`, "
            f"verdict=`{item['verdict']}`, rules=`{item['matched_rules']}`): {snippet}"
        )

    lines.extend(["", f"## Falsely Flagged GENUINE Rows ({len(report['false_positives'])})", ""])
    for item in report["false_positives"]:
        snippet = item["text"].replace("\n", " / ")[:140]
        lines.append(
            f"- `{item['sample_id']}` [{item['language']}] ({item['channel']}, scenario=`{item['scenario']}`, "
            f"verdict=`{item['verdict']}`, rules=`{item['matched_rules']}`): {snippet}"
        )

    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["tune", "holdout"], required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--title", default="DEV_ONLY Synthetic Seed Evaluation")
    args = parser.parse_args()

    rep = evaluate_split(args.split)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render_markdown(rep, args.title), encoding="utf-8")
    print(
        f"[{rep['dataset_label']}] N={rep['total']} | SCAM Recall={rep['scam_recall']*100:.2f}% "
        f"(TP={rep['confusion_matrix']['tp']}, FN={rep['confusion_matrix']['fn']}) | "
        f"GENUINE FPR={rep['genuine_fpr']*100:.2f}% (FP={rep['confusion_matrix']['fp']}, TN={rep['confusion_matrix']['tn']}) | "
        f"Hard-Negative FPR={rep['hard_negative_fpr']*100:.2f}% ({rep['hard_negative_fp']}/{rep['hard_negative_total']}) | "
        f"Banned={rep['banned_word_violations']}"
    )
    for lang, st in rep["by_language"].items():
        print(f"  {lang:10s}: Recall={st['scam_recall']*100:6.2f}% (TP={st['tp']}, FN={st['fn']}) | FPR={st['genuine_fpr']*100:6.2f}% (FP={st['fp']}, TN={st['tn']})")
