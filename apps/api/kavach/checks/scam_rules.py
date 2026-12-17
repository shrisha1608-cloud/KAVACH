"""Declarative modular YAML scam-script rules check with OCR/leetspeak-resilient matching."""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Any

import yaml

from kavach.checks.base import CheckResult
from kavach.config import RULES_DIR
from kavach.extract.entities import ExtractionResult

_INLINE_LEET_RE = re.compile(r"(?<=[A-Za-z])[013457](?=[A-Za-z])")
_INLINE_LEET_MAP = {"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t"}


def _normalise_ocr_noise(text: str) -> str:
    """Lightly normalise OCR digit-in-word noise (e.g. d1gital -> digital, exp1red -> expired)."""
    return _INLINE_LEET_RE.sub(lambda m: _INLINE_LEET_MAP[m.group(0)], text)


@lru_cache(maxsize=4)
def _load_scam_rules() -> list[dict[str, Any]]:
    raw = yaml.safe_load((RULES_DIR / "scam_rules.yaml").read_text(encoding="utf-8")) or {}
    compiled: list[dict[str, Any]] = []
    for r in raw.get("rules", []):
        if not r.get("enabled", True):
            continue
        compiled.append(
            {
                "id": str(r["id"]),
                "category": str(r.get("category", r["scam_type"])),
                "scam_type": str(r["scam_type"]),
                "severity": str(r.get("severity", "stop")),
                "description": str(r.get("description", "")),
                "patterns": [re.compile(p) for p in r.get("patterns", [])],
            }
        )
    return compiled


def check_scam_rules(extraction: ExtractionResult) -> list[CheckResult]:
    if extraction.is_awareness_report:
        return [
            CheckResult(
                name="scam_rules",
                status="passed",
                source="rules/scam_rules.yaml",
                source_type="deterministic_rule",
                verification_status="verified",
                availability="available",
                evidence_ref="scam_rules",
                evidence={"matched_rules": 0, "context": "awareness_or_news_report"},
            )
        ]
    raw_text = extraction.raw_text
    norm_text = _normalise_ocr_noise(raw_text)
    matched: list[CheckResult] = []
    for rule in _load_scam_rules():
        hit = next((rx.search(raw_text) for rx in rule["patterns"] if rx.search(raw_text)), None)
        if hit is None and norm_text != raw_text:
            hit = next((rx.search(norm_text) for rx in rule["patterns"] if rx.search(norm_text)), None)
        if hit:
            matched.append(
                CheckResult(
                    name=f"scam_rule:{rule['id']}",
                    status="failed",
                    source="rules/scam_rules.yaml",
                    source_type="deterministic_rule",
                    verification_status="not_verified",
                    availability="available",
                    evidence_ref=rule["id"],
                    failure_reason=rule["description"],
                    evidence={
                        "rule_id": rule["id"],
                        "category": rule["category"],
                        "scam_type": rule["scam_type"],
                        "severity": rule["severity"],
                        "matched": hit.group(0),
                        "reason": rule["description"],
                    },
                )
            )
    if extraction.coercive_contact_severity in {"stop", "pause"}:
        sev = extraction.coercive_contact_severity
        rule_id = "coercive_video_arrest" if sev == "stop" else "coercive_contact_threat"
        desc = (
            "Explicit arrest/warrant threat combined with video-call coercion."
            if sev == "stop"
            else "Threat of disconnection, block, or legal action combined with unverified callback or secrecy demand."
        )
        matched.append(
            CheckResult(
                name=f"scam_rule:{rule_id}",
                status="failed",
                source="rules/scam_rules.yaml",
                source_type="deterministic_rule",
                verification_status="not_verified",
                availability="available",
                evidence_ref=rule_id,
                failure_reason=desc,
                evidence={
                    "rule_id": rule_id,
                    "category": "coercive_contact",
                    "scam_type": "digital_arrest" if sev == "stop" else "coercive_impersonation",
                    "severity": sev,
                    "reason": desc,
                },
            )
        )
    if not matched:
        matched.append(
            CheckResult(
                name="scam_rules",
                status="passed",
                source="rules/scam_rules.yaml",
                source_type="deterministic_rule",
                verification_status="verified",
                availability="available",
                evidence_ref="scam_rules",
                evidence={"matched_rules": 0},
            )
        )
    return matched
