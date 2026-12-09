"""Model-independent LLM client for Kavach (fake | ollama | openai_compat) with bounded retries & prompt isolation."""

from __future__ import annotations

import json
import logging
import os
import re
import threading
import urllib.error
import urllib.request
from typing import Any, Literal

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
_UNTRUSTED_TAG_RE = re.compile(r"</?untrusted_input>", re.IGNORECASE)

LLMErrorKind = Literal["timeout", "http_error", "malformed_json", "provider_disabled", "unknown"]


class UpstreamProviderError(RuntimeError):
    """Raised when an upstream LLM provider fails or times out."""

    def __init__(self, message: str, *, kind: LLMErrorKind = "unknown") -> None:
        super().__init__(message)
        self.kind: LLMErrorKind = kind


def wrap_untrusted_input(text: str) -> str:
    """Wrap user/OCR/ASR content in neutralised <untrusted_input> delimiters to resist prompt injection."""
    sanitised = _UNTRUSTED_TAG_RE.sub("", text or "")
    return f"<untrusted_input>\n{sanitised}\n</untrusted_input>"


def list_pulled_ollama_models() -> list[str]:
    """Inspect local Ollama models via HTTP API; never crashes when Ollama is offline."""
    try:
        req = urllib.request.Request(f"{OLLAMA_HOST}/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return [str(m.get("name", "")) for m in data.get("models", []) if m.get("name")]
    except Exception:
        return []


def _single_request(
    prompt: str,
    *,
    active_provider: str,
    active_model: str,
    num_predict: int,
    num_ctx: int,
    req_timeout: float,
) -> str:
    if active_provider == "openai_compat":
        if not OPENAI_BASE_URL:
            raise UpstreamProviderError("KAVACH_OPENAI_BASE_URL is not configured.", kind="provider_disabled")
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
        with urllib.request.urlopen(req, timeout=req_timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        return str(body["choices"][0]["message"]["content"])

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
    with urllib.request.urlopen(req, timeout=req_timeout) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    return str(body.get("message", {}).get("content", ""))


def generate_json_text(
    prompt: str,
    *,
    model: str | None = None,
    provider: str | None = None,
    num_predict: int = 180,
    num_ctx: int = 2048,
    timeout: float | None = None,
    max_retries: int = 1,
) -> str:
    """Invoke the configured LLM provider with temperature=0, strict JSON mode, and bounded retry."""
    active_provider = (provider or LLM_PROVIDER).strip().lower()
    active_model = model or LLM_MODEL
    req_timeout = LLM_TIMEOUT_SECONDS if timeout is None else timeout

    if active_provider == "fake":
        raise UpstreamProviderError("Fake provider uses deterministic templates.", kind="provider_disabled")

    attempts = max(1, max_retries + 1)
    last_exc: UpstreamProviderError | None = None
    with _CONCURRENCY:
        for _ in range(attempts):
            try:
                return _single_request(
                    prompt,
                    active_provider=active_provider,
                    active_model=active_model,
                    num_predict=num_predict,
                    num_ctx=num_ctx,
                    req_timeout=req_timeout,
                )
            except UpstreamProviderError as exc:
                last_exc = exc
                if exc.kind == "provider_disabled":
                    raise
            except TimeoutError as exc:
                last_exc = UpstreamProviderError(f"LLM request timed out after {req_timeout}s", kind="timeout")
                last_exc.__cause__ = exc
            except urllib.error.URLError as exc:
                kind: LLMErrorKind = "timeout" if isinstance(exc.reason, TimeoutError) else "http_error"
                last_exc = UpstreamProviderError(f"LLM transport failed: {exc}", kind=kind)
                last_exc.__cause__ = exc
            except (json.JSONDecodeError, KeyError, IndexError) as exc:
                last_exc = UpstreamProviderError(f"Malformed LLM envelope: {exc}", kind="malformed_json")
                last_exc.__cause__ = exc
            except Exception as exc:  # noqa: BLE001
                last_exc = UpstreamProviderError(f"LLM request failed: {exc}", kind="unknown")
                last_exc.__cause__ = exc

    assert last_exc is not None
    raise last_exc
