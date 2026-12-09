"""Structured event taxonomy logger for Kavach pilot and audit analytics."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Literal

UserAction = Literal["paused", "proceeded", "ignored", "paid", "already_paid"]


@dataclass
class CheckEvent:
    check_id: str
    household_id: str
    age_band: str
    guardian_relationship: str
    timestamp: str
    artefact_type: str
    input_language: str
    money_credential_intent: bool
    entities: list[dict[str, str]]
    checks: list[dict[str, Any]]
    verdict: str
    advice_text: str
    response_time_ms: int
    decided_by: str = "rules"
    user_action: UserAction | None = None
    guardian_alert_sent: bool = False
    guardian_alert_opened_at: str | None = None
    content_shared: bool = False
    operator_override: bool = False
    notes: str = ""


class InMemoryEventLog:
    """Thread-safe-enough in-memory event log for unit tests, simulator, and offline eval."""

    def __init__(self) -> None:
        self._events: list[CheckEvent] = []

    def record(self, event: CheckEvent) -> CheckEvent:
        self._events.append(event)
        return event

    def list_all(self) -> list[dict[str, Any]]:
        return [asdict(e) for e in self._events]

    def clear(self) -> None:
        self._events.clear()


DEFAULT_EVENT_LOG = InMemoryEventLog()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
