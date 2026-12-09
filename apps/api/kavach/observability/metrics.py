"""Thread-safe rolling operational metrics collector for Kavach."""

from __future__ import annotations

import math
import threading
from collections import deque
from typing import Any


def _percentile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil((q / 100.0) * len(ordered)) - 1))
    return round(float(ordered[idx]), 2)


class OperationalMetrics:
    """Bounded in-memory metrics for latency, model/verification failures, fallbacks, and storage purges."""

    def __init__(self, *, max_samples: int = 2000) -> None:
        self._lock = threading.Lock()
        self._latencies_ms: deque[float] = deque(maxlen=max_samples)
        self.request_volume: int = 0
        self.model_failures: int = 0
        self.fallback_count: int = 0
        self.verification_failures: int = 0
        self.processing_errors: int = 0
        self.storage_expiry_count: int = 0
        self.estimated_cost_paise: int = 0

    def record_check(
        self,
        *,
        latency_ms: float,
        fallback_used: bool,
        model_failed: bool = False,
        unavailable_checks: int = 0,
        cost_paise: int = 0,
    ) -> None:
        with self._lock:
            self.request_volume += 1
            self._latencies_ms.append(float(latency_ms))
            if fallback_used:
                self.fallback_count += 1
            if model_failed:
                self.model_failures += 1
            self.verification_failures += max(0, unavailable_checks)
            self.estimated_cost_paise += max(0, cost_paise)

    def record_error(self) -> None:
        with self._lock:
            self.processing_errors += 1

    def record_storage_expiry(self, deleted_count: int) -> None:
        if deleted_count <= 0:
            return
        with self._lock:
            self.storage_expiry_count += deleted_count

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            samples = list(self._latencies_ms)
            vol = self.request_volume
            return {
                "request_volume": vol,
                "p50_latency_ms": _percentile(samples, 50),
                "p95_latency_ms": _percentile(samples, 95),
                "p99_latency_ms": _percentile(samples, 99),
                "model_failures": self.model_failures,
                "fallback_count": self.fallback_count,
                "fallback_rate": round(self.fallback_count / vol, 4) if vol else 0.0,
                "verification_failures": self.verification_failures,
                "processing_errors": self.processing_errors,
                "storage_expiry_count": self.storage_expiry_count,
                "estimated_cost_paise": self.estimated_cost_paise,
            }

    def reset(self) -> None:
        with self._lock:
            self._latencies_ms.clear()
            self.request_volume = 0
            self.model_failures = 0
            self.fallback_count = 0
            self.verification_failures = 0
            self.processing_errors = 0
            self.storage_expiry_count = 0
            self.estimated_cost_paise = 0


DEFAULT_METRICS = OperationalMetrics()
