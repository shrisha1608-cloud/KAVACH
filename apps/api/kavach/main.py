"""FastAPI application entrypoint for Kavach."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict
from typing import Any

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from kavach import __version__
from kavach.auth import (
    get_current_actor,
    request_otp,
    require_role,
    revoke_jwt,
    verify_otp,
)
from kavach.channels.simulator import run_check_pipeline
from kavach.checks.registry_access import load_registry_access
from kavach.config import (
    CORS_ORIGINS,
    ENVIRONMENT,
    configure_logging,
    validate_startup_config,
)
from kavach.db.session import init_db
from kavach.intake.normalise import InputType

logger = configure_logging()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    for warning in validate_startup_config():
        logger.warning(warning)
    init_db()
    yield


app = FastAPI(title="Kavach API", version=__version__, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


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
    household_id: str = "hh_sim"


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "kavach", "version": __version__, "env": ENVIRONMENT}


@app.post("/auth/otp/request")
def auth_otp_request(payload: OtpRequestPayload) -> dict[str, str]:
    return request_otp(payload.phone, role=payload.role)


@app.post("/auth/otp/verify")
def auth_otp_verify(payload: OtpVerifyPayload) -> dict[str, str]:
    return verify_otp(payload.phone, payload.code, display_name=payload.display_name)


@app.post("/auth/logout")
def auth_logout(request: Request, _actor: dict[str, Any] = Depends(get_current_actor)) -> dict[str, str]:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        revoke_jwt(auth_header[7:].strip())
    return {"status": "logged_out"}


@app.post("/simulate/message")
def simulate_message(payload: SimulateMessagePayload) -> dict[str, Any]:
    return run_check_pipeline(
        text=payload.text,
        input_type=payload.input_type,
        filename=payload.filename,
        reply_lang=payload.reply_lang,
        household_id=payload.household_id,
    )


@app.get("/admin/registry-access")
def admin_registry_access(
    _actor: dict[str, Any] = Depends(require_role("admin")),
) -> dict[str, Any]:
    entries = {k: asdict(v) for k, v in load_registry_access().items()}
    return {"count": len(entries), "registries": entries}
