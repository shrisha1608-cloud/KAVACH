"""Deterministic fraud-check contracts."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

CheckStatus = Literal["passed", "failed", "unavailable"]


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: CheckStatus
    source: str
    evidence: dict[str, Any] = field(default_factory=dict)
