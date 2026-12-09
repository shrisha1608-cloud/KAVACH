"""Model-independent LLM client for Kavach (fake | ollama | openai_compat)."""

from __future__ import annotations

import json
import logging
import os
import threading
import urllib.request
from typing import Any

from kavach.config import LLM_PROVIDER

logger = logging.getLogger("kavach.llm")

OLLAMA_HOST = os.getenv("KAVACH_OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
LLM_MODEL = os.getenv("KAVACH_LLM_MODEL", "qwen3:4b")
VISION_MODEL = os.getenv("KAVACH_VISION_MODEL", "gemma4:e4b")
EMBED_MODEL = os.getenv("KAVACH_EMBED_MODEL", "qwen3-embedding:0.6b")
LLM_KEEP_ALIVE = os.getenv("KAVACH_LLM_KEEP_ALIVE", "30m")
LLM_TIMEOUT_SECONDS = float(os.getenv("KAVACH_LLM_TIMEOUT_SECONDS", "6.0"))
OPENAI_BASE_URL = os.getenv("KAVACH_OPENAI_BASE_URL", "").strip().rstrip("/")
OPENAI_API_KEY = os.getenv("KAVACH_OPENAI_API_KEY", "").strip()

_CONCURRENCY = threading.BoundedSemaphore(2)


class UpstreamProviderError(RuntimeError):
    """Raised when an upstream LLM provider fails or times out."""


def list_pulled_ollama_models() -> list[str]:
    """Inspect local Ollama models via HTTP API; never crashes when Ollama is offline."""
    try:
        req = urllib.request.Request(f"{OLLAMA_HOST}/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return [str(m.get("name", "")) for m in data.get("models", []) if m.get("name")]
    except Exception:
        return []


def generate_json_text(
    prompt: str,
    *,
    model: str | None = None,
    provider: str | None = None,
    num_predict: int = 180,
    num_ctx: int = 2048,
    timeout: float | None = None,
) -> str:
    """Invoke the configured LLM provider with temperature=0 and strict JSON mode."""
    active_provider = (provider or LLM_PROVIDER).strip().lower()
    active_model = model or LLM_MODEL
    req_timeout = LLM_TIMEOUT_SECONDS if timeout is None else timeout

    if active_provider == "fake":
        raise UpstreamProviderError("Fake provider uses deterministic templates.")

    with _CONCURRENCY:
        if active_provider == "openai_compat":
            if not OPENAI_BASE_URL:
                raise UpstreamProviderError("KAVACH_OPENAI_BASE_URL is not configured.")
            payload: dict[str, Any] = {
                "model": active_model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
                "max_tokens": num_predict,
                "response_format": {"type": "json_object"},
            }
            headers = {"Content-Type": "application/json"}
            if OPENAI_API_KEY:
                headers["Authorization"] = f"Bearer {OPENAI_API_KEY}"
            req = urllib.request.Request(
                f"{OPENAI_BASE_URL}/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=req_timeout) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                return str(body["choices"][0]["message"]["content"])
            except Exception as exc:
                raise UpstreamProviderError(f"OpenAI-compatible request failed: {exc}") from exc

        # Default: Ollama HTTP API (no hard dependency on ollama SDK in offline CI)
        ollama_payload: dict[str, Any] = {
            "model": active_model,
            "messages": [{"role": "user", "content": prompt}],
            "format": "json",
            "stream": False,
            "keep_alive": LLM_KEEP_ALIVE,
            "options": {"temperature": 0, "num_predict": num_predict, "num_ctx": num_ctx},
        }
        if active_model.startswith("qwen3"):
            ollama_payload["think"] = False
        req = urllib.request.Request(
            f"{OLLAMA_HOST}/api/chat",
            data=json.dumps(ollama_payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=req_timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            return str(body.get("message", {}).get("content", ""))
        except Exception as exc:
            raise UpstreamProviderError(f"Ollama request failed: {exc}") from exc
