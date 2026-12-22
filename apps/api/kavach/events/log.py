"""Structured event taxonomy logger for Kavach pilot and audit analytics (with SQLAlchemy persistence)."""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Literal

from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from kavach.db.models import CheckRecord, CheckResultRecord, EntityRecord
from kavach.db.session import SessionLocal, init_db

logger = logging.getLogger("kavach.events")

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


def _parse_iso(ts: str | None) -> datetime:
    if not ts:
        return datetime.now(timezone.utc)
    try:
        return datetime.fromisoformat(ts)
    except ValueError:
        return datetime.now(timezone.utc)


class InMemoryEventLog:
    """Event log backed by SQLAlchemy when session_factory is configured, with in-memory cache."""

    def __init__(self, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory
        self._events: list[CheckEvent] = []
        self.db_write_failures: int = 0
        self.last_db_error_at: str | None = None
        if self._session_factory is not None:
            self._load_from_db()

    def _load_from_db(self) -> None:
        if self._session_factory is None:
            return
        try:
            with self._session_factory() as db:
                rows = db.scalars(select(CheckRecord).order_by(CheckRecord.received_at.asc())).all()
                loaded: list[CheckEvent] = []
                for row in rows:
                    ent_rows = db.scalars(select(EntityRecord).where(EntityRecord.check_id == row.id)).all()
                    chk_rows = db.scalars(select(CheckResultRecord).where(CheckResultRecord.check_id == row.id)).all()
                    loaded.append(
                        CheckEvent(
                            check_id=row.id,
                            household_id=row.household_id,
                            age_band="55+",
                            guardian_relationship="adult_child",
                            timestamp=row.received_at.isoformat() if row.received_at else utc_now_iso(),
                            artefact_type=row.input_type,
                            input_language=row.input_language,
                            money_credential_intent=row.money_credential_intent,
                            entities=[
                                {"kind": e.kind, "value_hash": e.value_hash, "value_redacted": e.value_redacted}
                                for e in ent_rows
                            ],
                            checks=[
                                {"name": c.name, "status": c.status, "source": c.source, "evidence": c.evidence}
                                for c in chk_rows
                            ],
                            verdict=row.verdict,
                            advice_text=row.advice_text,
                            response_time_ms=row.latency_ms,
                            decided_by=row.decided_by,
                        )
                    )
                self._events = loaded
        except SQLAlchemyError:
            # Table may not exist yet before init_db/alembic runs
            self._events = []

    def record(self, event: CheckEvent) -> CheckEvent:
        self._events.append(event)
        if self._session_factory is not None:
            try:
                with self._session_factory() as db:
                    rec = CheckRecord(
                        id=event.check_id,
                        household_id=event.household_id,
                        protected_user_id=None,
                        received_at=_parse_iso(event.timestamp),
                        channel="whatsapp",
                        input_type=event.artefact_type,
                        input_language=event.input_language,
                        money_credential_intent=event.money_credential_intent,
                        scam_type=None,
                        verdict=event.verdict,
                        verdict_reasons=[],
                        checked=[],
                        not_checked=[],
                        advice_text=event.advice_text,
                        reply_language=event.input_language,
                        latency_ms=event.response_time_ms,
                        decided_by=event.decided_by,
                    )
                    db.merge(rec)
                    for ent in event.entities:
                        db.add(
                            EntityRecord(
                                check_id=event.check_id,
                                kind=str(ent.get("kind", "")),
                                value_hash=str(ent.get("value_hash", "")),
                                value_redacted=str(ent.get("value_redacted", "")),
                            )
                        )
                    for chk in event.checks:
                        db.add(
                            CheckResultRecord(
                                check_id=event.check_id,
                                name=str(chk.get("name", "")),
                                status=str(chk.get("status", "")),
                                source=str(chk.get("source", "")),
                                evidence=dict(chk.get("evidence") or {}),
                            )
                        )
                    db.commit()
            except SQLAlchemyError:
                self.db_write_failures += 1
                self.last_db_error_at = utc_now_iso()
                logger.exception("EventLog DB write failed (op=record, check_id=%s)", event.check_id)
        return event

    def delete_by_household(self, household_id: str) -> int:
        before = len(self._events)
        cids = [e.check_id for e in self._events if e.household_id == household_id]
        self._events = [e for e in self._events if e.household_id != household_id]
        removed = before - len(self._events)
        if self._session_factory is not None:
            try:
                with self._session_factory() as db:
                    db_cids = list(
                        db.scalars(select(CheckRecord.id).where(CheckRecord.household_id == household_id)).all()
                    )
                    all_cids = list(set(cids) | set(db_cids))
                    if all_cids:
                        db.execute(delete(EntityRecord).where(EntityRecord.check_id.in_(all_cids)))
                        db.execute(delete(CheckResultRecord).where(CheckResultRecord.check_id.in_(all_cids)))
                    db.execute(delete(CheckRecord).where(CheckRecord.household_id == household_id))
                    db.commit()
                    removed = max(removed, len(db_cids))
            except SQLAlchemyError:
                self.db_write_failures += 1
                self.last_db_error_at = utc_now_iso()
                logger.exception("EventLog DB write failed (op=delete_by_household)")
        return removed

    def list_all(self) -> list[dict[str, Any]]:
        return [asdict(e) for e in self._events]

    def clear(self) -> None:
        self._events.clear()
        if self._session_factory is not None:
            try:
                with self._session_factory() as db:
                    db.execute(delete(EntityRecord))
                    db.execute(delete(CheckResultRecord))
                    db.execute(delete(CheckRecord))
                    db.commit()
            except SQLAlchemyError:
                self.db_write_failures += 1
                self.last_db_error_at = utc_now_iso()
                logger.exception("EventLog DB write failed (op=clear)")


init_db()
DEFAULT_EVENT_LOG = InMemoryEventLog(session_factory=SessionLocal)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
