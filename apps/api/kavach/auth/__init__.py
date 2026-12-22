"""Authentication, RBAC, OTP dev adapter, and salted hashing utilities for Kavach."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import secrets
import time
from typing import Any

import httpx
from fastapi import Depends, HTTPException, Request

from kavach.config import (
    ADMIN_PHONES,
    DEV_OTP_CODE,
    ENVIRONMENT,
    HASH_SALT,
    JWT_SECRET,
    JWT_TTL_SECONDS,
    OPERATOR_PHONES,
    OTP_SENDER_URL,
    PHONE_ENCRYPTION_KEY,
)
from kavach.state.redis_store import DEFAULT_STATE_STORE

logger = logging.getLogger("kavach.auth")

ALLOWED_ROLES = {"guardian", "operator", "admin"}
MAX_OTP_ATTEMPTS = 5
OTP_SENDER_CONFIGURED = bool(OTP_SENDER_URL)
OTP_HTTP_TIMEOUT_SECONDS = float(os.getenv("KAVACH_OTP_TIMEOUT_SECONDS", "5.0"))
OTP_HTTP_MAX_ATTEMPTS = 2
OTP_PHONE_RATE_LIMIT = int(os.getenv("KAVACH_OTP_PHONE_RATE_LIMIT", "5"))
OTP_IP_RATE_LIMIT = int(os.getenv("KAVACH_OTP_IP_RATE_LIMIT", "20"))
OTP_RATE_WINDOW_SECONDS = int(os.getenv("KAVACH_OTP_RATE_WINDOW_SECONDS", "300"))
_OTP_HTTP_TRANSPORT: httpx.BaseTransport | None = None


def normalise_phone_e164(phone: str) -> str:
    """Normalise Indian and international phone numbers to E.164 format (+91XXXXXXXXXX) before hashing."""
    raw = (phone or "").strip()
    digits = "".join(ch for ch in raw if ch.isdigit())
    if not digits:
        return raw.lower()
    if len(digits) == 10 and digits[0] in "6789":
        return f"+91{digits}"
    if len(digits) == 11 and digits.startswith("0") and digits[1] in "6789":
        return f"+91{digits[1:]}"
    if len(digits) == 12 and digits.startswith("91") and digits[2] in "6789":
        return f"+{digits}"
    if raw.startswith("+"):
        return f"+{digits}"
    return f"+{digits}"


def hash_identifier(value: str, salt: str | None = None) -> str:
    """Return salted SHA-256 hex digest for phone numbers (E.164-normalised) or UPI IDs."""
    s = HASH_SALT if salt is None else salt
    raw = (value or "").strip()
    # Normalise phone-like values to E.164 so +9198..., 9198..., 098..., 98... hash identically
    if "@" not in raw and sum(ch.isdigit() for ch in raw) >= 10:
        cleaned = normalise_phone_e164(raw).lower()
    else:
        cleaned = raw.lower()
    return hashlib.sha256(f"{s}:{cleaned}".encode("utf-8")).hexdigest()


_ENC_PREFIX = "enc:v1:"


def _derive_stream_and_mac_keys(secret: str) -> tuple[bytes, bytes]:
    raw = secret.encode("utf-8")
    enc_key = hashlib.sha256(b"kavach-at-rest-enc-v1:" + raw).digest()
    mac_key = hashlib.sha256(b"kavach-at-rest-mac-v1:" + raw).digest()
    return enc_key, mac_key


def _xor_keystream(data: bytes, enc_key: bytes, nonce: bytes) -> bytes:
    out = bytearray(len(data))
    counter = 0
    pos = 0
    while pos < len(data):
        block = hashlib.sha256(enc_key + nonce + counter.to_bytes(4, "big")).digest()
        chunk = data[pos : pos + len(block)]
        for i, b in enumerate(chunk):
            out[pos + i] = b ^ block[i]
        pos += len(chunk)
        counter += 1
    return bytes(out)


def encrypt_at_rest(plaintext: str | None, *, key: str | None = None) -> str | None:
    """Encrypt sensitive outbound contact values (e.g. guardian phone_e164) with encrypt-then-MAC (SHA-256 CTR + HMAC-SHA256)."""
    if plaintext is None:
        return None
    if plaintext == "" or plaintext.startswith(_ENC_PREFIX):
        return plaintext
    enc_key, mac_key = _derive_stream_and_mac_keys(PHONE_ENCRYPTION_KEY if key is None else key)
    nonce = secrets.token_bytes(16)
    ct = _xor_keystream(plaintext.encode("utf-8"), enc_key, nonce)
    tag = hmac.new(mac_key, b"v1:" + nonce + ct, hashlib.sha256).digest()
    token = base64.urlsafe_b64encode(nonce + ct + tag).decode("ascii")
    return f"{_ENC_PREFIX}{token}"


def decrypt_at_rest(ciphertext: str | None, *, key: str | None = None) -> str | None:
    """Decrypt values encrypted by encrypt_at_rest(); passes through legacy plaintext values cleanly."""
    if ciphertext is None or not ciphertext.startswith(_ENC_PREFIX):
        return ciphertext
    enc_key, mac_key = _derive_stream_and_mac_keys(PHONE_ENCRYPTION_KEY if key is None else key)
    raw = base64.urlsafe_b64decode(ciphertext[len(_ENC_PREFIX) :].encode("ascii"))
    if len(raw) < 16 + 32:
        raise ValueError("Invalid encrypted payload.")
    nonce, ct, tag = raw[:16], raw[16:-32], raw[-32:]
    expected = hmac.new(mac_key, b"v1:" + nonce + ct, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected):
        raise ValueError("Encrypted payload integrity check failed.")
    return _xor_keystream(ct, enc_key, nonce).decode("utf-8")


ADMIN_PHONE_HASHES: set[str] = {hash_identifier(p) for p in ADMIN_PHONES}
OPERATOR_PHONE_HASHES: set[str] = {hash_identifier(p) for p in OPERATOR_PHONES}


def resolve_role_for_phone(phone: str) -> str:
    """Assign role strictly from server-side allowlists; never trust caller-supplied role."""
    p_hash = hash_identifier(phone)
    if p_hash in ADMIN_PHONE_HASHES:
        return "admin"
    if p_hash in OPERATOR_PHONE_HASHES:
        return "operator"
    return "guardian"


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
    if DEFAULT_STATE_STORE.is_jti_revoked(str(payload.get("jti", ""))):
        raise HTTPException(status_code=401, detail="Session has been revoked.")
    if int(payload.get("exp", 0)) < int(time.time()):
        raise HTTPException(status_code=401, detail="Session expired.")
    return dict(payload)


def revoke_jwt(token: str) -> None:
    try:
        payload = verify_jwt(token)
        jti = payload.get("jti")
        if isinstance(jti, str):
            DEFAULT_STATE_STORE.revoke_jti(jti, ttl_seconds=JWT_TTL_SECONDS)
    except HTTPException:
        pass


def _deliver_otp_http(phone_e164: str, code: str) -> None:
    """Deliver OTP via outbound HTTP POST to KAVACH_OTP_SENDER_URL with timeout and limited retry.

    Never logs the OTP code. Raises HTTPException(502/504) if delivery fails.
    """
    last_status: int | None = None
    timed_out = False
    client_kwargs: dict[str, Any] = {"timeout": OTP_HTTP_TIMEOUT_SECONDS}
    if _OTP_HTTP_TRANSPORT is not None:
        client_kwargs["transport"] = _OTP_HTTP_TRANSPORT

    with httpx.Client(**client_kwargs) as client:
        for _attempt in range(OTP_HTTP_MAX_ATTEMPTS):
            try:
                resp = client.post(
                    OTP_SENDER_URL,
                    json={"phone": phone_e164, "otp": code},
                )
            except httpx.TimeoutException:
                timed_out = True
                logger.warning("OTP delivery timed out for %s", redact_phone(phone_e164))
                continue
            except httpx.HTTPError as exc:
                logger.warning("OTP delivery transport error for %s: %s", redact_phone(phone_e164), type(exc).__name__)
                continue

            if 200 <= resp.status_code < 300:
                return
            last_status = resp.status_code
            logger.warning("OTP delivery failed for %s with status=%s", redact_phone(phone_e164), resp.status_code)
            if resp.status_code < 500:
                break

    if timed_out and last_status is None:
        raise HTTPException(status_code=504, detail="OTP delivery provider timed out.")
    raise HTTPException(status_code=502, detail="OTP delivery provider rejected or failed the request.")


def request_otp(phone: str, role: str = "guardian", *, client_ip: str | None = None) -> dict[str, str]:
    """Generate a 6-digit OTP; enforce per-phone/per-IP rate limits and deliver via HTTP in production."""
    _ = role  # Caller-supplied role is intentionally ignored for privilege-escalation prevention
    phone_hash = hash_identifier(phone)
    if not DEFAULT_STATE_STORE.allow_request(
        f"otp:phone:{phone_hash}",
        limit=OTP_PHONE_RATE_LIMIT,
        window_seconds=OTP_RATE_WINDOW_SECONDS,
    ):
        raise HTTPException(status_code=429, detail="Too many OTP requests for this phone number. Please try later.")
    if client_ip:
        if not DEFAULT_STATE_STORE.allow_request(
            f"otp:ip:{client_ip}",
            limit=OTP_IP_RATE_LIMIT,
            window_seconds=OTP_RATE_WINDOW_SECONDS,
        ):
            raise HTTPException(status_code=429, detail="Too many OTP requests from this IP address. Please try later.")
    assigned_role = resolve_role_for_phone(phone)
    if ENVIRONMENT != "development" and not (OTP_SENDER_CONFIGURED and OTP_SENDER_URL):
        raise HTTPException(
            status_code=503,
            detail="OTP delivery provider is not configured for production (set KAVACH_OTP_SENDER_URL).",
        )
    code = DEV_OTP_CODE if ENVIRONMENT == "development" else f"{secrets.randbelow(900000) + 100000}"
    if ENVIRONMENT != "development":
        _deliver_otp_http(normalise_phone_e164(phone), code)
    DEFAULT_STATE_STORE.set_otp(phone_hash, code, assigned_role, ttl_seconds=300, attempts=0)
    if ENVIRONMENT == "development":
        logger.info("DEV OTP for %s (role=%s): %s", redact_phone(phone), assigned_role, code)
    return {"status": "sent", "phone_redacted": redact_phone(phone), "role": assigned_role}


def verify_otp(phone: str, code: str, display_name: str = "") -> dict[str, str]:
    phone_hash = hash_identifier(phone)
    record = DEFAULT_STATE_STORE.get_otp(phone_hash)
    if not record:
        raise HTTPException(status_code=401, detail="OTP not requested or expired.")
    expected_code, role, expires_at, attempts = record
    if time.time() > expires_at:
        DEFAULT_STATE_STORE.delete_otp(phone_hash)
        raise HTTPException(status_code=401, detail="Invalid or expired OTP.")
    if not hmac.compare_digest(expected_code, (code or "").strip()):
        attempts += 1
        if attempts >= MAX_OTP_ATTEMPTS:
            DEFAULT_STATE_STORE.delete_otp(phone_hash)
            raise HTTPException(status_code=429, detail="Too many failed OTP attempts. Request a new code.")
        remaining = max(1, int(expires_at - time.time()))
        DEFAULT_STATE_STORE.set_otp(phone_hash, expected_code, role, ttl_seconds=remaining, attempts=attempts)
        raise HTTPException(status_code=401, detail="Invalid or expired OTP.")
    DEFAULT_STATE_STORE.delete_otp(phone_hash)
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
