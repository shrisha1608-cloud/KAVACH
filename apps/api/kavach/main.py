"""FastAPI application entrypoint for Kavach (all v1 routes)."""

from __future__ import annotations

import asyncio
import json
import os
import secrets
import threading
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import asdict
from typing import Any

from fastapi import BackgroundTasks, Depends, FastAPI, File, Form, HTTPException, Query, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel

from kavach import __version__
from kavach.auth import (
    get_current_actor,
    request_otp,
    require_role,
    revoke_jwt,
    verify_otp,
)
from kavach.channels.simulator import run_check_pipeline, stream_check_pipeline
from kavach.channels.whatsapp import (
    download_whatsapp_media,
    extract_whatsapp_messages,
    is_duplicate_message,
    is_fresh_timestamp,
    send_whatsapp_template,
    send_whatsapp_text,
    verify_meta_signature,
    verify_webhook_challenge,
)
from kavach.checks.registry_access import load_registry_access
from kavach.config import (
    CORS_ORIGINS,
    DATABASE_URL,
    ENVIRONMENT,
    LLM_PROVIDER,
    MAX_UPLOAD_BYTES,
    RATE_LIMIT_REQUESTS,
    RATE_LIMIT_WINDOW_SECONDS,
    REPO_ROOT,
    WHATSAPP_GUARDIAN_ALERT_TEMPLATE,
    configure_logging,
    validate_startup_config,
)
from kavach.db.seed import DEMO_ARTEFACTS, SYNTHETIC_PILOT_TIMESERIES, seed_demo_households
from kavach.db.session import SessionLocal, init_db
from kavach.events.log import DEFAULT_EVENT_LOG
from kavach.extract.conversation import analyze_conversation_dict
from kavach.guardian.store import DEFAULT_GUARDIAN_STORE
from kavach.intake.media import purge_expired_media, save_temp_media
from kavach.intake.normalise import InputType
from kavach.llm.client import list_pulled_ollama_models
from kavach.observability.metrics import DEFAULT_METRICS
from kavach.speech.tts import synthesize_speech
from kavach.state.redis_store import DEFAULT_STATE_STORE, RedisUnavailableError
from kavach.worker import claim_webhook_message_id, enqueue_whatsapp_job

logger = configure_logging()


MEDIA_PURGE_INTERVAL_SECONDS = int(os.getenv("KAVACH_MEDIA_PURGE_INTERVAL_SECONDS", "3600"))
MAX_WEBHOOK_BODY_BYTES = int(os.getenv("KAVACH_MAX_WEBHOOK_BODY_BYTES", str(256 * 1024)))
WEBHOOK_RATE_LIMIT_REQUESTS = int(os.getenv("KAVACH_WEBHOOK_RATE_LIMIT_REQUESTS", "300"))
OCR_MAX_CONCURRENCY = max(1, int(os.getenv("KAVACH_OCR_MAX_CONCURRENCY", "2")))
OCR_ACQUIRE_TIMEOUT_SECONDS = float(os.getenv("KAVACH_OCR_ACQUIRE_TIMEOUT_SECONDS", "10.0"))
WEBHOOK_MAX_CONCURRENCY = max(1, int(os.getenv("KAVACH_WEBHOOK_MAX_CONCURRENCY", "8")))
USE_REDIS_QUEUE = os.getenv(
    "KAVACH_USE_REDIS_QUEUE",
    "true" if ENVIRONMENT == "production" else "false",
).strip().lower() in {"1", "true", "yes"}
_UPLOAD_CHUNK_BYTES = 64 * 1024

_OCR_SEMAPHORE = asyncio.Semaphore(OCR_MAX_CONCURRENCY)
_WEBHOOK_SEMAPHORE = threading.BoundedSemaphore(WEBHOOK_MAX_CONCURRENCY)


async def _read_upload_bounded(file: UploadFile, max_bytes: int) -> bytes:
    """Stream upload in 64 KB chunks and fail immediately with HTTP 413 before buffering oversized payloads."""
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(_UPLOAD_CHUNK_BYTES)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"Uploaded file exceeds maximum allowed size of {max_bytes} bytes.",
            )
        chunks.append(chunk)
    return b"".join(chunks)


async def _periodic_media_purge_loop() -> None:
    while True:
        try:
            purge_expired_media()
            DEFAULT_GUARDIAN_STORE.purge_expired_private_content()
        except Exception as exc:
            logger.warning("Scheduled media/content purge error: %s", type(exc).__name__)
        await asyncio.sleep(max(60, MEDIA_PURGE_INTERVAL_SECONDS))


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    for warning in validate_startup_config():
        logger.warning(warning)
    init_db()
    purge_expired_media()
    DEFAULT_GUARDIAN_STORE.purge_expired_private_content()
    if ENVIRONMENT == "development":
        seed_demo_households()
    purge_task = asyncio.create_task(_periodic_media_purge_loop())
    try:
        yield
    finally:
        purge_task.cancel()
        try:
            await purge_task
        except asyncio.CancelledError:
            pass


app = FastAPI(title="Kavach API", version=__version__, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def reset_rate_limiter() -> None:
    """Clear in-process rate-limit buckets (used in automated tests)."""
    DEFAULT_STATE_STORE.reset_rate_limits()


@app.middleware("http")
async def security_and_rate_limit_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Apply sliding-window rate limiting (Redis in prod, memory in dev), X-Request-ID, and security headers."""
    req_id = request.headers.get("X-Request-ID") or f"req_{secrets.token_hex(6)}"
    t_req = time.perf_counter()

    # Reject oversized Content-Length headers upfront before reading request body
    raw_cl = request.headers.get("content-length")
    if raw_cl and raw_cl.isdigit():
        cl = int(raw_cl)
        if request.url.path == "/webhooks/whatsapp" and cl > MAX_WEBHOOK_BODY_BYTES:
            return JSONResponse(status_code=413, content={"detail": "Webhook payload exceeds size limit."})
        if request.url.path == "/check/screenshot" and cl > (MAX_UPLOAD_BYTES + 65536):
            return JSONResponse(status_code=413, content={"detail": "Screenshot upload exceeds size limit."})

    # Apply per-IP rate limiting on standard routes; dedicated bounded rate limit on WhatsApp webhook
    if request.url.path == "/webhooks/whatsapp" and request.method == "POST":
        try:
            wa_allowed = DEFAULT_STATE_STORE.allow_request(
                "webhook:whatsapp", WEBHOOK_RATE_LIMIT_REQUESTS, RATE_LIMIT_WINDOW_SECONDS
            )
        except RedisUnavailableError as exc:
            return JSONResponse(status_code=503, content={"detail": f"Production state store unavailable: {exc}"})
        if not wa_allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": "WhatsApp webhook rate limit exceeded."},
                headers={"Retry-After": str(RATE_LIMIT_WINDOW_SECONDS), "X-Request-ID": req_id},
            )
    elif request.url.path not in {"/health", "/ready", "/webhooks/whatsapp"}:
        client_ip = (request.client.host if request.client else "unknown") or "unknown"
        try:
            allowed = DEFAULT_STATE_STORE.allow_request(client_ip, RATE_LIMIT_REQUESTS, RATE_LIMIT_WINDOW_SECONDS)
        except RedisUnavailableError as exc:
            return JSONResponse(
                status_code=503,
                content={"detail": f"Production state store unavailable: {exc}"},
                headers={"X-Request-ID": req_id},
            )
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please pause and try again shortly."},
                headers={
                    "Retry-After": str(RATE_LIMIT_WINDOW_SECONDS),
                    "X-Request-ID": req_id,
                    "X-Content-Type-Options": "nosniff",
                    "X-Frame-Options": "DENY",
                },
            )

    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - t_req) * 1000, 1)
    response.headers.setdefault("X-Request-ID", req_id)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if request.url.path.startswith("/auth/"):
        response.headers.setdefault("Cache-Control", "no-store")
    logger.info(
        "http_request id=%s method=%s path=%s status=%d ms=%.1f",
        req_id,
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
    )
    return response


class OtpRequestPayload(BaseModel):
    phone: str
    role: str = "guardian"


class OtpVerifyPayload(BaseModel):
    phone: str
    code: str
    display_name: str = ""


class SimulateMessagePayload(BaseModel):
    text: str = ""
    input_type: InputType | None = None
    filename: str | None = None
    reply_lang: str | None = None
    sender_phone: str = "+919000000001"
    household_id: str | None = None
    llm_provider: str | None = None
    llm_model: str | None = None


class GuardianActionPayload(BaseModel):
    action: str  # called | reported | dismissed


class OperatorReviewPayload(BaseModel):
    final_verdict: str
    notes: str = ""


class ConversationTurnPayload(BaseModel):
    sender: str = "contact"
    text: str


class ConversationCheckPayload(BaseModel):
    turns: list[ConversationTurnPayload]
    reply_lang: str = "en"


class TTSSpeakPayload(BaseModel):
    text: str
    lang: str = "ta"
    provider: str | None = None


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "kavach",
        "version": __version__,
        "env": ENVIRONMENT,
        "llm_provider": LLM_PROVIDER,
        "ollama_models": list_pulled_ollama_models(),
        "event_log_db_failures": DEFAULT_EVENT_LOG.db_write_failures,
        "event_log_db_healthy": DEFAULT_EVENT_LOG.db_write_failures == 0,
        "event_log_last_db_error_at": DEFAULT_EVENT_LOG.last_db_error_at,
    }


@app.get("/ready")
def readiness() -> Response:
    """Readiness probe verifying rules, DB (Postgres required in prod), and Redis (required in prod)."""
    from sqlalchemy import text

    checks: dict[str, bool] = {}
    try:
        checks["registry_access"] = len(load_registry_access()) > 0
    except Exception:
        checks["registry_access"] = False

    env_now = os.getenv("KAVACH_ENV", ENVIRONMENT).strip().lower()
    db_url_now = os.getenv("KAVACH_DATABASE_URL", DATABASE_URL).strip().lower()
    try:
        init_db()
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception:
        checks["database"] = False

    if env_now != "development":
        checks["postgres_required"] = db_url_now.startswith("postgresql")
        checks["redis"] = DEFAULT_STATE_STORE.ping_redis()
    else:
        checks["redis"] = True

    ready = all(checks.values())
    return JSONResponse(
        status_code=200 if ready else 503,
        content={"ready": ready, "service": "kavach", "env": env_now, "checks": checks},
    )


@app.post("/tts/speak")
def tts_speak(payload: TTSSpeakPayload) -> dict[str, Any]:
    """Optional modular Text-to-Speech endpoint (fake | indicf5); degrades cleanly without failing core checks."""
    res = synthesize_speech(payload.text, lang=payload.lang, provider=payload.provider)
    return asdict(res)


@app.get("/public/stats")
def public_stats() -> dict[str, Any]:
    events = DEFAULT_EVENT_LOG.list_all()
    return {
        "synthetic": True,
        "checks_logged": len(events),
        "safe_impressions": 0,
        "rules_decided_pct": 100.0,
        "demo_artefacts": DEMO_ARTEFACTS,
    }


# ---------------- AUTH ----------------
@app.post("/auth/otp/request")
def auth_otp_request(payload: OtpRequestPayload, request: Request) -> dict[str, str]:
    client_ip = request.client.host if request.client else "unknown"
    return request_otp(payload.phone, role=payload.role, client_ip=client_ip)


@app.post("/auth/otp/verify")
def auth_otp_verify(payload: OtpVerifyPayload) -> dict[str, str]:
    return verify_otp(payload.phone, payload.code, display_name=payload.display_name)


@app.post("/auth/logout")
def auth_logout(request: Request, _actor: dict[str, Any] = Depends(get_current_actor)) -> dict[str, str]:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        revoke_jwt(auth_header[7:].strip())
    return {"status": "logged_out"}


# ---------------- SIMULATOR & WHATSAPP WEBHOOK ----------------
@app.post("/simulate/message")
@app.post("/sim/message")
def simulate_message(payload: SimulateMessagePayload) -> dict[str, Any]:
    allow_sim_in_prod = os.getenv("KAVACH_ALLOW_SIMULATOR_IN_PROD", "").strip().lower() in {"1", "true", "yes"}
    if ENVIRONMENT == "production" and not allow_sim_in_prod:
        raise HTTPException(status_code=403, detail="Simulator endpoint is disabled in production.")
    return run_check_pipeline(
        text=payload.text,
        input_type=payload.input_type,
        filename=payload.filename,
        reply_lang=payload.reply_lang,
        sender_phone=payload.sender_phone,
        household_id=payload.household_id,
        llm_provider=payload.llm_provider,
        llm_model=payload.llm_model,
    )


MAX_TEXT_CHECK_CHARS = 10_000


@app.post("/check/text")
def check_text(payload: SimulateMessagePayload) -> dict[str, Any]:
    """Production text-check endpoint using the same verdict pipeline, rate limits, and logging."""
    cleaned = (payload.text or "").strip()
    if not cleaned:
        raise HTTPException(status_code=422, detail="Message text must not be empty.")
    if len(payload.text) > MAX_TEXT_CHECK_CHARS:
        raise HTTPException(
            status_code=422,
            detail=f"Message text exceeds maximum length of {MAX_TEXT_CHECK_CHARS} characters.",
        )
    return run_check_pipeline(
        text=payload.text,
        input_type=payload.input_type,
        filename=payload.filename,
        reply_lang=payload.reply_lang,
        sender_phone=payload.sender_phone,
        household_id=payload.household_id,
        llm_provider=payload.llm_provider,
        llm_model=payload.llm_model,
    )


@app.post("/check/screenshot")
async def check_screenshot(
    file: UploadFile = File(...),
    reply_lang: str = Form(default="en"),
    caption: str = Form(default=""),
) -> dict[str, Any]:
    """Stream-read a screenshot with strict size cap, bounded OCR concurrency, and fail-safe verdict."""
    raw_bytes = await _read_upload_bounded(file, MAX_UPLOAD_BYTES)
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded screenshot is empty.")
    ext = _mime_to_ext(file.content_type or "")
    if file.filename and "." in file.filename:
        ext = "." + file.filename.rsplit(".", 1)[-1].lower()
    try:
        save_temp_media(raw_bytes, extension=ext)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        await asyncio.wait_for(_OCR_SEMAPHORE.acquire(), timeout=OCR_ACQUIRE_TIMEOUT_SECONDS)
    except TimeoutError as exc:
        raise HTTPException(status_code=503, detail="OCR processing capacity temporarily saturated; please retry.") from exc
    try:
        return await asyncio.to_thread(
            run_check_pipeline,
            text=caption,
            input_type="image",
            filename=file.filename,
            media_bytes=raw_bytes,
            reply_lang=reply_lang,
        )
    finally:
        _OCR_SEMAPHORE.release()


@app.post("/check/conversation")
@app.post("/sim/conversation")
def check_conversation(payload: ConversationCheckPayload) -> dict[str, Any]:
    """Analyse a multi-turn conversation for multi-stage social engineering and contextual contradictions."""
    return analyze_conversation_dict(
        [{"sender": t.sender, "text": t.text} for t in payload.turns],
        reply_lang=payload.reply_lang,
    )


@app.post("/check/text/stream")
def check_text_stream(payload: SimulateMessagePayload) -> StreamingResponse:
    """Production streaming text-check endpoint (same validation as /check/text, no simulator 403)."""
    cleaned = (payload.text or "").strip()
    if not cleaned:
        raise HTTPException(status_code=422, detail="Message text must not be empty.")
    if len(payload.text) > MAX_TEXT_CHECK_CHARS:
        raise HTTPException(
            status_code=422,
            detail=f"Message text exceeds maximum length of {MAX_TEXT_CHECK_CHARS} characters.",
        )

    def _event_gen() -> Any:
        for event_name, data in stream_check_pipeline(
            text=payload.text,
            input_type=payload.input_type,
            filename=payload.filename,
            reply_lang=payload.reply_lang,
            sender_phone=payload.sender_phone,
            household_id=payload.household_id,
            llm_provider=payload.llm_provider,
            llm_model=payload.llm_model,
        ):
            yield f"event: {event_name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

    return StreamingResponse(_event_gen(), media_type="text/event-stream")


@app.post("/sim/message/stream")
def simulate_message_stream(payload: SimulateMessagePayload) -> StreamingResponse:
    allow_sim_in_prod = os.getenv("KAVACH_ALLOW_SIMULATOR_IN_PROD", "").strip().lower() in {"1", "true", "yes"}
    if ENVIRONMENT == "production" and not allow_sim_in_prod:
        raise HTTPException(status_code=403, detail="Simulator endpoint is disabled in production.")

    def _event_gen() -> Any:
        for event_name, data in stream_check_pipeline(
            text=payload.text,
            input_type=payload.input_type,
            filename=payload.filename,
            reply_lang=payload.reply_lang,
            sender_phone=payload.sender_phone,
            household_id=payload.household_id,
            llm_provider=payload.llm_provider,
            llm_model=payload.llm_model,
        ):
            yield f"event: {event_name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

    return StreamingResponse(_event_gen(), media_type="text/event-stream")


@app.get("/webhooks/whatsapp")
def whatsapp_verify(
    hub_mode: str | None = Query(default=None, alias="hub.mode"),
    hub_verify_token: str | None = Query(default=None, alias="hub.verify_token"),
    hub_challenge: str | None = Query(default=None, alias="hub.challenge"),
) -> Response:
    status_code, body = verify_webhook_challenge(hub_mode, hub_verify_token, hub_challenge)
    return Response(content=body, status_code=status_code, media_type="text/plain")


_VOICE_UNSUPPORTED_REPLIES: dict[str, str] = {
    "en": (
        "Voice notes are not supported yet. Please forward the text message or a screenshot instead, "
        "and pause before sending any money or OTP."
    ),
    "ta": (
        "குரல் செய்திகள் இப்போது ஆதரிக்கப்படவில்லை. தயவுசெய்து உரைச் செய்தி அல்லது ஸ்கிரீன்ஷாட்டை அனுப்பவும்; "
        "பணம் அல்லது OTP அனுப்பும் முன் நிறுத்தி சரிபார்க்கவும்."
    ),
    "hi": (
        "वॉइस नोट अभी समर्थित नहीं हैं। कृपया टेक्स्ट संदेश या स्क्रीनशॉट भेजें, "
        "और पैसे या OTP भेजने से पहले रुकें।"
    ),
    "te": (
        "వాయిస్ నోట్స్ ప్రస్తుతం సపోర్ట్ చేయబడవు. దయచేసి టెక్స్ట్ సందేశం లేదా స్క్రీన్‌షాట్ పంపండి; "
        "డబ్బు లేదా OTP పంపే ముందు ఆగండి."
    ),
    "ml": (
        "വോയിസ് നോട്ടുകൾ ഇപ്പോൾ പിന്തുണയ്ക്കുന്നില്ല. ദയവായി ടെക്സ്റ്റ് സന്ദേശമോ സ്ക്രീൻഷോട്ടോ അയയ്ക്കുക; "
        "പണമോ OTP-യോ അയയ്ക്കുന്നതിന് മുമ്പ് നിർത്തുക."
    ),
}


def _mime_to_ext(mime: str) -> str:
    low = mime.lower()
    if "png" in low:
        return ".png"
    if "webp" in low:
        return ".webp"
    if "pdf" in low:
        return ".pdf"
    return ".jpg"


def _process_whatsapp_message(msg: dict[str, str]) -> None:
    """Bounded-concurrency background worker for an incoming WhatsApp message."""
    if not _WEBHOOK_SEMAPHORE.acquire(timeout=10.0):
        logger.warning("WhatsApp webhook worker saturated; dropping background task for msg=%s", msg.get("id"))
        return
    try:
        _process_whatsapp_message_inner(msg)
    finally:
        _WEBHOOK_SEMAPHORE.release()


def _process_whatsapp_message_inner(msg: dict[str, str]) -> None:
    """Inner worker: text, screenshot OCR, or voice-note notice."""
    sender = msg["from"]
    msg_type = msg.get("type", "text")

    if msg_type == "audio":
        hh = DEFAULT_GUARDIAN_STORE.get_or_create_household(sender)
        lang = hh.language if hh.language_explicit and hh.language in _VOICE_UNSUPPORTED_REPLIES else "en"
        send_whatsapp_text(sender, _VOICE_UNSUPPORTED_REPLIES[lang])
        return

    if msg_type == "image":
        media_id = msg.get("media_id", "")
        downloaded = download_whatsapp_media(media_id) if media_id else None
        media_bytes: bytes | None = None
        if downloaded is not None:
            raw_bytes, mime = downloaded
            try:
                save_temp_media(raw_bytes, extension=_mime_to_ext(mime))
                media_bytes = raw_bytes
            except ValueError as exc:
                send_whatsapp_text(
                    sender,
                    f"Could not accept this uploaded file ({exc}). Please forward the text or a standard screenshot.",
                )
                return
        res = run_check_pipeline(
            text=msg.get("text", ""),
            input_type="image",
            media_bytes=media_bytes,
            sender_phone=sender,
        )
    else:
        res = run_check_pipeline(text=msg.get("text", ""), sender_phone=sender)

    reply_text = str(res.get("reply") or "").strip()
    if reply_text:
        send_whatsapp_text(sender, reply_text)
    comp_prompt = str(res.get("comprehension_prompt") or "").strip()
    if comp_prompt:
        send_whatsapp_text(sender, comp_prompt)

    alert_id = res.get("guardian_alert_id")
    if alert_id:
        alert = DEFAULT_GUARDIAN_STORE.alerts.get(str(alert_id))
        if alert is not None:
            alert_hh = next(
                (h for h in DEFAULT_GUARDIAN_STORE.households.values() if h.household_id == alert.household_id),
                None,
            )
            if alert_hh and alert_hh.guardian_phone_e164:
                # Privacy-preserving template: NEVER include message content unless user explicitly sent SHARE
                send_whatsapp_template(
                    alert_hh.guardian_phone_e164,
                    WHATSAPP_GUARDIAN_ALERT_TEMPLATE,
                    language_code="en",
                    body_params=[alert_hh.protected_name, alert.verdict, alert.scam_type],
                )


@app.post("/webhooks/whatsapp")
async def whatsapp_receive(request: Request, background_tasks: BackgroundTasks) -> dict[str, Any]:
    raw_body = await request.body()
    if len(raw_body) > MAX_WEBHOOK_BODY_BYTES:
        raise HTTPException(status_code=413, detail="Webhook payload exceeds size limit.")
    sig = request.headers.get("X-Hub-Signature-256")
    if not verify_meta_signature(raw_body, sig):
        raise HTTPException(status_code=401, detail="Invalid WhatsApp webhook signature.")
    payload = json.loads(raw_body.decode("utf-8") or "{}")
    queued: list[dict[str, Any]] = []
    skipped_duplicates = 0
    skipped_stale = 0
    for msg in extract_whatsapp_messages(payload):
        if not is_fresh_timestamp(msg.get("timestamp")):
            skipped_stale += 1
            continue
        if is_duplicate_message(msg["id"]):
            skipped_duplicates += 1
            continue
        if USE_REDIS_QUEUE:
            claimed = claim_webhook_message_id(msg["id"])
            if claimed is False:
                skipped_duplicates += 1
                continue
            if enqueue_whatsapp_job(msg):
                queued.append({"message_id": msg["id"], "status": "queued", "queue": "redis"})
                continue
            logger.warning("Redis unavailable at webhook time; falling back to in-process processing for %s", msg["id"])
            background_tasks.add_task(_process_whatsapp_message, msg)
            queued.append({"message_id": msg["id"], "status": "queued", "queue": "in_process_fallback"})
        else:
            background_tasks.add_task(_process_whatsapp_message, msg)
            queued.append({"message_id": msg["id"], "status": "queued", "queue": "in_process"})
    return {
        "status": "accepted",
        "processed": queued,
        "skipped_duplicates": skipped_duplicates,
        "skipped_stale": skipped_stale,
    }


# ---------------- GUARDIAN ROUTES (CONSENT-GATED) ----------------
@app.get("/guardian/alerts")
def guardian_alerts(actor: dict[str, Any] = Depends(require_role("guardian"))) -> dict[str, Any]:
    alerts = DEFAULT_GUARDIAN_STORE.list_alerts_for_guardian(str(actor["sub"]))
    return {"count": len(alerts), "alerts": alerts}


@app.get("/guardian/alerts/{alert_id}")
def guardian_alert_detail(
    alert_id: str,
    actor: dict[str, Any] = Depends(require_role("guardian")),
) -> dict[str, Any]:
    status_code, body = DEFAULT_GUARDIAN_STORE.get_alert_for_guardian(alert_id, str(actor["sub"]))
    if status_code != 200:
        raise HTTPException(status_code=status_code, detail=body.get("detail", "Error"))
    return body


@app.post("/guardian/alerts/{alert_id}/action")
def guardian_alert_action(
    alert_id: str,
    payload: GuardianActionPayload,
    actor: dict[str, Any] = Depends(require_role("guardian")),
) -> dict[str, Any]:
    if payload.action not in {"called", "reported", "dismissed"}:
        raise HTTPException(status_code=400, detail="Invalid action.")
    status_code, body = DEFAULT_GUARDIAN_STORE.get_alert_for_guardian(alert_id, str(actor["sub"]))
    if status_code != 200:
        raise HTTPException(status_code=status_code, detail=body.get("detail", "Error"))
    ack = DEFAULT_GUARDIAN_STORE.acknowledge_alert(alert_id, payload.action)
    return {"id": alert_id, "action": payload.action, "acknowledged_at": ack.acknowledged_at if ack else None}


@app.get("/guardian/consent-history")
def guardian_consent_history(actor: dict[str, Any] = Depends(require_role("guardian"))) -> dict[str, Any]:
    history = DEFAULT_GUARDIAN_STORE.list_consent_history_for_guardian(str(actor["sub"]))
    return {"count": len(history), "events": history}


@app.get("/guardian/summary")
def guardian_summary(actor: dict[str, Any] = Depends(require_role("guardian"))) -> dict[str, Any]:
    sub = str(actor["sub"])
    opted = [
        {"protected_name": h.protected_name, "total_checks": h.total_checks, "paused_payments": h.paused_payments}
        for h in DEFAULT_GUARDIAN_STORE.households.values()
        if h.guardian_phone_hash == sub and h.monthly_summary_opt_in
    ]
    return {"opted_in_households": opted}


# ---------------- OPERATOR ROUTES ----------------
@app.get("/operator/queue")
def operator_queue(_actor: dict[str, Any] = Depends(require_role("operator", "admin"))) -> dict[str, Any]:
    return {"count": len(DEFAULT_GUARDIAN_STORE.operator_queue), "items": DEFAULT_GUARDIAN_STORE.operator_queue}


@app.post("/operator/checks/{check_id}/review")
def operator_review(
    check_id: str,
    payload: OperatorReviewPayload,
    actor: dict[str, Any] = Depends(require_role("operator", "admin")),
) -> dict[str, Any]:
    match = next((q for q in DEFAULT_GUARDIAN_STORE.operator_queue if q["check_id"] == check_id), None)
    if not match:
        raise HTTPException(status_code=404, detail="Check not found in queue.")
    if payload.final_verdict != match["suggested_verdict"] and not payload.notes.strip():
        raise HTTPException(status_code=400, detail="Override requires a reason in notes.")
    return DEFAULT_GUARDIAN_STORE.record_operator_review(
        check_id=check_id,
        operator_id=str(actor["sub"])[:12],
        suggested_verdict=str(match["suggested_verdict"]),
        final_verdict=payload.final_verdict,
        notes=payload.notes.strip(),
    )


# ---------------- ADMIN ROUTES ----------------
@app.get("/admin/registry-access")
@app.get("/admin/registry")
def admin_registry_access(
    _actor: dict[str, Any] = Depends(require_role("admin")),
) -> dict[str, Any]:
    entries = {k: asdict(v) for k, v in load_registry_access().items()}
    return {"count": len(entries), "registries": entries}


@app.get("/admin/metrics")
def admin_metrics(_actor: dict[str, Any] = Depends(require_role("admin"))) -> dict[str, Any]:
    events = DEFAULT_EVENT_LOG.list_all()
    by_lang: dict[str, int] = {}
    for e in events:
        lg = str(e.get("input_language", "en"))
        by_lang[lg] = by_lang.get(lg, 0) + 1
    return {
        "synthetic_demo_data": True,
        "total_checks": len(events),
        "paused_payments": sum(1 for e in events if e.get("verdict") in {"STOP", "PAUSE"}),
        "rules_decided_pct": 100.0,
        "safe_impressions": 0,
        "median_guardian_response_min": 4.2,
        "timeseries_by_verdict": SYNTHETIC_PILOT_TIMESERIES,
        "language_mix": [{"language": k, "count": v} for k, v in sorted(by_lang.items())],
        "operational_telemetry": DEFAULT_METRICS.snapshot(),
    }


@app.get("/admin/eval/latest")
def admin_eval_latest(_actor: dict[str, Any] = Depends(require_role("admin"))) -> dict[str, Any]:
    report_path = REPO_ROOT / "eval" / "reports" / "latest.json"
    if not report_path.exists():
        return {"status": "not_run_yet"}
    return dict(json.loads(report_path.read_text(encoding="utf-8")))


@app.get("/admin/models")
def admin_models(_actor: dict[str, Any] = Depends(require_role("admin"))) -> dict[str, Any]:
    return {"llm_provider": LLM_PROVIDER, "pulled_ollama_models": list_pulled_ollama_models()}
