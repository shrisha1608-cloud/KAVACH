"""Authentication, RBAC, OTP dev adapter, and salted hashing utilities for Kavach."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import secrets
import time
from typing import Any

from fastapi import Depends, HTTPException, Request

from kavach.config import DEV_OTP_CODE, ENVIRONMENT, HASH_SALT, JWT_SECRET, JWT_TTL_SECONDS

logger = logging.getLogger("kavach.auth")

ALLOWED_ROLES = {"guardian", "operator", "admin"}
MAX_OTP_ATTEMPTS = 5
_OTP_STORE: dict[str, tuple[str, str, float, int]] = {}  # phone_hash -> (code, role, expires_at, failed_attempts)
_REVOKED_JTIS: set[str] = set()


def hash_identifier(value: str, salt: str | None = None) -> str:
    """Return salted SHA-256 hex digest for phone numbers or UPI IDs."""
    s = HASH_SALT if salt is None else salt
    cleaned = (value or "").strip().lower()
    return hashlib.sha256(f"{s}:{cleaned}".encode("utf-8")).hexdigest()


def redact_phone(phone: str) -> str:
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(digits) <= 4:
        return "****"
    return f"******{digits[-4:]}"


def redact_upi(vpa: str) -> str:
    if "@" not in vpa:
        return "***"
    user, handle = vpa.split("@", 1)
    prefix = user[:2] if len(user) >= 2 else "*"
    return f"{prefix}***@{handle}"


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    pad = "=" * ((4 - len(segment) % 4) % 4)
    return base64.urlsafe_b64decode(segment + pad)


def issue_jwt(subject_hash: str, role: str, display_name: str = "") -> str:
    if role not in ALLOWED_ROLES:
        raise ValueError(f"Unsupported role: {role}")
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": subject_hash,
        "role": role,
        "name": display_name,
        "jti": secrets.token_urlsafe(12),
        "iat": now,
        "exp": now + JWT_TTL_SECONDS,
    }
    h_b64 = _b64url(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    p_b64 = _b64url(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    sig = hmac.new(JWT_SECRET.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{h_b64}.{p_b64}.{_b64url(sig)}"


def verify_jwt(token: str) -> dict[str, Any]:
    parts = (token or "").split(".")
    if len(parts) != 3:
        raise HTTPException(status_code=401, detail="Invalid session token.")
    h_b64, p_b64, sig_b64 = parts
    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    expected = hmac.new(JWT_SECRET.encode("utf-8"), signing_input, hashlib.sha256).digest()
    if not hmac.compare_digest(expected, _b64url_decode(sig_b64)):
        raise HTTPException(status_code=401, detail="Invalid session signature.")
    payload = json.loads(_b64url_decode(p_b64).decode("utf-8"))
    if payload.get("jti") in _REVOKED_JTIS:
        raise HTTPException(status_code=401, detail="Session has been revoked.")
    if int(payload.get("exp", 0)) < int(time.time()):
        raise HTTPException(status_code=401, detail="Session expired.")
    return dict(payload)


def revoke_jwt(token: str) -> None:
    try:
        payload = verify_jwt(token)
        jti = payload.get("jti")
        if isinstance(jti, str):
            _REVOKED_JTIS.add(jti)
    except HTTPException:
        pass


def request_otp(phone: str, role: str = "guardian") -> dict[str, str]:
    """Generate a 6-digit OTP; in development mode, log to console instead of sending SMS."""
    if role not in ALLOWED_ROLES:
        raise HTTPException(status_code=400, detail="Invalid role.")
    phone_hash = hash_identifier(phone)
    code = DEV_OTP_CODE if ENVIRONMENT == "development" else f"{secrets.randbelow(900000) + 100000}"
    _OTP_STORE[phone_hash] = (code, role, time.time() + 300, 0)
    if ENVIRONMENT == "development":
        logger.info("DEV OTP for %s (role=%s): %s", redact_phone(phone), role, code)
    return {"status": "sent", "phone_redacted": redact_phone(phone)}


def verify_otp(phone: str, code: str, display_name: str = "") -> dict[str, str]:
    phone_hash = hash_identifier(phone)
    record = _OTP_STORE.get(phone_hash)
    if not record:
        raise HTTPException(status_code=401, detail="OTP not requested or expired.")
    expected_code, role, expires_at, attempts = record
    if time.time() > expires_at:
        _OTP_STORE.pop(phone_hash, None)
        raise HTTPException(status_code=401, detail="Invalid or expired OTP.")
    if not hmac.compare_digest(expected_code, (code or "").strip()):
        attempts += 1
        if attempts >= MAX_OTP_ATTEMPTS:
            _OTP_STORE.pop(phone_hash, None)
            raise HTTPException(status_code=429, detail="Too many failed OTP attempts. Request a new code.")
        _OTP_STORE[phone_hash] = (expected_code, role, expires_at, attempts)
        raise HTTPException(status_code=401, detail="Invalid or expired OTP.")
    _OTP_STORE.pop(phone_hash, None)
    token = issue_jwt(phone_hash, role=role, display_name=display_name or redact_phone(phone))
    return {"access_token": token, "token_type": "bearer", "role": role}


def get_current_actor(request: Request) -> dict[str, Any]:
    auth_header = request.headers.get("Authorization", "")
    token = ""
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
    elif "kavach_session" in request.cookies:
        token = request.cookies["kavach_session"]
    if not token:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return verify_jwt(token)


def require_role(*roles: str):
    def _dep(actor: dict[str, Any] = Depends(get_current_actor)) -> dict[str, Any]:
        if actor.get("role") not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions.")
        return actor

    return _dep
