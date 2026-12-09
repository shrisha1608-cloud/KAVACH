"""Declarative YAML scam-script rules check."""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Any

import yaml

from kavach.checks.base import CheckResult
from kavach.config import RULES_DIR
from kavach.extract.entities import ExtractionResult


@lru_cache(maxsize=4)
def _load_scam_rules() -> list[dict[str, Any]]:
    raw = yaml.safe_load((RULES_DIR / "scam_rules.yaml").read_text(encoding="utf-8")) or {}
    compiled: list[dict[str, Any]] = []
    for r in raw.get("rules", []):
        compiled.append(
            {
                "id": str(r["id"]),
                "scam_type": str(r["scam_type"]),
                "severity": str(r.get("severity", "stop")),
                "description": str(r.get("description", "")),
                "patterns": [re.compile(p) for p in r.get("patterns", [])],
            }
        )
    return compiled


def check_scam_rules(extraction: ExtractionResult) -> list[CheckResult]:
    text = extraction.raw_text
    matched: list[CheckResult] = []
    for rule in _load_scam_rules():
        hit = next((rx.search(text) for rx in rule["patterns"] if rx.search(text)), None)
        if hit:
            matched.append(
                CheckResult(
                    name=f"scam_rule:{rule['id']}",
                    status="failed",
                    source="rules/scam_rules.yaml",
                    evidence={
                        "rule_id": rule["id"],
                        "scam_type": rule["scam_type"],
                        "severity": rule["severity"],
                        "matched": hit.group(0),
                        "reason": rule["description"],
                    },
                )
            )
    if not matched:
        matched.append(
            CheckResult(
                name="scam_rules",
                status="passed",
                source="rules/scam_rules.yaml",
                evidence={"matched_rules": 0},
            )
        )
    return matched
