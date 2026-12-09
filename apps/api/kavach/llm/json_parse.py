"""Strict JSON parser for LLM responses (strips <think> blocks, markdown fences, trailing text)."""

from __future__ import annotations

import json
import re
from typing import Any

_THINK_RE = re.compile(r"<think>.*?</think>", flags=re.IGNORECASE | re.DOTALL)
_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", flags=re.IGNORECASE | re.DOTALL)


def parse_llm_json(raw: str) -> dict[str, Any]:
    """Extract and parse the first top-level JSON object from an LLM response."""
    if not raw or not raw.strip():
        raise ValueError("Empty LLM response.")

    cleaned = _THINK_RE.sub("", raw).strip()
    fence_match = _FENCE_RE.search(cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    start = cleaned.find("{")
    if start == -1:
        raise ValueError("No JSON object found in LLM response.")

    depth = 0
    in_str = False
    escape = False
    for idx in range(start, len(cleaned)):
        ch = cleaned[idx]
        if escape:
            escape = False
            continue
        if ch == "\\" and in_str:
            escape = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if in_str:
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                snippet = cleaned[start : idx + 1]
                obj = json.loads(snippet)
                if not isinstance(obj, dict):
                    raise ValueError("Top-level JSON value is not an object.")
                return obj

    raise ValueError("Unterminated JSON object in LLM response.")
