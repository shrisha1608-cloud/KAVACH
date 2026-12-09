"""Temporary media storage with strict 24-hour TTL expiry."""

from __future__ import annotations

import secrets
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from kavach.config import MAX_UPLOAD_BYTES, MEDIA_DIR, MEDIA_TTL_HOURS


@dataclass(frozen=True)
class StoredMedia:
    media_key: str
    path: Path
    size_bytes: int
    expires_at: datetime


def save_temp_media(
    data: bytes,
    *,
    extension: str = ".bin",
    base_dir: Path | None = None,
    ttl_hours: int | None = None,
) -> StoredMedia:
    """Save uploaded media to temp storage with size cap and 24h expiry metadata."""
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError(f"Media exceeds maximum upload size of {MAX_UPLOAD_BYTES} bytes.")
    root = base_dir or MEDIA_DIR
    root.mkdir(parents=True, exist_ok=True)
    safe_ext = extension if extension.startswith(".") else f".{extension}"
    key = f"med_{secrets.token_hex(8)}{safe_ext}"
    target = root / key
    target.write_bytes(data)
    hours = MEDIA_TTL_HOURS if ttl_hours is None else ttl_hours
    expires = datetime.now(timezone.utc) + timedelta(hours=hours)
    return StoredMedia(media_key=key, path=target, size_bytes=len(data), expires_at=expires)


def purge_expired_media(
    *,
    base_dir: Path | None = None,
    ttl_hours: int | None = None,
    now_ts: float | None = None,
) -> list[str]:
    """Delete any temporary media files older than ttl_hours (default 24h). Returns deleted filenames."""
    root = base_dir or MEDIA_DIR
    if not root.exists():
        return []
    hours = MEDIA_TTL_HOURS if ttl_hours is None else ttl_hours
    cutoff = (time.time() if now_ts is None else now_ts) - (hours * 3600)
    deleted: list[str] = []
    for item in root.iterdir():
        if item.is_file() and item.stat().st_mtime <= cutoff:
            item.unlink(missing_ok=True)
            deleted.append(item.name)
    return deleted
