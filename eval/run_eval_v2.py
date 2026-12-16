"""3-way v2 evaluation harness: Deterministic-only vs LLM-only vs Combined KAVACH on 300-case dataset."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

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
from kavach.checks.runner import run_all_checks  # noqa: E402
from kavach.events.log import InMemoryEventLog  # noqa: E402
from kavach.extract.entities import extract_entities  # noqa: E402
from kavach.guardian.store import GuardianStore  # noqa: E402
from kavach.llm.scam_classifier import classify_scam_signals  # noqa: E402
from kavach.verdict.engine import decide_verdict  # noqa: E402
from kavach.verdict.escalation import apply_llm_escalation  # noqa: E402


def _metrics(pairs: list[tuple[bool, bool]]) -> dict[str, Any]:
    tp = sum(1 for e, a in pairs if e and a)
    fp = sum(1 for e, a in pairs if not e and a)
    fn = sum(1 for e, a in pairs if e and not a)
    tn = sum(1 for e, a in pairs if not e and not a)
    prec = tp / (tp + fp) if (tp + fp) else 1.0
    rec = tp / (tp + fn) if (tp + fn) else 1.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    fnr = fn / (fn + tp) if (fn + tp) else 0.0
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
        "benign_fpr": round(fpr, 4),
        "scam_fnr": round(fnr, 4),
    }


def load_v2_cases(split: str = "all") -> list[dict[str, Any]]:
    base = REPO_ROOT / "eval" / "cases_v2"
    files = []
    if split in {"all", "dev_v2"}:
        files.append(base / "dev_v2.yaml")
    if split in {"all", "heldout_v2"}:
        files.append(base / "heldout_v2.yaml")
    out: list[dict[str, Any]] = []
    for p in files:
        raw = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        sp = str(raw.get("split", p.stem))
        for c in raw.get("cases", []):
            item = dict(c)
            item["split"] = sp
            out.append(item)
    return out


def run_deterministic_v2(split: str = "all") -> dict[str, Any]:
    cases = load_v2_cases(split)
    elog = InMemoryEventLog()
    gstore = GuardianStore()
    pairs: list[tuple[bool, bool]] = []
    by_split: dict[str, list[tuple[bool, bool]]] = defaultdict(list)
    by_lang: dict[str, list[tuple[bool, bool]]] = defaultdict(list)
    by_cat: dict[str, list[tuple[bool, bool]]] = defaultdict(list)
    missed_scams: list[dict[str, Any]] = []
    false_positives: list[dict[str, Any]] = []
    latencies: list[float] = []

    for c in cases:
        t0 = time.perf_counter()
        res = run_check_pipeline(
            text=c["input"],
            reply_lang=c["lang"],
            llm_provider="fake",
            event_log=elog,
            guardian_store=gstore,
        )
        latencies.append((time.perf_counter() - t0) * 1000.0)
        exp = bool(c["expected_is_scam"])
        act = res["verdict"] in {"STOP", "PAUSE"}
        pairs.append((exp, act))
        by_split[c["split"]].append((exp, act))
        by_lang[c["lang"]].append((exp, act))
        by_cat[c["category"]].append((exp, act))
        if exp and not act:
            missed_scams.append({"id": c["id"], "category": c["category"], "verdict": res["verdict"]})
        if not exp and act:
            false_positives.append({"id": c["id"], "category": c["category"], "verdict": res["verdict"]})

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_origin": "synthetic_and_public_advisory_v2_only",
        "total_cases": len(cases),
        "mean_latency_ms": round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
        "overall": _metrics(pairs),
        "by_split": {k: _metrics(v) for k, v in sorted(by_split.items())},
        "by_language": {k: _metrics(v) for k, v in sorted(by_lang.items())},
        "by_category": {k: _metrics(v) for k, v in sorted(by_cat.items())},
        "missed_scams_count": len(missed_scams),
        "missed_scams_sample": missed_scams[:15],
        "false_positives_count": len(false_positives),
        "false_positives_sample": false_positives[:15],
    }


def run_live_3way_slice(models: list[str], *, timeout: float = 45.0) -> dict[str, Any]:
    """Run A (Deterministic), B (LLM-only), C (Combined KAVACH) on a 10-case heldout_v2 slice."""
    heldout = load_v2_cases("heldout_v2")
    # Pick 6 diverse scams (incl. electricity call_number, Aadhaar call_number, investment, KYC, support, digital arrest)
    # + 4 difficult benign (bank debit, electricity bill, insurance, branch KYC)
    wanted_cats = [
        "electricity_utility_impersonation",
        "aadhaar_pan_phishing",
        "investment_manipulation",
        "fake_kyc_update",
        "suspicious_customer_support",
        "digital_arrest_threat",
        "benign_bank_debit",
        "benign_utility_bill",
        "benign_insurance_reminder",
        "benign_ordinary_kyc",
    ]
    sample: list[dict[str, Any]] = []
    for cat in wanted_cats:
        match = next((c for c in heldout if c["category"] == cat), None)
        if match:
            sample.append(match)

    det_pairs: list[tuple[bool, bool]] = []
    for c in sample:
        ext = extract_entities(c["input"])
        dec = decide_verdict(ext, run_all_checks(ext))
        det_pairs.append((bool(c["expected_is_scam"]), dec.verdict in {"STOP", "PAUSE"}))

    model_results: dict[str, Any] = {}
    for m in models:
        llm_pairs: list[tuple[bool, bool]] = []
        comb_pairs: list[tuple[bool, bool]] = []
        json_ok = 0
        fail_count = 0
        action_ok = 0
        total_spans = 0
        verified_spans = 0
        latencies: list[float] = []
        case_rows: list[dict[str, Any]] = []

        for c in sample:
            ext = extract_entities(c["input"])
            checks = run_all_checks(ext)
            base_dec = decide_verdict(ext, checks)

            t0 = time.perf_counter()
            clf = classify_scam_signals(c["input"], provider="ollama", model=m, timeout=timeout, max_retries=0)
            ms = round((time.perf_counter() - t0) * 1000.0, 1)
            latencies.append(ms)

            exp_scam = bool(c["expected_is_scam"])
            if clf.status == "executed" and clf.data:
                json_ok += 1
                cd = clf.data
                is_info = bool((cd.get("message_context") or {}).get("is_informational_notification", False))
                llm_flags_scam = (not is_info) and (
                    len(cd.get("scam_signals") or []) > 0
                    and float(cd.get("confidence", 0.0)) >= 0.5
                )
                if cd.get("requested_action") == c.get("expected_action"):
                    action_ok += 1
                for sp in cd.get("evidence_spans") or []:
                    total_spans += 1
                    if sp.get("verified_in_input"):
                        verified_spans += 1
                esc = apply_llm_escalation(base_dec, cd, checks, ext)
                comb_flags_scam = esc.decision.verdict in {"STOP", "PAUSE"}
                case_rows.append(
                    {
                        "id": c["id"],
                        "category": c["category"],
                        "expected_is_scam": exp_scam,
                        "det_verdict": base_dec.verdict,
                        "llm_flags_scam": llm_flags_scam,
                        "llm_action": cd.get("requested_action"),
                        "expected_action": c.get("expected_action"),
                        "combined_verdict": esc.decision.verdict,
                        "escalated": esc.escalated,
                        "latency_ms": ms,
                    }
                )
            else:
                fail_count += 1
                llm_flags_scam = False
                comb_flags_scam = base_dec.verdict in {"STOP", "PAUSE"}
                case_rows.append(
                    {
                        "id": c["id"],
                        "category": c["category"],
                        "expected_is_scam": exp_scam,
                        "det_verdict": base_dec.verdict,
                        "status": clf.status,
                        "error": clf.error,
                        "latency_ms": ms,
                    }
                )
            llm_pairs.append((exp_scam, llm_flags_scam))
            comb_pairs.append((exp_scam, comb_flags_scam))

        n = len(sample)
        model_results[m] = {
            "cases_tested": n,
            "json_validity_rate": round(json_ok / n, 4) if n else 0.0,
            "failure_rate": round(fail_count / n, 4) if n else 0.0,
            "requested_action_accuracy": round(action_ok / n, 4) if n else 0.0,
            "evidence_span_accuracy": round(verified_spans / total_spans, 4) if total_spans else 0.0,
            "mean_latency_ms": round(sum(latencies) / len(latencies), 1) if latencies else 0.0,
            "llm_only": _metrics(llm_pairs),
            "combined_kavach": _metrics(comb_pairs),
            "cases": case_rows,
        }

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "slice_size": len(sample),
        "deterministic_only": _metrics(det_pairs),
        "models": model_results,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live-models", nargs="*", default=[])
    parser.add_argument("--timeout", type=float, default=45.0)
    args = parser.parse_args()

    det_report = run_deterministic_v2("all")
    rep_dir = REPO_ROOT / "eval" / "reports"
    rep_dir.mkdir(parents=True, exist_ok=True)
    (rep_dir / "v2_deterministic.json").write_text(json.dumps(det_report, indent=2), encoding="utf-8")
    print("DETERMINISTIC_300_SUMMARY:", json.dumps(det_report["overall"]))
    print("BY_SPLIT:", json.dumps(det_report["by_split"]))

    if args.live_models:
        live_report = run_live_3way_slice(args.live_models, timeout=args.timeout)
        (rep_dir / "v2_live_3way.json").write_text(json.dumps(live_report, indent=2), encoding="utf-8")
        print("LIVE_3WAY_SUMMARY:", json.dumps(
            {
                "det": live_report["deterministic_only"],
                "models": {
                    k: {
                        "json_valid": v["json_validity_rate"],
                        "action_acc": v["requested_action_accuracy"],
                        "span_acc": v["evidence_span_accuracy"],
                        "mean_ms": v["mean_latency_ms"],
                        "llm_only": v["llm_only"],
                        "combined": v["combined_kavach"],
                    }
                    for k, v in live_report["models"].items()
                },
            },
            indent=2,
        ))


if __name__ == "__main__":
    main()
