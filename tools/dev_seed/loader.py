"""DEV_ONLY synthetic seed loader, validator, channel normalizer, and deterministic 70/30 stratified splitter.

WARNING: All datasets loaded by this module are SYNTHETIC and DEV_ONLY.
Never put them under eval/ and never report metrics from them as real-world or human-blind accuracy.
"""

from __future__ import annotations

import csv
import json
import random
from collections import defaultdict
from pathlib import Path
from typing import Any

REQUIRED_COLUMNS = ("sample_id", "message_text", "language", "channel", "label", "split")
ALLOWED_LABELS = {"SCAM", "GENUINE"}
ALLOWED_LANGUAGES = {"English", "Hindi", "Hinglish", "Tanglish", "Tamil", "Telugu", "Malayalam"}
# DEV_ONLY is canonical; TRAIN_ONLY is accepted from legacy kavach_synthetic_training_seed_100.csv and normalized.
ALLOWED_SPLITS = {"DEV_ONLY", "TRAIN_ONLY"}

CHANNEL_MAP: dict[str, str] = {
    "sms": "sms",
    "whatsapp": "messaging_app",
    "messaging_app": "messaging_app",
    "social media dm": "messaging_app",
    "voice_call": "voice_call",
    "call transcript": "voice_call",
    "phone call transcript": "voice_call",
    "app notification": "app_notification",
    "app_notification": "app_notification",
    "email": "email",
}
ALLOWED_CHANNELS = {"sms", "messaging_app", "voice_call", "app_notification", "email"}

LANG_TO_KAVACH_CODE: dict[str, str] = {
    "English": "en",
    "Hindi": "hi",
    "Hinglish": "hi",
    "Tanglish": "ta",
    "Tamil": "ta",
    "Telugu": "te",
    "Malayalam": "ml",
}

_INDIC_SCRIPT_RANGES: dict[str, tuple[int, int]] = {
    "Devanagari": (0x0900, 0x097F),
    "Tamil": (0x0B80, 0x0BFF),
    "Telugu": (0x0C00, 0x0C7F),
    "Malayalam": (0x0D00, 0x0D7F),
}


def detect_indic_scripts(text: str) -> set[str]:
    found: set[str] = set()
    for ch in text:
        cp = ord(ch)
        for name, (lo, hi) in _INDIC_SCRIPT_RANGES.items():
            if lo <= cp <= hi:
                found.add(name)
    return found


def normalize_channel(raw: str) -> str | None:
    return CHANNEL_MAP.get((raw or "").strip().lower())


def validate_records(records: list[dict[str, Any]]) -> list[str]:
    """Validate synthetic DEV_ONLY records; return a list of error strings (empty = valid)."""
    errors: list[str] = []
    seen_ids: set[str] = set()

    for idx, row in enumerate(records):
        sid = str(row.get("sample_id", "") or "").strip()
        src = str(row.get("source_file", "unknown"))
        prefix = f"{src}:row{idx + 1}({sid or 'missing_id'})"

        for col in REQUIRED_COLUMNS:
            val = str(row.get(col, "") or "").strip()
            if not val:
                errors.append(f"{prefix}: missing or empty required column '{col}'.")

        if sid:
            if sid in seen_ids:
                errors.append(f"{prefix}: duplicate sample_id '{sid}'.")
            seen_ids.add(sid)

        split_val = str(row.get("split", "") or "").strip().upper()
        if split_val and split_val not in ALLOWED_SPLITS:
            errors.append(f"{prefix}: invalid split '{split_val}' (must be DEV_ONLY).")

        label_val = str(row.get("label", "") or "").strip().upper()
        if label_val and label_val not in ALLOWED_LABELS:
            errors.append(f"{prefix}: invalid label '{label_val}' (must be SCAM or GENUINE).")

        lang_val = str(row.get("language", "") or "").strip()
        if lang_val and lang_val not in ALLOWED_LANGUAGES:
            errors.append(f"{prefix}: unsupported language '{lang_val}'.")

        ch_raw = str(row.get("channel", "") or "").strip()
        if ch_raw and normalize_channel(ch_raw) is None:
            errors.append(f"{prefix}: unmapped channel '{ch_raw}'.")

        text = str(row.get("message_text", "") or "")
        scripts = detect_indic_scripts(text)
        if len(scripts) > 1:
            errors.append(f"{prefix}: mixed Indic scripts in one row ({sorted(scripts)}).")

    return errors


def load_dev_seed_files(paths: list[Path]) -> tuple[list[dict[str, Any]], list[str]]:
    """Load, validate, and normalize all DEV_ONLY CSV files."""
    raw_records: list[dict[str, Any]] = []
    header_errors: list[str] = []

    for path in paths:
        if not path.exists():
            header_errors.append(f"Missing seed file: {path}")
            continue
        with path.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh)
            cols = set(reader.fieldnames or [])
            missing_cols = [c for c in REQUIRED_COLUMNS if c not in cols]
            if missing_cols:
                header_errors.append(f"{path.name}: missing required columns {missing_cols}.")
                continue
            for row in reader:
                rec = dict(row)
                rec["source_file"] = path.name
                raw_records.append(rec)

    errors = header_errors + validate_records(raw_records)
    if errors:
        return [], errors

    normalized: list[dict[str, Any]] = []
    for rec in raw_records:
        text = str(rec["message_text"]).replace("\\n", "\n").strip()
        ch_norm = normalize_channel(str(rec["channel"])) or "sms"
        var_raw = str(rec.get("variation", "") or "").strip()
        variations = [v.strip() for v in var_raw.split("|") if v.strip()]
        normalized.append(
            {
                "sample_id": str(rec["sample_id"]).strip(),
                "message_text": text,
                "language": str(rec["language"]).strip(),
                "kavach_lang": LANG_TO_KAVACH_CODE[str(rec["language"]).strip()],
                "channel": ch_norm,
                "label": str(rec["label"]).strip().upper(),
                "scenario": str(rec.get("scenario", "") or "").strip(),
                "variations": variations,
                "split": "DEV_ONLY",
                "original_split": str(rec["split"]).strip().upper(),
                "source_file": str(rec["source_file"]),
            }
        )
    return normalized, []


def create_stratified_split(
    records: list[dict[str, Any]],
    *,
    seed: int = 42,
    tune_ratio: float = 0.70,
) -> dict[str, Any]:
    """Deterministically assign each row to TUNE (70%) or HOLDOUT (30%) stratified by (language, label)."""
    rng = random.Random(seed)
    strata: dict[tuple[str, str], list[str]] = defaultdict(list)
    for rec in records:
        strata[(str(rec["language"]), str(rec["label"]))].append(str(rec["sample_id"]))

    tune_ids: list[str] = []
    holdout_ids: list[str] = []
    for key in sorted(strata.keys()):
        ids = sorted(strata[key])
        rng.shuffle(ids)
        cut = max(1, round(len(ids) * tune_ratio))
        if cut >= len(ids) and len(ids) > 1:
            cut = len(ids) - 1
        tune_ids.extend(ids[:cut])
        holdout_ids.extend(ids[cut:])

    return {
        "seed": seed,
        "tune_ratio": tune_ratio,
        "dataset_origin": "SYNTHETIC_DEV_ONLY",
        "total_rows": len(records),
        "tune_count": len(tune_ids),
        "holdout_count": len(holdout_ids),
        "tune_ids": sorted(tune_ids),
        "holdout_ids": sorted(holdout_ids),
    }


def default_seed_paths(repo_root: Path | None = None) -> list[Path]:
    root = repo_root or Path(__file__).resolve().parents[2]
    d = root / "data" / "dev_seed"
    return [
        d / "kavach_synthetic_training_seed_100.csv",
        d / "kavach_defensive_stress_seed_120.csv",
        d / "b2_batch_001.csv",
    ]


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    paths = default_seed_paths(root)
    rows, errs = load_dev_seed_files(paths)
    if errs:
        for e in errs:
            print("ERROR:", e)
        raise SystemExit(1)
    split = create_stratified_split(rows, seed=42, tune_ratio=0.70)
    split_path = root / "data" / "dev_seed" / "split.json"
    split_path.write_text(json.dumps(split, indent=2) + "\n", encoding="utf-8")
    print(f"VALIDATED {len(rows)} DEV_ONLY synthetic rows -> TUNE={split['tune_count']}, HOLDOUT={split['holdout_count']}")
    print(f"Wrote deterministic split to {split_path}")
