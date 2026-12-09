"""Real Ollama model benchmark for Kavach explain & judge slots (skips unpulled models cleanly)."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
API_DIR = REPO_ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from kavach.llm.client import UpstreamProviderError, generate_json_text, list_pulled_ollama_models  # noqa: E402
from kavach.llm.json_parse import parse_llm_json  # noqa: E402
from kavach.providers.base import EvidenceRecord  # noqa: E402
from kavach.safety.validator import contains_banned_word  # noqa: E402

CANDIDATE_MODELS = ["qwen3:4b", "qwen2.5:3b", "gemma4:e4b", "phi4-mini"]
SAMPLE_EVIDENCE = EvidenceRecord(
    verdict="STOP",
    scam_type="investment_scam",
    checked=["sebi_valid_handle: failed", "scam_rule:guaranteed_returns: failed"],
    not_checked=["SEBI Check (https://siportal.sebi.gov.in/intermediary/sebi-check)"],
    required_links=["https://siportal.sebi.gov.in/intermediary/sebi-check"],
    reasons=["Claims SEBI registration without @valid UPI handle", "Promises 3% daily returns"],
)


def run_benchmark() -> None:
    pulled = list_pulled_ollama_models()
    explain_tpl = (API_DIR / "kavach" / "llm" / "prompts" / "explain.txt").read_text(encoding="utf-8")
    ev_json = json.dumps(SAMPLE_EVIDENCE.__dict__, ensure_ascii=False)

    rows: list[dict[str, Any]] = []
    for model in CANDIDATE_MODELS:
        if model not in pulled:
            rows.append({"model": model, "status": "not_pulled_locally"})
            continue
        prompt = explain_tpl.replace("{LANG}", "English").replace("{JSON}", ev_json)
        t0 = time.perf_counter()
        try:
            raw = generate_json_text(prompt, model=model, provider="ollama", num_predict=100, timeout=35.0)
            ms = round((time.perf_counter() - t0) * 1000, 1)
            parsed = parse_llm_json(raw)
            exp = str(parsed.get("explanation", "")).strip()
            banned = contains_banned_word(exp) is not None
            rows.append({
                "model": model,
                "status": "measured",
                "latency_ms": ms,
                "json_valid": True,
                "banned_word": banned,
                "sample_output": exp[:140],
            })
        except (UpstreamProviderError, ValueError) as exc:
            rows.append({"model": model, "status": f"error:{exc}"})

    md = [
        "# Kavach — Local Ollama Model Benchmark (`docs/MODEL_BENCHMARK.md`)",
        "",
        f"- **Pulled Ollama models detected:** `{', '.join(pulled) if pulled else 'none (Ollama offline)'}`",
        "- **Hardware:** Local CPU (`Intel Core i5-1334U`, `15.65 GB` RAM, no discrete GPU)",
        "",
        "| Candidate Model | Status | Explain Latency (ms) | Valid JSON | Banned Word | Notes |",
        "| --- | --- | :---: | :---: | :---: | --- |",
    ]
    for r in rows:
        md.append(
            f"| `{r['model']}` | `{r['status']}` | {r.get('latency_ms', '—')} | "
            f"{r.get('json_valid', '—')} | {r.get('banned_word', '—')} | {r.get('sample_output', 'Skipped (not pulled)')} |"
        )
    out = REPO_ROOT / "docs" / "MODEL_BENCHMARK.md"
    out.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    run_benchmark()
