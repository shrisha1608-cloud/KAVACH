"""Model-independent LLM client for Kavach (fake | ollama | openai_compat) with telemetry, retries & prompt isolation."""

from __future__ import annotations

import json
import logging
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Literal

from kavach.config import LLM_PROVIDER
from kavach.llm.json_parse import parse_llm_json

logger = logging.getLogger("kavach.llm")

OLLAMA_HOST = os.getenv("KAVACH_OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
LLM_MODEL = os.getenv("KAVACH_LLM_MODEL", "qwen2.5:3b")
VISION_MODEL = os.getenv("KAVACH_VISION_MODEL", "gemma4:e4b")
EMBED_MODEL = os.getenv("KAVACH_EMBED_MODEL", "qwen3-embedding:0.6b")
LLM_KEEP_ALIVE = os.getenv("KAVACH_LLM_KEEP_ALIVE", "30m")
LLM_TIMEOUT_SECONDS = float(os.getenv("KAVACH_LLM_TIMEOUT_SECONDS", "12.0"))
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


@dataclass(frozen=True)
class LLMCallResult:
    text: str
    provider: str
    model: str
    invoked: bool
    json_valid: bool
    latency_ms: float
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    retries: int = 0
    trace_id: str = ""
    error_kind: str | None = None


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


def _single_request_with_usage(
    prompt: str,
    *,
    active_provider: str,
    active_model: str,
    num_predict: int,
    num_ctx: int,
    req_timeout: float,
    json_schema: dict[str, Any] | None = None,
) -> tuple[str, int | None, int | None]:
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
        usage = body.get("usage") or {}
        pt = usage.get("prompt_tokens")
        ct = usage.get("completion_tokens")
        return (
            str(body["choices"][0]["message"]["content"]),
            int(pt) if isinstance(pt, int) else None,
            int(ct) if isinstance(ct, int) else None,
        )

    ollama_payload: dict[str, Any] = {
        "model": active_model,
        "messages": [{"role": "user", "content": prompt}],
        "format": json_schema if json_schema is not None else "json",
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
    pt = body.get("prompt_eval_count")
    ct = body.get("eval_count")
    return (
        str(body.get("message", {}).get("content", "")),
        int(pt) if isinstance(pt, int) else None,
        int(ct) if isinstance(ct, int) else None,
    )


def _single_request(
    prompt: str,
    *,
    active_provider: str,
    active_model: str,
    num_predict: int,
    num_ctx: int,
    req_timeout: float,
) -> str:
    text, _, _ = _single_request_with_usage(
        prompt,
        active_provider=active_provider,
        active_model=active_model,
        num_predict=num_predict,
        num_ctx=num_ctx,
        req_timeout=req_timeout,
    )
    return text


def generate_json_with_telemetry(
    prompt: str,
    *,
    model: str | None = None,
    provider: str | None = None,
    num_predict: int = 240,
    num_ctx: int = 2048,
    timeout: float | None = None,
    max_retries: int = 1,
    json_schema: dict[str, Any] | None = None,
) -> LLMCallResult:
    """Invoke configured LLM provider with temperature=0, JSON mode, bounded retry, and full telemetry."""
    active_provider = (provider or LLM_PROVIDER).strip().lower()
    active_model = model or LLM_MODEL
    req_timeout = LLM_TIMEOUT_SECONDS if timeout is None else timeout
    trace_id = f"trc_{secrets.token_hex(4)}"

    if active_provider == "fake":
        raise UpstreamProviderError("Fake provider uses deterministic templates.", kind="provider_disabled")

    attempts = max(1, max_retries + 1)
    last_exc: UpstreamProviderError | None = None
    t0 = time.perf_counter()
    with _CONCURRENCY:
        for attempt_idx in range(attempts):
            try:
                text, pt, ct = _single_request_with_usage(
                    prompt,
                    active_provider=active_provider,
                    active_model=active_model,
                    num_predict=num_predict,
                    num_ctx=num_ctx,
                    req_timeout=req_timeout,
                    json_schema=json_schema,
                )
                latency_ms = round((time.perf_counter() - t0) * 1000, 2)
                json_valid = True
                try:
                    parse_llm_json(text)
                except ValueError:
                    json_valid = False
                logger.info(
                    "llm_call trace=%s provider=%s model=%s latency_ms=%.1f json_valid=%s tokens=%s/%s retries=%d",
                    trace_id,
                    active_provider,
                    active_model,
                    latency_ms,
                    json_valid,
                    pt,
                    ct,
                    attempt_idx,
                )
                return LLMCallResult(
                    text=text,
                    provider=active_provider,
                    model=active_model,
                    invoked=True,
                    json_valid=json_valid,
                    latency_ms=latency_ms,
                    prompt_tokens=pt,
                    completion_tokens=ct,
                    retries=attempt_idx,
                    trace_id=trace_id,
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
    logger.warning(
        "llm_call_failed trace=%s provider=%s model=%s kind=%s",
        trace_id,
        active_provider,
        active_model,
        last_exc.kind,
    )
    raise last_exc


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
