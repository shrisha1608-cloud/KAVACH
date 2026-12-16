"""P1 Infrastructure & OCR edge-case verification: malformed/truncated images, disguised APKs, CI & compose checks."""

from __future__ import annotations

from pathlib import Path

import pytest
from kavach.channels.simulator import run_check_pipeline
from kavach.events.log import InMemoryEventLog
from kavach.guardian.store import GuardianStore
from kavach.intake.media import save_temp_media
from kavach.intake.ocr import read_image_text


def test_malformed_and_truncated_png_and_jpeg_fail_safely_to_pause() -> None:
    corrupted_inputs = [
        b"\x89PNG\r\n\x1a\n\x00\x00\x00truncated_garbage",
        b"\xff\xd8\xff\xe0\x00\x10JFIF_corrupted_bytes",
        b"RIFF\x00\x00\x00\x00WEBP_broken_payload",
    ]
    for raw in corrupted_inputs:
        ocr = read_image_text(raw)
        assert ocr.low_confidence is True
        res = run_check_pipeline(
            input_type="image",
            media_bytes=raw,
            guardian_store=GuardianStore(),
            event_log=InMemoryEventLog(),
        )
        assert res["verdict"] == "PAUSE", f"Malformed image must fail safe to PAUSE, got {res['verdict']}"
        assert res["verdict"] != "NO_MONEY_OR_DATA_REQUEST"
        assert "1930" in res["recommended_next_action"]


def test_upload_policy_rejects_disguised_apk_and_unsupported_extensions(tmp_path: Path) -> None:
    disguised = b"PK\x03\x04\x14\x00\x00\x00AndroidManifest.xmlclasses.dex"
    with pytest.raises(ValueError, match="APK"):
        save_temp_media(disguised, extension=".png", base_dir=tmp_path)
    for bad_ext in (".exe", ".sh", ".bat", ".apk"):
        with pytest.raises(ValueError, match="Unsupported"):
            save_temp_media(b"payload", extension=bad_ext, base_dir=tmp_path)


def test_ci_workflow_triggers_on_feat_and_fix_and_runs_docker_smoke() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    ci_text = (repo_root / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert '"feat/**"' in ci_text
    assert '"fix/**"' in ci_text
    assert "docker-smoke" in ci_text
    assert "docker compose up -d" in ci_text
    assert "/ready" in ci_text
