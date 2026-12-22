"""Task 6 TDD test for tools/demo/validate_rehearsal.py."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image


def test_validate_rehearsal_passes_when_all_assets_and_services_healthy(tmp_path: Path) -> None:
    from tools.demo.validate_rehearsal import validate_demo_rehearsal

    # Build a minimal valid fixture repo tree in tmp_path
    (tmp_path / "docs").mkdir(parents=True)
    (tmp_path / "docs" / "DEMO_7MIN.md").write_text("# Demo", encoding="utf-8")
    (tmp_path / "docs" / "DEMO_LLM_TRUTH.md").write_text("# Truth", encoding="utf-8")
    (tmp_path / "demo_assets" / "backups").mkdir(parents=True)
    Image.new("RGB", (100, 100), "white").save(tmp_path / "demo_assets" / "synthetic_demo_bill.png")

    for name in (
        "backup_01_preflight.png",
        "backup_02_move_a_scam_pause.png",
        "backup_03_move_b_otp_calm.png",
        "backup_04_move_c_screenshot_failsafe.png",
        "backup_05_move_d_tamil_share.png",
        "backup_06_check_llm_toggle.png",
        "backup_07_demo_recording.mp4",
    ):
        (tmp_path / "demo_assets" / "backups" / name).write_bytes(b"nonempty")

    (tmp_path / "demo_assets" / "backups" / "demo_moves_verification.json").write_text(
        json.dumps(
            {
                "moves": {
                    "move_a_scam_en": {"verdict_badge": "Pause: verify first"},
                    "move_b_genuine_otp": {"result_tone": "calm"},
                    "move_c_screenshot_upload": {"verdict_badge": "Pause: verify first"},
                    "move_d_tamil_listen_share": {"share_modal_opened": True},
                }
            }
        ),
        encoding="utf-8",
    )

    report = validate_demo_rehearsal(
        repo_root=tmp_path,
        http_get_fn=lambda url: {"ok": True, "status_code": 200, "url": url},
        preflight_fn=lambda: {"api_health": {"ok": True}, "components": {"rules": {"active": True}}},
    )
    assert report["all_passed"] is True
    assert report["checks"]["docs_present"] is True
    assert report["checks"]["synthetic_bill_valid"] is True
    assert report["checks"]["preflight_ok"] is True
    assert report["checks"]["frontend_en_ok"] is True
    assert report["checks"]["frontend_ta_ok"] is True
    assert report["checks"]["all_four_moves_recorded"] is True
    assert report["checks"]["all_seven_backups_present"] is True


def test_validate_rehearsal_fails_when_required_backup_missing(tmp_path: Path) -> None:
    from tools.demo.validate_rehearsal import validate_demo_rehearsal

    report = validate_demo_rehearsal(
        repo_root=tmp_path,
        http_get_fn=lambda url: {"ok": False, "status_code": None, "url": url, "error": "down"},
        preflight_fn=lambda: {"api_health": {"ok": False}},
    )
    assert report["all_passed"] is False
    assert report["checks"]["docs_present"] is False
    assert report["checks"]["all_seven_backups_present"] is False
