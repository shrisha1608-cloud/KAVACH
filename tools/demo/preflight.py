"""Live demo preflight checker for Kavach.

Reads actual runtime configuration, API health, rule count, active providers,
present locale bundles, and exact git commit — never hardcoded.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
API_DIR = REPO_ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))


def _default_api_health(api_base: str) -> dict[str, Any]:
    url = f"{api_base.rstrip('/')}/health"
    try:
        resp = httpx.get(url, timeout=3.0)
        body: Any
        try:
            body = resp.json()
        except Exception:
            body = resp.text[:200]
        return {"ok": resp.status_code == 200, "url": url, "status_code": resp.status_code, "body": body}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "url": url, "status_code": None, "error": f"{type(exc).__name__}: {exc}"}


def _read_git_info(repo_root: Path) -> dict[str, str]:
    def _run_git(args: list[str]) -> str:
        try:
            res = subprocess.run(
                ["git", *args],
                cwd=str(repo_root),
                capture_output=True,
                text=True,
                timeout=3,
                check=False,
            )
            return res.stdout.strip() if res.returncode == 0 else "unknown"
        except Exception:  # noqa: BLE001
            return "unknown"

    return {
        "branch": _run_git(["branch", "--show-current"]),
        "commit": _run_git(["rev-parse", "--short", "HEAD"]),
    }


def _count_scam_rules(rules_path: Path) -> int:
    if not rules_path.exists():
        return 0
    data = yaml.safe_load(rules_path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and isinstance(data.get("rules"), list):
        return len(data["rules"])
    if isinstance(data, list):
        return len(data)
    return 0


def collect_preflight_state(
    *,
    api_base: str = "http://127.0.0.1:8000",
    repo_root: Path | None = None,
    api_health_fn: Callable[[str], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    from kavach import config as cfg
    from kavach.extract import entities as ent_mod
    from kavach.llm import client as llm_client

    root = repo_root or REPO_ROOT
    health_check = api_health_fn or _default_api_health
    rules_file = cfg.RULES_DIR / "scam_rules.yaml"
    rule_count = _count_scam_rules(rules_file)

    messages_dir = root / "apps" / "web" / "messages"
    locales_present = sorted(p.stem for p in messages_dir.glob("*.json")) if messages_dir.exists() else []

    return {
        "git": _read_git_info(root),
        "environment": cfg.ENVIRONMENT,
        "api_health": health_check(api_base),
        "components": {
            "rules": {
                "active": rules_file.exists() and rule_count > 0,
                "path": str(rules_file.relative_to(root)) if rules_file.is_relative_to(root) else str(rules_file),
                "rule_count": rule_count,
            },
            "normalizer": {
                "active": callable(getattr(ent_mod, "normalise_obfuscation", None)),
                "function": "kavach.extract.entities.normalise_obfuscation",
            },
            "ocr_provider": cfg.OCR_PROVIDER,
            "asr_provider": cfg.ASR_PROVIDER,
            "tts_provider": cfg.TTS_PROVIDER,
            "llm": {
                "provider": cfg.LLM_PROVIDER,
                "enabled": cfg.LLM_PROVIDER != "fake",
                "model": llm_client.LLM_MODEL,
                "ollama_host": llm_client.OLLAMA_HOST,
            },
        },
        "locales_present": locales_present,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Kavach live demo preflight inspector.")
    parser.add_argument("--api-base", default="http://127.0.0.1:8000", help="FastAPI base URL")
    args = parser.parse_args()
    state = collect_preflight_state(api_base=args.api_base)
    print(json.dumps(state, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
