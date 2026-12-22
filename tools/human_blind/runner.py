"""Strict human-blind evaluation runner (refuses unless N>=200 cases from >=3 distinct labelers)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from kavach.channels.simulator import run_check_pipeline
from tools.human_blind.validator import load_cases, validate_cases

MIN_CASES = 200
MIN_DISTINCT_LABELERS = 3
RISKY_VERDICTS = {"STOP", "PAUSE", "PROCEED_AFTER_NAMED_CHECK"}


class HumanBlindGateError(RuntimeError):
    """Raised when the human-blind dataset does not meet strict independence/size gates."""


def run_human_blind_eval(dataset_path: Path) -> dict[str, Any]:
    """Run KAVACH over a verified human-blind dataset; refuses if gates are not met."""
    if not dataset_path.exists():
        raise HumanBlindGateError(f"Human-blind dataset does not exist: {dataset_path}")

    cases = load_cases(dataset_path)
    errors = validate_cases(cases)
    if errors:
        raise HumanBlindGateError(f"Validation failed with {len(errors)} error(s): {errors[0]}")

    if len(cases) < MIN_CASES:
        raise HumanBlindGateError(
            f"Human-blind dataset has only {len(cases)} case(s); at least {MIN_CASES} required."
        )

    labelers = {str(c["labeler_id"]).strip() for c in cases if str(c.get("labeler_id", "")).strip()}
    if len(labelers) < MIN_DISTINCT_LABELERS:
        raise HumanBlindGateError(
            f"Human-blind dataset has only {len(labelers)} distinct labeler(s); at least {MIN_DISTINCT_LABELERS} distinct labelers required."
        )

    tp = fp = tn = fn = unsure_count = 0
    by_lang: dict[str, dict[str, int]] = {}

    for row in cases:
        label = str(row["label"]).strip().lower()
        lang = str(row["language"]).strip().lower()
        if label == "unsure":
            unsure_count += 1
            continue
        bucket = by_lang.setdefault(lang, {"tp": 0, "fp": 0, "tn": 0, "fn": 0})
        res = run_check_pipeline(text=str(row["text"]), reply_lang=lang)
        predicted_risky = str(res.get("verdict", "")) in RISKY_VERDICTS
        if label == "scam":
            if predicted_risky:
                tp += 1
                bucket["tp"] += 1
            else:
                fn += 1
                bucket["fn"] += 1
        else:  # legit
            if predicted_risky:
                fp += 1
                bucket["fp"] += 1
            else:
                tn += 1
                bucket["tn"] += 1

    per_lang_report: dict[str, dict[str, Any]] = {}
    for lang, b in sorted(by_lang.items()):
        rec = round(b["tp"] / (b["tp"] + b["fn"]), 4) if (b["tp"] + b["fn"]) else 0.0
        fpr = round(b["fp"] / (b["fp"] + b["tn"]), 4) if (b["fp"] + b["tn"]) else 0.0
        per_lang_report[lang] = {**b, "recall": rec, "fpr": fpr}

    overall_recall = round(tp / (tp + fn), 4) if (tp + fn) else 0.0
    overall_fpr = round(fp / (fp + tn), 4) if (fp + tn) else 0.0
    return {
        "dataset": str(dataset_path),
        "total_cases": len(cases),
        "scored_cases": tp + fp + tn + fn,
        "unsure_excluded": unsure_count,
        "distinct_labelers": len(labelers),
        "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "recall": overall_recall,
        "fpr": overall_fpr,
        "by_language": per_lang_report,
    }


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("eval/cases_human_blind/human_blind.yaml")
    try:
        report = run_human_blind_eval(target)
    except HumanBlindGateError as exc:
        print(f"REFUSED: {exc}")
        sys.exit(1)
    print(json.dumps(report, indent=2))
