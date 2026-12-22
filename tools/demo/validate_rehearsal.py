"""Automated Kavach demo rehearsal validator (Task 6).

Checks demo docs, synthetic bill PNG validity, preflight health, live backend/frontend
(/en and /ta), recorded verification results for all 4 demo moves, and all 7 backup artefacts.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

REQUIRED_DOCS = ("docs/DEMO_7MIN.md", "docs/DEMO_LLM_TRUTH.md")
REQUIRED_MOVES = (
    "move_a_scam_en",
    "move_b_genuine_otp",
    "move_c_screenshot_upload",
    "move_d_tamil_listen_share",
)
REQUIRED_BACKUPS = (
    "backup_01_preflight.png",
    "backup_02_move_a_scam_pause.png",
    "backup_03_move_b_otp_calm.png",
    "backup_04_move_c_screenshot_failsafe.png",
    "backup_05_move_d_tamil_share.png",
    "backup_06_check_llm_toggle.png",
    "backup_07_demo_recording.mp4",
)


def _default_http_get(url: str) -> dict[str, Any]:
    try:
        r = httpx.get(url, timeout=5.0)
        return {"ok": r.status_code == 200, "status_code": r.status_code, "url": url}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "status_code": None, "url": url, "error": f"{type(exc).__name__}: {exc}"}


def validate_demo_rehearsal(
    *,
    repo_root: Path | None = None,
    api_base: str = "http://127.0.0.1:8000",
    web_base: str = "http://127.0.0.1:3000",
    http_get_fn: Callable[[str], dict[str, Any]] | None = None,
    preflight_fn: Callable[[], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    from tools.demo.preflight import collect_preflight_state

    root = repo_root or REPO_ROOT
    get_fn = http_get_fn or _default_http_get
    pf_fn = preflight_fn or (lambda: collect_preflight_state(api_base=api_base, repo_root=root))

    # 1. Docs present
    missing_docs = [d for d in REQUIRED_DOCS if not (root / d).exists()]
    docs_present = len(missing_docs) == 0

    # 2. Synthetic PNG exists & valid
    bill_path = root / "demo_assets" / "synthetic_demo_bill.png"
    bill_valid = False
    bill_info: dict[str, Any] = {"exists": bill_path.exists()}
    if bill_path.exists():
        try:
            with Image.open(bill_path) as im:
                im.verify()
            with Image.open(bill_path) as im2:
                bill_valid = im2.format == "PNG" and im2.size[0] > 0 and im2.size[1] > 0
                bill_info = {"exists": True, "format": im2.format, "size": list(im2.size)}
        except Exception as exc:  # noqa: BLE001
            bill_info["error"] = f"{type(exc).__name__}: {exc}"

    # 3. Preflight + backend + frontend (/en, /ta)
    pf_state = pf_fn()
    preflight_ok = bool((pf_state.get("api_health") or {}).get("ok"))
    backend_res = get_fn(f"{api_base.rstrip('/')}/health")
    fe_en_res = get_fn(f"{web_base.rstrip('/')}/en")
    fe_ta_res = get_fn(f"{web_base.rstrip('/')}/ta")

    # 4. Recorded 4 demo moves
    moves_file = root / "demo_assets" / "backups" / "demo_moves_verification.json"
    recorded_moves: list[str] = []
    if moves_file.exists():
        try:
            mdata = json.loads(moves_file.read_text(encoding="utf-8"))
            recorded_moves = sorted((mdata.get("moves") or {}).keys())
        except Exception:  # noqa: BLE001
            recorded_moves = []
    missing_moves = [m for m in REQUIRED_MOVES if m not in recorded_moves]
    all_four_moves_recorded = len(missing_moves) == 0

    # 5. All 7 required backup artefacts exist and are non-empty
    backup_dir = root / "demo_assets" / "backups"
    missing_backups = [
        b for b in REQUIRED_BACKUPS if not (backup_dir / b).exists() or (backup_dir / b).stat().st_size == 0
    ]
    all_seven_backups_present = len(missing_backups) == 0

    checks = {
        "docs_present": docs_present,
        "synthetic_bill_valid": bill_valid,
        "preflight_ok": preflight_ok,
        "backend_ok": bool(backend_res.get("ok")),
        "frontend_en_ok": bool(fe_en_res.get("ok")),
        "frontend_ta_ok": bool(fe_ta_res.get("ok")),
        "all_four_moves_recorded": all_four_moves_recorded,
        "all_seven_backups_present": all_seven_backups_present,
    }

    return {
        "all_passed": all(checks.values()),
        "checks": checks,
        "details": {
            "missing_docs": missing_docs,
            "synthetic_bill": bill_info,
            "backend": backend_res,
            "frontend_en": fe_en_res,
            "frontend_ta": fe_ta_res,
            "missing_moves": missing_moves,
            "missing_backups": missing_backups,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate Kavach live demo rehearsal readiness.")
    parser.add_argument("--api-base", default="http://127.0.0.1:8000")
    parser.add_argument("--web-base", default="http://127.0.0.1:3000")
    args = parser.parse_args()
    report = validate_demo_rehearsal(api_base=args.api_base, web_base=args.web_base)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if not report["all_passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
