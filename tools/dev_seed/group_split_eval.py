"""Round A Follow-up Item 7: Duplicate audit + Scenario-Grouped Holdout with 95% Wilson CIs.

WARNING: All rows are SYNTHETIC DEV_ONLY data. Never report these metrics as real-world
or human-blind accuracy. This script makes ZERO rule changes.
"""

from __future__ import annotations

import difflib
import json
import math
import random
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

from kavach.channels.simulator import run_check_pipeline
from kavach.events.log import InMemoryEventLog
from kavach.guardian.store import GuardianStore
from tools.dev_seed.loader import default_seed_paths, load_dev_seed_files

RISKY_VERDICTS = {"STOP", "PAUSE", "PROCEED_AFTER_NAMED_CHECK"}


def wilson_ci_95(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Return 95% Wilson score confidence interval (lo, hi) in [0, 1]."""
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def _norm_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def scenario_group_key(row: dict[str, Any]) -> str:
    """Assign a canonical scenario group key so all translations & variants stay together."""
    scen = str(row.get("scenario", "") or "").strip().lower()
    if scen:
        # Collapse trailing variant suffixes like _v1 / _v2 / (variant 2) if present
        cleaned = re.sub(r"[\s_-]+(v\d+|var\d+|variant\s*\d+)$", "", scen).strip()
        return f"scenario:{cleaned}"
    sid = str(row.get("sample_id", "") or "").strip().upper()
    m = re.match(r"^[A-Z]+[_-]?(\d+)$", sid)
    if m:
        return f"seed100_parallel:{m.group(1).zfill(3)}"
    return f"singleton:{sid}"


def audit_duplicates_and_leakage(
    rows: list[dict[str, Any]],
    old_split: dict[str, Any],
) -> dict[str, Any]:
    tune_ids = set(old_split["tune_ids"])
    holdout_ids = set(old_split["holdout_ids"])

    # 1. Exact text duplicates
    by_norm: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_norm[_norm_text(r["message_text"])].append(r)
    exact_dup_groups = [grp for grp in by_norm.values() if len(grp) > 1]
    exact_cross_split = [
        grp
        for grp in exact_dup_groups
        if any(r["sample_id"] in tune_ids for r in grp)
        and any(r["sample_id"] in holdout_ids for r in grp)
    ]

    # 2. Near-duplicate pairs (same language, SequenceMatcher ratio >= 0.80, not exact)
    near_dups: list[dict[str, Any]] = []
    near_cross_split: list[dict[str, Any]] = []
    by_lang: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_lang[r["language"]].append(r)
    for lang, lrows in by_lang.items():
        for i in range(len(lrows)):
            t1 = _norm_text(lrows[i]["message_text"])
            for j in range(i + 1, len(lrows)):
                t2 = _norm_text(lrows[j]["message_text"])
                if t1 == t2:
                    continue
                ratio = difflib.SequenceMatcher(None, t1, t2).ratio()
                if ratio >= 0.80:
                    s1 = "TUNE" if lrows[i]["sample_id"] in tune_ids else "HOLDOUT"
                    s2 = "TUNE" if lrows[j]["sample_id"] in tune_ids else "HOLDOUT"
                    pair = {
                        "lang": lang,
                        "id1": lrows[i]["sample_id"],
                        "split1": s1,
                        "id2": lrows[j]["sample_id"],
                        "split2": s2,
                        "similarity": round(ratio, 3),
                    }
                    near_dups.append(pair)
                    if s1 != s2:
                        near_cross_split.append(pair)

    # 3. Cross-split scenario-group leakage in old stratified split
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        groups[scenario_group_key(r)].append(r)
    leaked_groups: list[dict[str, Any]] = []
    for gkey, grows in sorted(groups.items()):
        in_tune = [r["sample_id"] for r in grows if r["sample_id"] in tune_ids]
        in_hold = [r["sample_id"] for r in grows if r["sample_id"] in holdout_ids]
        if in_tune and in_hold:
            leaked_groups.append(
                {
                    "group": gkey,
                    "total_rows": len(grows),
                    "tune_count": len(in_tune),
                    "holdout_count": len(in_hold),
                }
            )

    return {
        "total_rows": len(rows),
        "total_scenario_groups": len(groups),
        "exact_duplicate_groups": len(exact_dup_groups),
        "exact_cross_split_groups": len(exact_cross_split),
        "near_duplicate_pairs_ge_080": len(near_dups),
        "near_duplicate_cross_split": len(near_cross_split),
        "near_duplicate_examples": near_cross_split[:10],
        "old_split_leaked_scenario_groups": len(leaked_groups),
        "old_split_leaked_holdout_rows": sum(g["holdout_count"] for g in leaked_groups),
        "old_split_leaked_group_examples": leaked_groups[:15],
    }


def build_group_split(
    rows: list[dict[str, Any]],
    *,
    seed: int = 42,
    holdout_ratio: float = 0.30,
) -> dict[str, Any]:
    """Create a deterministic scenario-grouped 70/30 split stratified by majority group label."""
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        groups[scenario_group_key(r)].append(r)

    by_label: dict[str, list[str]] = defaultdict(list)
    for gkey, grows in sorted(groups.items()):
        scam_c = sum(1 for r in grows if r["label"] == "SCAM")
        maj_label = "SCAM" if scam_c >= (len(grows) - scam_c) else "GENUINE"
        by_label[maj_label].append(gkey)

    rng = random.Random(seed)
    tune_groups: list[str] = []
    holdout_groups: list[str] = []

    for label in sorted(by_label.keys()):
        gkeys = list(by_label[label])
        rng.shuffle(gkeys)
        n_hold = max(1, round(len(gkeys) * holdout_ratio))
        holdout_groups.extend(gkeys[:n_hold])
        tune_groups.extend(gkeys[n_hold:])

    tune_group_set = set(tune_groups)
    holdout_group_set = set(holdout_groups)
    assert tune_group_set.isdisjoint(holdout_group_set), "Group overlap detected!"

    tune_ids = sorted(r["sample_id"] for r in rows if scenario_group_key(r) in tune_group_set)
    holdout_ids = sorted(r["sample_id"] for r in rows if scenario_group_key(r) in holdout_group_set)

    return {
        "synthetic": True,
        "dev_only": True,
        "split_method": "group_by_scenario_stratified_by_label",
        "seed": seed,
        "holdout_ratio_target": holdout_ratio,
        "total_rows": len(rows),
        "total_groups": len(groups),
        "tune_group_count": len(tune_groups),
        "holdout_group_count": len(holdout_groups),
        "tune_count": len(tune_ids),
        "holdout_count": len(holdout_ids),
        "tune_groups": sorted(tune_groups),
        "holdout_groups": sorted(holdout_groups),
        "tune_ids": tune_ids,
        "holdout_ids": holdout_ids,
    }


def eval_subset(rows: list[dict[str, Any]], allowed_ids: set[str], label: str) -> dict[str, Any]:
    subset = [r for r in rows if r["sample_id"] in allowed_ids]
    ev_log = InMemoryEventLog(session_factory=None)
    g_store = GuardianStore(session_factory=None)

    tp = fp = tn = fn = 0
    hn_total = hn_fp = 0
    banned_violations = 0
    by_lang: dict[str, dict[str, int]] = defaultdict(lambda: {"tp": 0, "fp": 0, "tn": 0, "fn": 0})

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
        lang = row["language"]
        is_hn = str(row.get("scenario", "")).startswith("hard_negative:")

        if row["label"] == "SCAM":
            if predicted_risky:
                tp += 1
                by_lang[lang]["tp"] += 1
            else:
                fn += 1
                by_lang[lang]["fn"] += 1
        else:
            if is_hn:
                hn_total += 1
            if predicted_risky:
                fp += 1
                by_lang[lang]["fp"] += 1
                if is_hn:
                    hn_fp += 1
            else:
                tn += 1
                by_lang[lang]["tn"] += 1

    scam_n = tp + fn
    gen_n = fp + tn
    total = scam_n + gen_n
    pred_pos = tp + fp

    def fmt_metric(k: int, n: int) -> dict[str, Any]:
        lo, hi = wilson_ci_95(k, n)
        return {
            "k": k,
            "n": n,
            "rate": round(k / n, 4) if n else 0.0,
            "ci95_lo": round(lo, 4),
            "ci95_hi": round(hi, 4),
        }

    return {
        "name": label,
        "synthetic_dev_only": True,
        "n_rows": total,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "banned_violations": banned_violations,
        "recall": fmt_metric(tp, scam_n),
        "genuine_fpr": fmt_metric(fp, gen_n),
        "precision": fmt_metric(tp, pred_pos),
        "accuracy": fmt_metric(tp + tn, total),
        "hard_negative_fpr": fmt_metric(hn_fp, hn_total),
        "by_language": {
            lang: {
                **c,
                "recall": fmt_metric(c["tp"], c["tp"] + c["fn"]),
                "fpr": fmt_metric(c["fp"], c["fp"] + c["tn"]),
            }
            for lang, c in sorted(by_lang.items())
        },
    }


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    rows, errs = load_dev_seed_files(default_seed_paths(root))
    if errs:
        raise RuntimeError(f"Seed validation failed: {errs}")

    old_split = json.loads((root / "data" / "dev_seed" / "split.json").read_text(encoding="utf-8"))
    dup_audit = audit_duplicates_and_leakage(rows, old_split)

    group_split = build_group_split(rows, seed=42, holdout_ratio=0.30)
    group_split_path = root / "data" / "dev_seed" / "group_split.json"
    group_split_path.write_text(json.dumps(group_split, indent=2, ensure_ascii=False), encoding="utf-8")

    old_holdout = eval_subset(rows, set(old_split["holdout_ids"]), "OLD_STRATIFIED_HOLDOUT")
    new_holdout = eval_subset(rows, set(group_split["holdout_ids"]), "NEW_SCENARIO_GROUPED_HOLDOUT")
    new_tune = eval_subset(rows, set(group_split["tune_ids"]), "NEW_SCENARIO_GROUPED_TUNE")

    output = {
        "duplicate_and_leakage_audit": dup_audit,
        "group_split_summary": {
            "path": str(group_split_path.relative_to(root)),
            "total_rows": group_split["total_rows"],
            "total_groups": group_split["total_groups"],
            "tune_groups": group_split["tune_group_count"],
            "holdout_groups": group_split["holdout_group_count"],
            "tune_rows": group_split["tune_count"],
            "holdout_rows": group_split["holdout_count"],
        },
        "old_stratified_holdout": old_holdout,
        "new_scenario_grouped_holdout": new_holdout,
        "new_scenario_grouped_tune": new_tune,
    }
    print(json.dumps(output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
