"""Redis-backed production state store (rate limits, webhook dedup, OTP store, revoked JTIs).

In-memory fallback is allowed ONLY when KAVACH_ENV=development.
In production, missing/unreachable Redis fails loud instead of silently degrading to per-process memory.
"""

from __future__ import annotations

import json
import os
import time
from collections import OrderedDict, defaultdict, deque
from typing import Any

from kavach.config import ENVIRONMENT, REDIS_URL

MAX_SEEN_MESSAGE_IDS = 10_000


class RedisUnavailableError(RuntimeError):
    """Raised when Redis is required (production) but unavailable."""


class KavachStateStore:
    """Unified Redis state backend with explicit development-only in-memory fallback."""

    def __init__(self, redis_client: Any | None = None) -> None:
        self._injected_client = redis_client
        self._client: Any | None = redis_client
        self._last_dev_redis_fail_ts: float = 0.0
        self._rate_buckets: dict[str, deque[float]] = defaultdict(deque)
        self._seen_msg_ids: OrderedDict[str, float] = OrderedDict()
        self._otp_store: dict[str, tuple[str, str, float, int]] = {}
        self._revoked_jtis: set[str] = set()

    def _current_env(self) -> str:
        return os.getenv("KAVACH_ENV", ENVIRONMENT).strip().lower()

    def _get_redis(self) -> Any | None:
        if self._injected_client is not None:
            return self._injected_client
        if self._client is not None:
            return self._client
        url = os.getenv("KAVACH_REDIS_URL", REDIS_URL).strip()
        if not url:
            if self._current_env() != "development":
                raise RedisUnavailableError("KAVACH_REDIS_URL is required in production.")
            return None
        if self._current_env() == "development" and (time.monotonic() - self._last_dev_redis_fail_ts) < 60.0 and self._last_dev_redis_fail_ts > 0:
            return None
        try:
            import redis

            client = redis.Redis.from_url(url, socket_connect_timeout=1.5, socket_timeout=1.5, decode_responses=True)
            client.ping()
            self._client = client
            return client
        except Exception as exc:
            if self._current_env() != "development":
                raise RedisUnavailableError(f"Redis unreachable in production: {type(exc).__name__}") from exc
            self._last_dev_redis_fail_ts = time.monotonic()
            return None

    def ping_redis(self) -> bool:
        try:
            client = self._get_redis()
            if client is None:
                return False
            return bool(client.ping())
        except Exception:
            return False

    # ---------------- Rate Limiting ----------------
    def allow_request(self, client_ip: str, limit: int, window_seconds: int) -> bool:
        r = self._get_redis()
        if r is not None:
            key = f"kavach:rl:{client_ip}:{int(time.time() // max(1, window_seconds))}"
            count = int(r.incr(key))
            if count == 1:
                r.expire(key, max(1, window_seconds))
            return count <= limit

        now = time.monotonic()
        bucket = self._rate_buckets[client_ip]
        while bucket and now - bucket[0] > float(window_seconds):
            bucket.popleft()
        if len(bucket) >= limit:
            return False
        bucket.append(now)
        return True

    def reset_rate_limits(self) -> None:
        self._rate_buckets.clear()

    # ---------------- Webhook Idempotency ----------------
    def is_duplicate_message(self, message_id: str, ttl_seconds: int = 86400) -> bool:
        if not message_id:
            return False
        r = self._get_redis()
        if r is not None:
            key = f"kavach:wa_dedup:{message_id}"
            created = r.set(key, "1", nx=True, ex=ttl_seconds)
            return not bool(created)

        if message_id in self._seen_msg_ids:
            self._seen_msg_ids.move_to_end(message_id)
            return True
        self._seen_msg_ids[message_id] = time.time()
        while len(self._seen_msg_ids) > MAX_SEEN_MESSAGE_IDS:
            self._seen_msg_ids.popitem(last=False)
        return False

    def clear_seen_messages(self) -> None:
        self._seen_msg_ids.clear()

    # ---------------- OTP Store ----------------
    def set_otp(self, phone_hash: str, code: str, role: str, ttl_seconds: int = 300, attempts: int = 0) -> None:
        expires_at = time.time() + ttl_seconds
        r = self._get_redis()
        if r is not None:
            key = f"kavach:otp:{phone_hash}"
            payload = json.dumps({"code": code, "role": role, "expires_at": expires_at, "attempts": attempts})
            r.setex(key, max(1, int(ttl_seconds)), payload)
            return
        self._otp_store[phone_hash] = (code, role, expires_at, attempts)

    def get_otp(self, phone_hash: str) -> tuple[str, str, float, int] | None:
        r = self._get_redis()
        if r is not None:
            raw = r.get(f"kavach:otp:{phone_hash}")
            if not raw:
                return None
            data = json.loads(str(raw))
            return (str(data["code"]), str(data["role"]), float(data["expires_at"]), int(data["attempts"]))
        return self._otp_store.get(phone_hash)

    def delete_otp(self, phone_hash: str) -> None:
        r = self._get_redis()
        if r is not None:
            r.delete(f"kavach:otp:{phone_hash}")
            return
        self._otp_store.pop(phone_hash, None)

    # ---------------- Revoked JTIs ----------------
    def revoke_jti(self, jti: str, ttl_seconds: int = 86400) -> None:
        r = self._get_redis()
        if r is not None:
            r.setex(f"kavach:revoked_jti:{jti}", max(1, int(ttl_seconds)), "1")
            return
        self._revoked_jtis.add(jti)

    def is_jti_revoked(self, jti: str) -> bool:
        if not jti:
            return False
        r = self._get_redis()
        if r is not None:
            return bool(r.exists(f"kavach:revoked_jti:{jti}"))
        return jti in self._revoked_jtis


DEFAULT_STATE_STORE = KavachStateStore()
