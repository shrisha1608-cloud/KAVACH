"""Schema & PII-hygiene validator for KAVACH human-blind evaluation datasets."""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path
from typing import Any

import yaml

ALLOWED_LANGUAGES = {"en", "ta", "hi", "te", "ml"}
ALLOWED_CHANNELS = {"whatsapp", "sms", "telegram", "email", "call_transcript", "other"}
ALLOWED_LABELS = {"scam", "legit", "unsure"}
REQUIRED_FIELDS = ("id", "text", "language", "channel", "label", "labeler_id", "source_type")

# Detect unredacted Indian 10-digit mobile numbers or 12-digit Aadhaar-like numbers
_UNREDACTED_PHONE_RE = re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)")
_UNREDACTED_AADHAAR_RE = re.compile(r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)")


def load_cases(path: Path) -> list[dict[str, Any]]:
    """Load human-blind cases from YAML (.yaml/.yml) or CSV (.csv)."""
    if path.suffix.lower() == ".csv":
        with path.open("r", encoding="utf-8", newline="") as fh:
            return [dict(row) for row in csv.DictReader(fh)]
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if isinstance(raw, list):
        return [dict(item) for item in raw if isinstance(item, dict)]
    if isinstance(raw, dict) and isinstance(raw.get("cases"), list):
        return [dict(item) for item in raw["cases"] if isinstance(item, dict)]
    return []


def validate_cases(cases: list[dict[str, Any]]) -> list[str]:
    """Return a list of schema or PII-hygiene error messages (empty list means valid)."""
    errors: list[str] = []
    seen_ids: set[str] = set()
    for idx, row in enumerate(cases):
        prefix = f"Row {idx + 1} ({row.get('id', 'missing_id')})"
        for field in REQUIRED_FIELDS:
            val = str(row.get(field, "") or "").strip()
            if not val:
                errors.append(f"{prefix}: missing required field '{field}'.")
        cid = str(row.get("id", "")).strip()
        if cid:
            if cid in seen_ids:
                errors.append(f"{prefix}: duplicate id '{cid}'.")
            seen_ids.add(cid)
        lang = str(row.get("language", "")).strip().lower()
        if lang and lang not in ALLOWED_LANGUAGES:
            errors.append(f"{prefix}: unsupported language '{lang}' (allowed: {sorted(ALLOWED_LANGUAGES)}).")
        channel = str(row.get("channel", "")).strip().lower()
        if channel and channel not in ALLOWED_CHANNELS:
            errors.append(f"{prefix}: unsupported channel '{channel}'.")
        label = str(row.get("label", "")).strip().lower()
        if label and label not in ALLOWED_LABELS:
            errors.append(f"{prefix}: invalid label '{label}' (allowed: scam, legit, unsure).")
        text = str(row.get("text", "") or "")
        if _UNREDACTED_PHONE_RE.search(text):
            errors.append(f"{prefix}: potential unredacted PII phone number detected; replace with [PHONE].")
        if _UNREDACTED_AADHAAR_RE.search(text):
            errors.append(f"{prefix}: potential unredacted PII 12-digit number detected; replace with [AADHAAR].")
    return errors


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python -m tools.human_blind.validator <path/to/human_blind.yaml|csv>")
        sys.exit(2)
    target = Path(sys.argv[1])
    if not target.exists():
        print(f"ERROR: file does not exist: {target}")
        sys.exit(1)
    loaded = load_cases(target)
    errs = validate_cases(loaded)
    if errs:
        for e in errs:
            print(e)
        sys.exit(1)
    print(f"OK: {len(loaded)} cases passed schema & PII hygiene validation.")
