"""Round 2 Task G TDD tests: human-blind evaluation schema, validator, and strict N>=200 / >=3 labelers runner."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from tools.human_blind.runner import HumanBlindGateError, run_human_blind_eval
from tools.human_blind.validator import load_cases, validate_cases

SYNTHETIC_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "synthetic_human_blind_sample.yaml"


def test_task_g_validator_accepts_clean_synthetic_fixture_and_flags_pii_and_bad_label() -> None:
    cases = load_cases(SYNTHETIC_FIXTURE)
    assert len(cases) == 3
    errors = validate_cases(cases)
    assert errors == []

    bad_cases = [
        {
            "id": "bad_1",
            "text": "Call 9876543210 right now",  # unredacted 10-digit Indian mobile number
            "language": "en",
            "channel": "sms",
            "label": "maybe",  # invalid label
            "labeler_id": "v1",
            "source_type": "sms",
        }
    ]
    bad_errors = validate_cases(bad_cases)
    assert any("label" in e.lower() for e in bad_errors)
    assert any("pii" in e.lower() or "phone" in e.lower() for e in bad_errors)


def test_task_g_runner_refuses_missing_file_under_200_cases_or_under_3_labelers(tmp_path: Path) -> None:
    # 1. Missing file refused
    with pytest.raises(HumanBlindGateError, match="does not exist"):
        run_human_blind_eval(tmp_path / "missing.yaml")

    # 2. Fewer than 200 cases refused
    with pytest.raises(HumanBlindGateError, match="200"):
        run_human_blind_eval(SYNTHETIC_FIXTURE)

    # 3. 200 cases but only 2 distinct labelers refused
    two_labelers = tmp_path / "two_labelers.yaml"
    rows = [
        {
            "id": f"syn_{i}",
            "text": "Urgent KYC update share OTP now" if i % 2 == 0 else "Meeting at 5pm today",
            "language": "en",
            "channel": "whatsapp",
            "label": "scam" if i % 2 == 0 else "legit",
            "labeler_id": f"vol_{i % 2}",
            "source_type": "synthetic_test_only",
        }
        for i in range(200)
    ]
    two_labelers.write_text(yaml.safe_dump({"cases": rows}), encoding="utf-8")
    with pytest.raises(HumanBlindGateError, match="3 distinct labelers"):
        run_human_blind_eval(two_labelers)


def test_task_g_runner_computes_per_language_recall_fpr_and_confusion_matrix_when_gates_met(
    tmp_path: Path,
) -> None:
    # Purely synthetic structural test batch to verify runner math (NOT human-blind results!)
    valid_path = tmp_path / "synthetic_200_batch.yaml"
    rows = [
        {
            "id": f"syn_{i}",
            "text": "Urgent KYC update share OTP now" if i % 2 == 0 else "Family dinner at 8pm tonight",
            "language": "en" if i < 100 else "hi",
            "channel": "whatsapp",
            "label": "scam" if i % 2 == 0 else "legit",
            "labeler_id": f"vol_{i % 3}",
            "source_type": "synthetic_test_only",
        }
        for i in range(200)
    ]
    valid_path.write_text(yaml.safe_dump({"cases": rows}), encoding="utf-8")
    report = run_human_blind_eval(valid_path)

    assert report["total_cases"] == 200
    assert report["distinct_labelers"] == 3
    assert set(report["confusion_matrix"].keys()) == {"tp", "fp", "tn", "fn"}
    assert "en" in report["by_language"] and "hi" in report["by_language"]
    assert "recall" in report["by_language"]["en"]
    assert "fpr" in report["by_language"]["en"]
