"""Optional Layer-2 LLM Safety Judge (gracefully skips when provider=fake or unavailable)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from kavach.llm.client import UpstreamProviderError, generate_json_text
from kavach.llm.json_parse import parse_llm_json
from kavach.providers.base import EvidenceRecord

_PROMPT_PATH = Path(__file__).resolve().parents[1] / "llm" / "prompts" / "judge.txt"


@dataclass(frozen=True)
class JudgeResult:
    checked: bool
    violation: bool
    reason: str = ""


def run_safety_judge(
    reply_text: str,
    evidence: EvidenceRecord,
    *,
    provider: str = "fake",
) -> JudgeResult:
    """Ask LLM judge whether reply adds ungrounded facts or implies safety."""
    if provider == "fake":
        return JudgeResult(checked=False, violation=False, reason="fake_provider")
    template = _PROMPT_PATH.read_text(encoding="utf-8")
    prompt = template.replace("{TEXT}", reply_text).replace(
        "{JSON}", json.dumps(asdict(evidence), ensure_ascii=False)
    )
    try:
        raw = generate_json_text(prompt, provider=provider, num_predict=80, timeout=4.0)
        parsed = parse_llm_json(raw)
        return JudgeResult(
            checked=True,
            violation=bool(parsed.get("violation", False)),
            reason=str(parsed.get("reason", "")),
        )
    except (UpstreamProviderError, ValueError) as exc:
        return JudgeResult(checked=False, violation=False, reason=f"judge_skipped:{exc}")
