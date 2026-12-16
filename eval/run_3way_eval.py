"""Phase 3: 3-way evaluation comparing rules-only vs rules+gated-LLM vs LLM-only on heldout_v2.

Reports recall, precision, FPR, accuracy, p95 latency (ms), LLM invocation count, and cost/check.
Decision rule: enable gated LLM by default ONLY if recall increases AND FPR increases by <= 2 percentage points.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))
os.environ.setdefault("KAVACH_ENV", "development")

from kavach.channels.simulator import run_check_pipeline  # noqa: E402
from kavach.events.log import InMemoryEventLog  # noqa: E402
from kavach.explain.templates import render_template  # noqa: E402
from kavach.guardian.store import GuardianStore  # noqa: E402
from kavach.llm.scam_classifier import classify_scam_signals  # noqa: E402
from kavach.providers.base import EvidenceRecord  # noqa: E402


class _TemplateOnlyExplainer:
    def explain(self, evidence: EvidenceRecord, lang: str = "en") -> str:
        return render_template(evidence, lang=lang)


def _metrics(preds: list[tuple[bool, bool, int]], llm_calls: int) -> dict[str, Any]:
    tp = sum(1 for a, p, _ in preds if a and p)
    fp = sum(1 for a, p, _ in preds if not a and p)
    tn = sum(1 for a, p, _ in preds if not a and not p)
    fn = sum(1 for a, p, _ in preds if a and not p)
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    acc = (tp + tn) / len(preds) if preds else 0.0
    lats = sorted(lat for _, _, lat in preds)
    p95 = lats[int(0.95 * (len(lats) - 1))] if lats else 0
    return {
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "accuracy": round(acc, 4),
        "recall": round(recall, 4),
        "precision": round(precision, 4),
        "fpr": round(fpr, 4),
        "p95_latency_ms": p95,
        "llm_calls": llm_calls,
        "cost_inr_per_check": 0.0,
    }


def run_3way(
    cases_rel: str = "eval/cases_heldout_v2/heldout_v2.yaml",
    model: str = "qwen2.5:3b",
    stratified_per_lang: int = 2,
) -> dict[str, Any]:
    cases_path = REPO_ROOT / cases_rel
    all_cases: list[dict[str, Any]] = (yaml.safe_load(cases_path.read_text(encoding="utf-8")) or {}).get("cases", [])
    # Stratified slice: 1 risky (prioritising V2_TE_03) + 1 benign per language when stratified_per_lang == 2
    if stratified_per_lang > 0:
        cases: list[dict[str, Any]] = []
        for lg in ("en", "ta", "hi", "te", "ml"):
            lg_risky = [c for c in all_cases if c["lang"] == lg and c["is_risky"]]
            lg_benign = [c for c in all_cases if c["lang"] == lg and not c["is_risky"]]
            # Pick V2_TE_03 specifically for Telugu risky to test whether LLM rescues the 1 rule miss
            if lg == "te":
                te_miss = [c for c in lg_risky if c["id"] == "V2_TE_03"]
                cases.extend(te_miss or lg_risky[:1])
            else:
                cases.extend(lg_risky[:1])
            cases.extend(lg_benign[:1])
    else:
        cases = all_cases

    rules_preds: list[tuple[bool, bool, int]] = []
    hybrid_preds: list[tuple[bool, bool, int]] = []
    llm_only_preds: list[tuple[bool, bool, int]] = []
    hybrid_llm_calls = 0
    llm_only_calls = 0
    tmpl = _TemplateOnlyExplainer()

    for c in cases:
        text = str(c["text"])
        lang = str(c["lang"])
        actual = bool(c["is_risky"])

        # 1. Rules only
        t0 = time.perf_counter()
        r_rules = run_check_pipeline(
            text=text,
            reply_lang=lang,
            llm_provider="fake",
            explainer=tmpl,
            guardian_store=GuardianStore(),
            event_log=InMemoryEventLog(),
        )
        rules_ms = int((time.perf_counter() - t0) * 1000)
        rules_preds.append((actual, r_rules["verdict"] in {"STOP", "PAUSE"}, rules_ms))

        # 2. Rules + Gated LLM second opinion (template explainer so we isolate classifier latency)
        t0 = time.perf_counter()
        r_hyb = run_check_pipeline(
            text=text,
            reply_lang=lang,
            llm_provider="ollama",
            llm_model=model,
            explainer=tmpl,
            guardian_store=GuardianStore(),
            event_log=InMemoryEventLog(),
        )
        hyb_ms = int((time.perf_counter() - t0) * 1000)
        if r_hyb.get("models_used", {}).get("intelligence") != "not_executed":
            hybrid_llm_calls += 1
        hybrid_preds.append((actual, r_hyb["verdict"] in {"STOP", "PAUSE"}, hyb_ms))

        # 3. LLM only
        t0 = time.perf_counter()
        clf = classify_scam_signals(text, provider="ollama", model=model)
        llm_ms = int((time.perf_counter() - t0) * 1000)
        llm_only_calls += 1
        d = clf.data or {}
        llm_risky = bool(d.get("scam_signals")) and float(d.get("confidence") or 0.0) >= 0.65 and not bool(
            (d.get("message_context") or {}).get("is_informational_notification", False)
        )
        llm_only_preds.append((actual, llm_risky, llm_ms))

    m_rules = _metrics(rules_preds, 0)
    m_hyb = _metrics(hybrid_preds, hybrid_llm_calls)
    m_llm = _metrics(llm_only_preds, llm_only_calls)

    recall_gain = round(m_hyb["recall"] - m_rules["recall"], 4)
    fpr_delta = round(m_hyb["fpr"] - m_rules["fpr"], 4)
    keep_on_by_default = (recall_gain > 0) and (fpr_delta <= 0.02)

    out = {
        "dataset": cases_rel,
        "model": f"ollama:{model}",
        "total_cases": len(cases),
        "rules_only": m_rules,
        "rules_plus_gated_llm": m_hyb,
        "llm_only": m_llm,
        "recall_gain": recall_gain,
        "fpr_delta": fpr_delta,
        "keep_on_by_default": keep_on_by_default,
        "decision_note": (
            "KEEP ON: recall improved with FPR increase <= 2pp."
            if keep_on_by_default
            else "KEEP OFF BY DEFAULT: gated LLM did not improve recall within the <=2pp FPR budget."
        ),
    }
    out_path = REPO_ROOT / "eval" / "reports" / "three_way_heldout_v2.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


if __name__ == "__main__":
    print(json.dumps(run_3way(), indent=2, ensure_ascii=False))
