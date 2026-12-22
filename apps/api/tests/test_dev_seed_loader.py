"""Step 1 TDD tests for tools/dev_seed/loader.py (DEV_ONLY synthetic seed loader, validator & 70/30 split)."""

from __future__ import annotations

from pathlib import Path

from tools.dev_seed.loader import (
    ALLOWED_CHANNELS,
    create_stratified_split,
    load_dev_seed_files,
    validate_records,
)


def test_dev_seed_validator_catches_all_error_classes() -> None:
    bad_rows = [
        # Missing message_text, bad split, bad label, bad language, mixed Indic scripts
        {
            "sample_id": "DUP_1",
            "message_text": "",
            "language": "Klingon",
            "channel": "SMS",
            "label": "MAYBE",
            "split": "HOLDOUT",
            "source_file": "a.csv",
        },
        # Duplicate sample_id + mixed Tamil & Devanagari scripts in one row
        {
            "sample_id": "DUP_1",
            "message_text": "வங்கி खाता update now",
            "language": "Tamil",
            "channel": "WhatsApp",
            "label": "SCAM",
            "split": "DEV_ONLY",
            "source_file": "b.csv",
        },
    ]
    errors = validate_records(bad_rows)
    joined = "\n".join(errors).lower()
    assert "missing" in joined or "empty" in joined
    assert "duplicate" in joined
    assert "split" in joined
    assert "label" in joined
    assert "language" in joined
    assert "mixed indic" in joined


def test_dev_seed_loader_normalizes_channels_newlines_and_variations(tmp_path: Path) -> None:
    p = tmp_path / "sample.csv"
    p.write_text(
        "sample_id,message_text,language,channel,label,scenario,variation,split\n"
        'S1,"Caller: Hi\\nYou: Hello",English,Phone call transcript,SCAM,test_call,short_sms|all_caps_urgent,DEV_ONLY\n'
        'S2,"Pay now",English,WhatsApp,SCAM,test_wa,tag1|tag2,DEV_ONLY\n',
        encoding="utf-8",
    )
    rows, errors = load_dev_seed_files([p])
    assert errors == []
    assert len(rows) == 2
    assert rows[0]["channel"] == "voice_call"
    assert "\n" in rows[0]["message_text"] and "\\n" not in rows[0]["message_text"]
    assert rows[0]["variations"] == ["short_sms", "all_caps_urgent"]
    assert rows[1]["channel"] == "messaging_app"
    assert all(r["channel"] in ALLOWED_CHANNELS for r in rows)


def test_dev_seed_loads_three_official_files_and_builds_deterministic_70_30_split() -> None:
    seed_dir = Path(r"D:\kavach\data\dev_seed")
    files = [
        seed_dir / "kavach_synthetic_training_seed_100.csv",
        seed_dir / "kavach_defensive_stress_seed_120.csv",
        seed_dir / "b2_batch_001.csv",
    ]
    rows, errors = load_dev_seed_files(files)
    assert errors == []
    assert len(rows) == 304

    split1 = create_stratified_split(rows, seed=42, tune_ratio=0.70)
    split2 = create_stratified_split(rows, seed=42, tune_ratio=0.70)
    assert split1 == split2
    assert set(split1["tune_ids"]).isdisjoint(set(split1["holdout_ids"]))
    assert len(split1["tune_ids"]) + len(split1["holdout_ids"]) == 304
    assert 205 <= len(split1["tune_ids"]) <= 220
