"""Background worker entrypoint stub (Redis/RQ queue wired in M3)."""

from __future__ import annotations

from kavach.config import REDIS_URL, configure_logging

logger = configure_logging()


def main() -> None:
    logger.info("Kavach worker ready (redis=%s)", REDIS_URL)


if __name__ == "__main__":
    main()
