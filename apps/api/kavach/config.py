"""Centralized environment configuration and structured JSON logging for Kavach."""

from __future__ import annotations

import logging
import os
import secrets
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv

_PARENTS = Path(__file__).resolve().parents
API_ROOT = _PARENTS[1]
REPO_ROOT = _PARENTS[3] if len(_PARENTS) > 3 else API_ROOT
RULES_DIR = API_ROOT / "rules"
ENV_PATH = REPO_ROOT / ".env"

load_dotenv(dotenv_path=ENV_PATH, override=False)


def _get_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _get_int(name: str, default: int, minimum: int | None = None) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        value = default
    else:
        value = int(raw.strip())
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {value}")
    return value


def _get_float(name: str, default: float, minimum: float | None = None) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        value = default
    else:
        value = float(raw.strip())
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {value}")
    return value


def _get_csv(name: str, default: list[str]) -> list[str]:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return list(default)
    return [item.strip() for item in raw.split(",") if item.strip()]


ENVIRONMENT = os.getenv("KAVACH_ENV", "production").strip().lower()
LOG_LEVEL = os.getenv("KAVACH_LOG_LEVEL", "INFO").strip().upper()

DATABASE_URL = os.getenv("KAVACH_DATABASE_URL", f"sqlite:///{REPO_ROOT / 'kavach_dev.db'}")
REDIS_URL = os.getenv("KAVACH_REDIS_URL", "redis://localhost:6379/0")

MEDIA_DIR = Path(os.getenv("KAVACH_MEDIA_DIR", str(REPO_ROOT / ".kavach_media")))
MEDIA_TTL_HOURS = _get_int("KAVACH_MEDIA_TTL_HOURS", 24, minimum=1)
PRIVATE_CONTENT_TTL_HOURS = _get_int("KAVACH_PRIVATE_CONTENT_TTL_HOURS", 24, minimum=1)
MAX_UPLOAD_BYTES = _get_int("KAVACH_MAX_UPLOAD_MB", 16, minimum=1) * 1024 * 1024

_FORBIDDEN_PROD_SECRETS = {
    "dev-secret",
    "change-me",
    "secret",
    "password",
    "kavach_dev_password",
    "dev-ephemeral-kavach-salt",
    "dev-verify-token",
    "dev-compose-secret-change-in-prod",
    "dev-compose-salt-change-in-prod",
    "compose-smoke-jwt-secret-change-in-prod",
    "compose-smoke-hash-salt-change-in-prod",
}
MIN_PROD_SECRET_LEN = 16


def validate_production_secret(name: str, value: str, *, env: str | None = None) -> str:
    """Reject empty, short, or known-default secrets when running in production."""
    active_env = ENVIRONMENT if env is None else env.strip().lower()
    cleaned = (value or "").strip()
    if active_env == "production":
        if not cleaned:
            raise RuntimeError(f"{name} must be set when KAVACH_ENV=production.")
        if cleaned.lower() in _FORBIDDEN_PROD_SECRETS or "change-in-prod" in cleaned.lower():
            raise RuntimeError(f"{name} must not use a known default or placeholder secret in production.")
        if len(cleaned) < MIN_PROD_SECRET_LEN:
            raise RuntimeError(f"{name} must be at least {MIN_PROD_SECRET_LEN} characters in production.")
    return cleaned


JWT_SECRET = os.getenv("KAVACH_JWT_SECRET", "").strip()
if not JWT_SECRET:
    if ENVIRONMENT == "production":
        raise RuntimeError("KAVACH_JWT_SECRET must be set when KAVACH_ENV=production.")
    JWT_SECRET = secrets.token_urlsafe(32)
else:
    validate_production_secret("KAVACH_JWT_SECRET", JWT_SECRET)

HASH_SALT = os.getenv("KAVACH_HASH_SALT", "").strip()
if not HASH_SALT:
    if ENVIRONMENT == "production":
        raise RuntimeError("KAVACH_HASH_SALT must be set when KAVACH_ENV=production.")
    HASH_SALT = "dev-ephemeral-kavach-salt"
else:
    validate_production_secret("KAVACH_HASH_SALT", HASH_SALT)

JWT_TTL_SECONDS = _get_int("KAVACH_JWT_TTL_SECONDS", 28800, minimum=60)
PHONE_ENCRYPTION_KEY = os.getenv("KAVACH_PHONE_ENCRYPTION_KEY", "").strip()
if not PHONE_ENCRYPTION_KEY:
    if ENVIRONMENT == "production":
        PHONE_ENCRYPTION_KEY = JWT_SECRET  # validated non-empty, >=16 chars in production
    else:
        PHONE_ENCRYPTION_KEY = f"dev-phone-enc:{HASH_SALT}"
else:
    validate_production_secret("KAVACH_PHONE_ENCRYPTION_KEY", PHONE_ENCRYPTION_KEY)
DEV_OTP_CODE = os.getenv("KAVACH_DEV_OTP_CODE", "123456").strip()
OTP_SENDER_URL = os.getenv("KAVACH_OTP_SENDER_URL", "").strip()
ADMIN_PHONES = _get_csv("KAVACH_ADMIN_PHONES", [])
OPERATOR_PHONES = _get_csv("KAVACH_OPERATOR_PHONES", [])

CORS_ORIGINS = _get_csv(
    "KAVACH_CORS_ORIGINS",
    ["http://localhost:3000", "http://127.0.0.1:3000"],
)
RATE_LIMIT_REQUESTS = _get_int("KAVACH_RATE_LIMIT_REQUESTS", 60, minimum=1)
RATE_LIMIT_WINDOW_SECONDS = _get_int("KAVACH_RATE_LIMIT_WINDOW_SECONDS", 60, minimum=1)

WHATSAPP_VERIFY_TOKEN = os.getenv("KAVACH_WHATSAPP_VERIFY_TOKEN", "dev-verify-token")
WHATSAPP_APP_SECRET = os.getenv("KAVACH_WHATSAPP_APP_SECRET", "")
WHATSAPP_ACCESS_TOKEN = os.getenv("KAVACH_WHATSAPP_ACCESS_TOKEN", "")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("KAVACH_WHATSAPP_PHONE_NUMBER_ID", "")
WHATSAPP_GUARDIAN_ALERT_TEMPLATE = os.getenv("KAVACH_WHATSAPP_GUARDIAN_TEMPLATE", "kavach_stop_alert")

SAFE_BROWSING_API_KEY = os.getenv("KAVACH_SAFE_BROWSING_API_KEY", "").strip()
CHECK_TIMEOUT_SECONDS = _get_float("KAVACH_CHECK_TIMEOUT_SECONDS", 2.0, minimum=0.1)

OCR_PROVIDER = os.getenv("KAVACH_OCR_PROVIDER", "fake").strip().lower()
ASR_PROVIDER = os.getenv("KAVACH_ASR_PROVIDER", "fake").strip().lower()
TTS_PROVIDER = os.getenv("KAVACH_TTS_PROVIDER", "fake").strip().lower()
LLM_PROVIDER = os.getenv("KAVACH_LLM_PROVIDER", "fake").strip().lower()


def configure_logging() -> logging.Logger:
    """Configure structured JSON logging once for Kavach."""
    root = logging.getLogger("kavach")
    if not root.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '{"time":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","message":"%(message)s"}'
        )
        handler.setFormatter(formatter)
        root.addHandler(handler)
    root.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))
    return root


def validate_startup_config() -> list[str]:
    """Validate startup security invariants; raise on production misconfiguration."""
    warnings: list[str] = []
    if not os.getenv("KAVACH_JWT_SECRET"):
        warnings.append("KAVACH_JWT_SECRET not set; using ephemeral dev secret.")
    if ENVIRONMENT == "production":
        if "*" in CORS_ORIGINS:
            raise RuntimeError("Wildcard CORS origin '*' is not permitted in production.")
        for origin in CORS_ORIGINS:
            host = (urlparse(origin).hostname or "").lower()
            if host in {"localhost", "127.0.0.1", "0.0.0.0"}:
                raise RuntimeError(f"Localhost CORS origin not permitted in production: {origin}")
    return warnings
