"""Background worker entrypoint with periodic 24-hour temporary media expiry."""

from __future__ import annotations

import os
import time
from pathlib import Path

from kavach.config import REDIS_URL, configure_logging
from kavach.intake.media import purge_expired_media

logger = configure_logging()
MEDIA_PURGE_INTERVAL_SECONDS = int(os.getenv("KAVACH_MEDIA_PURGE_INTERVAL_SECONDS", "3600"))


def run_media_purge_once(*, base_dir: Path | None = None, ttl_hours: int | None = None) -> list[str]:
    """Run one expiry pass over temporary uploaded media and log deleted count."""
    deleted = purge_expired_media(base_dir=base_dir, ttl_hours=ttl_hours)
    if deleted:
        logger.info("Purged %d expired temporary media file(s).", len(deleted))
    return deleted


def main() -> None:
    logger.info("Kavach worker ready (redis=%s, purge_interval=%ds)", REDIS_URL, MEDIA_PURGE_INTERVAL_SECONDS)
    while True:
        run_media_purge_once()
        time.sleep(max(60, MEDIA_PURGE_INTERVAL_SECONDS))


if __name__ == "__main__":
    main()
