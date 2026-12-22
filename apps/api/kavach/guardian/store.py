"""Guardian consent & STOP-only privacy-preserving alert store (with SQLAlchemy persistence)."""

from __future__ import annotations

import secrets
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Any

from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from kavach.auth import decrypt_at_rest, encrypt_at_rest, hash_identifier, normalise_phone_e164
from kavach.config import PRIVATE_CONTENT_TTL_HOURS
from kavach.db.models import (
    AuditLog,
    Guardian,
    GuardianAlert,
    Household,
    OperatorQueueRecord,
    OperatorReview,
    ProtectedUser,
)
from kavach.db.session import SessionLocal, init_db

if TYPE_CHECKING:
    from kavach.events.log import InMemoryEventLog


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_iso(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts)
    except ValueError:
        return datetime.now(timezone.utc)


@dataclass
class GuardianAlertItem:
    id: str
    check_id: str
    household_id: str
    guardian_phone_hash: str
    protected_user_name: str
    verdict: str
    scam_type: str
    sent_at: str
    opened_at: str | None = None
    acknowledged_at: str | None = None
    action: str = "none"
    content_shared: bool = False
    is_paid_event: bool = False
    # Stored privately; NEVER returned by guardian API unless content_shared == True
    _private_content: str = ""
    _private_checked: list[str] | None = None
    _private_not_checked: list[str] | None = None

    def to_guardian_list_view(self) -> dict[str, Any]:
        """Privacy-preserving list view: NEVER includes message content."""
        return {
            "id": self.id,
            "check_id": self.check_id,
            "household_id": self.household_id,
            "protected_user_name": self.protected_user_name,
            "verdict": self.verdict,
            "scam_type": self.scam_type,
            "sent_at": self.sent_at,
            "opened_at": self.opened_at,
            "acknowledged_at": self.acknowledged_at,
            "action": self.action,
            "content_shared": self.content_shared,
            "is_paid_event": self.is_paid_event,
        }

    def to_guardian_detail_view(self) -> dict[str, Any]:
        """Detail view: includes content ONLY when content_shared is True."""
        base = self.to_guardian_list_view()
        if self.content_shared:
            base["shared_content"] = self._private_content
            base["checked"] = list(self._private_checked or [])
            base["not_checked"] = list(self._private_not_checked or [])
        else:
            base["shared_content"] = None
            base["content_notice"] = "Content not shared"
        return base


@dataclass
class HouseholdState:
    household_id: str
    protected_phone_hash: str
    protected_name: str
    language: str = "ta"
    language_explicit: bool = False
    alerts_enabled: bool = True
    monthly_summary_opt_in: bool = False
    guardian_phone_hash: str | None = None
    guardian_phone_e164: str | None = None
    guardian_name: str = "Family Guardian"
    total_checks: int = 0
    paused_payments: int = 0


class GuardianStore:
    """Consent, household, alert, and operator review store backed by SQLAlchemy when session_factory is provided."""

    MAX_OPERATOR_QUEUE = 500

    def __init__(self, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory
        self.households: dict[str, HouseholdState] = {}  # protected_phone_hash -> HouseholdState
        self.alerts: dict[str, GuardianAlertItem] = {}  # alert_id -> GuardianAlertItem
        self.operator_queue: list[dict[str, Any]] = []
        self.operator_reviews: list[dict[str, Any]] = []
        self.audit_log: list[dict[str, Any]] = []
        self.consent_history: list[dict[str, Any]] = []
        if self._session_factory is not None:
            self._load_from_db()

    def _load_from_db(self) -> None:
        if self._session_factory is None:
            return
        try:
            with self._session_factory() as db:
                # 1. Households + ProtectedUsers + active Guardian
                pu_rows = db.scalars(select(ProtectedUser)).all()
                guardians_by_hh: dict[str, Guardian] = {}
                for g_row in db.scalars(select(Guardian).where(Guardian.active.is_(True))).all():
                    guardians_by_hh[g_row.household_id] = g_row
                for pu in pu_rows:
                    guardian_row = guardians_by_hh.get(pu.household_id)
                    decrypted_phone: str | None = None
                    if guardian_row and guardian_row.phone_e164:
                        try:
                            decrypted_phone = decrypt_at_rest(guardian_row.phone_e164)
                        except ValueError:
                            decrypted_phone = None
                    self.households[pu.wa_phone_hash] = HouseholdState(
                        household_id=pu.household_id,
                        protected_phone_hash=pu.wa_phone_hash,
                        protected_name=pu.display_name,
                        language=pu.language,
                        language_explicit=bool(pu.language_explicit),
                        alerts_enabled=bool(pu.alerts_enabled),
                        monthly_summary_opt_in=bool(pu.monthly_summary_opt_in),
                        guardian_phone_hash=guardian_row.phone_hash if guardian_row else None,
                        guardian_phone_e164=decrypted_phone,
                        guardian_name=guardian_row.display_name if guardian_row else "Family Guardian",
                        total_checks=int(pu.total_checks or 0),
                        paused_payments=int(pu.paused_payments or 0),
                    )

                # 2. Guardian alerts
                for a in db.scalars(select(GuardianAlert).order_by(GuardianAlert.sent_at.asc())).all():
                    self.alerts[a.id] = GuardianAlertItem(
                        id=a.id,
                        check_id=a.check_id,
                        household_id=a.household_id,
                        guardian_phone_hash=a.guardian_phone_hash,
                        protected_user_name=a.protected_user_name,
                        verdict=a.verdict,
                        scam_type=a.scam_type,
                        sent_at=a.sent_at.isoformat() if a.sent_at else _now_iso(),
                        opened_at=a.opened_at.isoformat() if a.opened_at else None,
                        acknowledged_at=a.acknowledged_at.isoformat() if a.acknowledged_at else None,
                        action=a.action,
                        content_shared=bool(a.content_shared),
                        is_paid_event=bool(a.is_paid_event),
                        _private_content=a.private_content,
                        _private_checked=list(a.private_checked or []),
                        _private_not_checked=list(a.private_not_checked or []),
                    )

                # 3. Operator queue
                for q in db.scalars(select(OperatorQueueRecord).order_by(OperatorQueueRecord.id.asc())).all():
                    item: dict[str, Any] = {
                        "check_id": q.check_id,
                        "household_id": q.household_id,
                        "received_at": q.received_at,
                        "input_type": q.input_type,
                        "language": q.language,
                        "suggested_verdict": q.suggested_verdict,
                        "scam_type": q.scam_type,
                        "entities": list(q.entities or []),
                        "checks": list(q.checks or []),
                        "reply_preview": q.reply_preview,
                        "reviewed": bool(q.reviewed),
                    }
                    if q.final_verdict:
                        item["final_verdict"] = q.final_verdict
                    self.operator_queue.append(item)

                # 4. Operator reviews
                for r in db.scalars(select(OperatorReview).order_by(OperatorReview.id.asc())).all():
                    self.operator_reviews.append(
                        {
                            "check_id": r.check_id,
                            "operator_id": r.operator_id,
                            "suggested_verdict": r.suggested_verdict,
                            "final_verdict": r.final_verdict,
                            "notes": r.notes,
                            "reviewed_at": r.reviewed_at.isoformat() if r.reviewed_at else _now_iso(),
                        }
                    )

                # 5. Audit & consent log
                for al in db.scalars(select(AuditLog).order_by(AuditLog.id.asc())).all():
                    entry = {
                        "household_id": al.household_id or "",
                        "actor": al.actor,
                        "action": al.action,
                        "detail": al.detail,
                        "at": al.at.isoformat() if al.at else _now_iso(),
                    }
                    self.audit_log.append(entry)
                    if al.household_id and al.action != "DELETE_MY_DATA":
                        self.consent_history.append(entry)
        except SQLAlchemyError:
            pass

    def _persist_household(self, hh: HouseholdState) -> None:
        if self._session_factory is None:
            return
        try:
            with self._session_factory() as db:
                db.merge(Household(id=hh.household_id, language_default=hh.language))
                db.merge(
                    ProtectedUser(
                        id=f"pu_{hh.protected_phone_hash[:12]}",
                        household_id=hh.household_id,
                        wa_phone_hash=hh.protected_phone_hash,
                        display_name=hh.protected_name,
                        language=hh.language,
                        language_explicit=hh.language_explicit,
                        alerts_enabled=hh.alerts_enabled,
                        monthly_summary_opt_in=hh.monthly_summary_opt_in,
                        total_checks=hh.total_checks,
                        paused_payments=hh.paused_payments,
                    )
                )
                if hh.guardian_phone_hash:
                    db.merge(
                        Guardian(
                            id=f"g_{hh.household_id}",
                            household_id=hh.household_id,
                            phone_hash=hh.guardian_phone_hash,
                            phone_e164=encrypt_at_rest(hh.guardian_phone_e164),
                            display_name=hh.guardian_name,
                            active=True,
                        )
                    )
                else:
                    db.execute(delete(Guardian).where(Guardian.household_id == hh.household_id))
                db.commit()
        except SQLAlchemyError:
            pass

    def _persist_alert(self, item: GuardianAlertItem) -> None:
        if self._session_factory is None:
            return
        try:
            with self._session_factory() as db:
                db.merge(
                    GuardianAlert(
                        id=item.id,
                        check_id=item.check_id,
                        household_id=item.household_id,
                        guardian_id=f"g_{item.household_id}",
                        guardian_phone_hash=item.guardian_phone_hash,
                        protected_user_name=item.protected_user_name,
                        verdict=item.verdict,
                        scam_type=item.scam_type,
                        sent_at=_parse_iso(item.sent_at) or datetime.now(timezone.utc),
                        opened_at=_parse_iso(item.opened_at),
                        acknowledged_at=_parse_iso(item.acknowledged_at),
                        action=item.action,
                        content_shared=item.content_shared,
                        is_paid_event=item.is_paid_event,
                        private_content=item._private_content,
                        private_checked=list(item._private_checked or []),
                        private_not_checked=list(item._private_not_checked or []),
                    )
                )
                db.commit()
        except SQLAlchemyError:
            pass

    def _persist_audit(self, *, household_id: str | None, actor: str, action: str, detail: str, at_iso: str) -> None:
        if self._session_factory is None:
            return
        try:
            with self._session_factory() as db:
                db.add(
                    AuditLog(
                        household_id=household_id,
                        actor=actor,
                        action=action,
                        target=household_id or "",
                        detail=detail,
                        at=_parse_iso(at_iso) or datetime.now(timezone.utc),
                    )
                )
                db.commit()
        except SQLAlchemyError:
            pass

    def record_consent_event(self, household_id: str, actor_hash: str, action: str, detail: str = "") -> None:
        at_iso = _now_iso()
        entry = {
            "household_id": household_id,
            "actor": actor_hash[:12],
            "action": action,
            "detail": detail,
            "at": at_iso,
        }
        self.consent_history.append(entry)
        self.audit_log.append(entry)
        self._persist_audit(household_id=household_id, actor=actor_hash[:12], action=action, detail=detail, at_iso=at_iso)

    def enqueue_operator_item(self, item: dict[str, Any]) -> None:
        self.operator_queue.append(item)
        if len(self.operator_queue) > self.MAX_OPERATOR_QUEUE:
            del self.operator_queue[: len(self.operator_queue) - self.MAX_OPERATOR_QUEUE]
        if self._session_factory is not None:
            try:
                with self._session_factory() as db:
                    db.add(
                        OperatorQueueRecord(
                            check_id=str(item.get("check_id", "")),
                            household_id=str(item.get("household_id", "")),
                            received_at=str(item.get("received_at", "")),
                            input_type=str(item.get("input_type", "text")),
                            language=str(item.get("language", "en")),
                            suggested_verdict=str(item.get("suggested_verdict", "PAUSE")),
                            scam_type=item.get("scam_type"),
                            entities=list(item.get("entities") or []),
                            checks=list(item.get("checks") or []),
                            reply_preview=str(item.get("reply_preview", "")),
                            reviewed=bool(item.get("reviewed", False)),
                            final_verdict=item.get("final_verdict"),
                        )
                    )
                    db.commit()
            except SQLAlchemyError:
                pass

    def acknowledge_alert(self, alert_id: str, action: str) -> GuardianAlertItem | None:
        item = self.alerts.get(alert_id)
        if not item:
            return None
        item.action = action
        item.acknowledged_at = _now_iso()
        self._persist_alert(item)
        return item

    def list_consent_history_for_guardian(self, guardian_phone_hash: str) -> list[dict[str, Any]]:
        hh_ids = {
            h.household_id for h in self.households.values() if h.guardian_phone_hash == guardian_phone_hash
        }
        return [e for e in self.consent_history if e["household_id"] in hh_ids]

    def get_or_create_household(
        self,
        protected_phone: str,
        *,
        name: str = "Family Member",
        language: str = "ta",
        household_id: str | None = None,
    ) -> HouseholdState:
        p_hash = hash_identifier(protected_phone)
        if p_hash not in self.households:
            hh = HouseholdState(
                household_id=household_id or f"hh_{p_hash[:8]}",
                protected_phone_hash=p_hash,
                protected_name=name,
                language=language,
            )
            self.households[p_hash] = hh
            self._persist_household(hh)
        return self.households[p_hash]

    def set_language(self, protected_phone: str, language: str) -> HouseholdState:
        hh = self.get_or_create_household(protected_phone)
        hh.language = language
        hh.language_explicit = True
        self._persist_household(hh)
        return hh

    def set_alerts_enabled(self, protected_phone: str, enabled: bool) -> HouseholdState:
        hh = self.get_or_create_household(protected_phone)
        hh.alerts_enabled = enabled
        self._persist_household(hh)
        return hh

    def record_household_check(self, protected_phone: str, verdict: str) -> HouseholdState:
        hh = self.get_or_create_household(protected_phone)
        hh.total_checks += 1
        if verdict in {"STOP", "PAUSE"}:
            hh.paused_payments += 1
        self._persist_household(hh)
        return hh

    def link_guardian(self, protected_phone: str, guardian_phone: str, guardian_name: str = "Guardian") -> HouseholdState:
        hh = self.get_or_create_household(protected_phone)
        hh.guardian_phone_hash = hash_identifier(guardian_phone)
        hh.guardian_phone_e164 = normalise_phone_e164(guardian_phone)
        hh.guardian_name = guardian_name
        hh.alerts_enabled = True
        self._persist_household(hh)
        self.record_consent_event(hh.household_id, hh.protected_phone_hash, "GUARDIAN_ADD", "STOP-only alerts enabled")
        return hh

    def remove_guardian(self, protected_phone: str) -> HouseholdState:
        hh = self.get_or_create_household(protected_phone)
        hh.guardian_phone_hash = None
        hh.guardian_phone_e164 = None
        hh.alerts_enabled = False
        self._persist_household(hh)
        self.record_consent_event(hh.household_id, hh.protected_phone_hash, "GUARDIAN_REMOVE", "Guardian unlinked")
        return hh

    def maybe_create_stop_alert(
        self,
        *,
        protected_phone: str,
        check_id: str,
        verdict: str,
        scam_type: str | None,
        private_content: str,
        checked: list[str],
        not_checked: list[str],
        is_paid_event: bool = False,
    ) -> GuardianAlertItem | None:
        """Create a guardian alert ONLY on STOP (or PAID) and ONLY if alerts_enabled and guardian linked."""
        hh = self.get_or_create_household(protected_phone)
        if (verdict != "STOP" and not is_paid_event) or not hh.alerts_enabled or not hh.guardian_phone_hash:
            return None
        alert_id = f"alt_{secrets.token_hex(6)}"
        item = GuardianAlertItem(
            id=alert_id,
            check_id=check_id,
            household_id=hh.household_id,
            guardian_phone_hash=hh.guardian_phone_hash,
            protected_user_name=hh.protected_name,
            verdict=verdict,
            scam_type=scam_type or "financial_fraud",
            sent_at=_now_iso(),
            content_shared=False,
            is_paid_event=is_paid_event,
            _private_content=private_content,
            _private_checked=list(checked),
            _private_not_checked=list(not_checked),
        )
        self.alerts[alert_id] = item
        self._persist_alert(item)
        return item

    def purge_expired_private_content(
        self,
        *,
        ttl_hours: int | None = None,
        now: datetime | None = None,
    ) -> int:
        """Automatically expire GuardianAlert.private_content older than ttl_hours (default 24h)."""
        hours = PRIVATE_CONTENT_TTL_HOURS if ttl_hours is None else ttl_hours
        cutoff = (now or datetime.now(timezone.utc)) - timedelta(hours=hours)
        purged = 0
        for item in self.alerts.values():
            if not item._private_content and not item._private_checked and not item._private_not_checked:
                continue
            sent_dt = _parse_iso(item.sent_at)
            if sent_dt is None:
                continue
            if sent_dt.tzinfo is None:
                sent_dt = sent_dt.replace(tzinfo=timezone.utc)
            if sent_dt <= cutoff:
                item._private_content = ""
                item._private_checked = []
                item._private_not_checked = []
                self._persist_alert(item)
                purged += 1
        return purged

    def share_check_with_guardian(self, protected_phone: str, check_id: str | None = None) -> GuardianAlertItem | None:
        """Per-incident consent: protected user explicitly enables content_shared for one alert."""
        hh = self.get_or_create_household(protected_phone)
        matching = [a for a in self.alerts.values() if a.household_id == hh.household_id]
        if not matching:
            return None
        target = next((a for a in matching if a.check_id == check_id), matching[-1])
        target.content_shared = True
        self._persist_alert(target)
        self.record_consent_event(hh.household_id, hh.protected_phone_hash, "SHARE", f"Shared alert {target.id}")
        return target

    def delete_user_data(
        self,
        protected_phone: str,
        *,
        event_log: InMemoryEventLog | None = None,
    ) -> dict[str, int]:
        """DPDP right-to-erasure: remove user's household, alerts, queue, reviews, consent, and events."""
        p_hash = hash_identifier(protected_phone)
        hh = self.households.pop(p_hash, None)
        removed_alerts = 0
        removed_queue = 0
        removed_events = 0
        if hh:
            hh_id = hh.household_id
            to_del = [aid for aid, a in self.alerts.items() if a.household_id == hh_id]
            for aid in to_del:
                self.alerts.pop(aid, None)
                removed_alerts += 1

            removed_cids = {str(q.get("check_id", "")) for q in self.operator_queue if q.get("household_id") == hh_id}
            before_q = len(self.operator_queue)
            self.operator_queue = [q for q in self.operator_queue if q.get("household_id") != hh_id]
            removed_queue = before_q - len(self.operator_queue)

            self.operator_reviews = [r for r in self.operator_reviews if str(r.get("check_id", "")) not in removed_cids]
            self.consent_history = [e for e in self.consent_history if e.get("household_id") != hh_id]

            if event_log is not None:
                removed_events = event_log.delete_by_household(hh_id)

            if self._session_factory is not None:
                try:
                    with self._session_factory() as db:
                        db_q_cids = list(
                            db.scalars(
                                select(OperatorQueueRecord.check_id).where(OperatorQueueRecord.household_id == hh_id)
                            ).all()
                        )
                        all_cids = list(removed_cids | set(db_q_cids))
                        if all_cids:
                            db.execute(delete(OperatorReview).where(OperatorReview.check_id.in_(all_cids)))
                        db.execute(delete(OperatorQueueRecord).where(OperatorQueueRecord.household_id == hh_id))
                        db.execute(delete(GuardianAlert).where(GuardianAlert.household_id == hh_id))
                        db.execute(delete(Guardian).where(Guardian.household_id == hh_id))
                        db.execute(delete(ProtectedUser).where(ProtectedUser.household_id == hh_id))
                        db.execute(delete(Household).where(Household.id == hh_id))
                        db.commit()
                except SQLAlchemyError:
                    pass

        at_iso = _now_iso()
        self.audit_log.append({"actor": p_hash[:12], "action": "DELETE_MY_DATA", "at": at_iso})
        self._persist_audit(
            household_id=None,
            actor=p_hash[:12],
            action="DELETE_MY_DATA",
            detail="User data erased",
            at_iso=at_iso,
        )
        return {
            "households_removed": 1 if hh else 0,
            "alerts_removed": removed_alerts,
            "queue_items_removed": removed_queue,
            "events_removed": removed_events,
        }

    def list_alerts_for_guardian(self, guardian_phone_hash: str) -> list[dict[str, Any]]:
        return [
            a.to_guardian_list_view()
            for a in self.alerts.values()
            if a.guardian_phone_hash == guardian_phone_hash
        ]

    def get_alert_for_guardian(self, alert_id: str, guardian_phone_hash: str) -> tuple[int, dict[str, Any]]:
        item = self.alerts.get(alert_id)
        if not item:
            return 404, {"detail": "Alert not found."}
        if item.guardian_phone_hash != guardian_phone_hash:
            return 403, {"detail": "Forbidden: alert belongs to another household."}
        if item.opened_at is None:
            item.opened_at = _now_iso()
            self._persist_alert(item)
        return 200, item.to_guardian_detail_view()

    def record_operator_review(
        self,
        *,
        check_id: str,
        operator_id: str,
        suggested_verdict: str,
        final_verdict: str,
        notes: str,
    ) -> dict[str, Any]:
        reviewed_at = _now_iso()
        review = {
            "check_id": check_id,
            "operator_id": operator_id,
            "suggested_verdict": suggested_verdict,
            "final_verdict": final_verdict,
            "notes": notes,
            "reviewed_at": reviewed_at,
        }
        self.operator_reviews.append(review)
        for q in self.operator_queue:
            if q.get("check_id") == check_id:
                q["reviewed"] = True
                q["final_verdict"] = final_verdict
        if self._session_factory is not None:
            try:
                with self._session_factory() as db:
                    db.add(
                        OperatorReview(
                            check_id=check_id,
                            operator_id=operator_id,
                            suggested_verdict=suggested_verdict,
                            final_verdict=final_verdict,
                            notes=notes,
                            reviewed_at=_parse_iso(reviewed_at) or datetime.now(timezone.utc),
                        )
                    )
                    q_row = db.scalars(
                        select(OperatorQueueRecord).where(OperatorQueueRecord.check_id == check_id)
                    ).first()
                    if q_row is not None:
                        q_row.reviewed = True
                        q_row.final_verdict = final_verdict
                    db.commit()
            except SQLAlchemyError:
                pass
        return review

    def clear(self) -> None:
        self.households.clear()
        self.alerts.clear()
        self.operator_queue.clear()
        self.operator_reviews.clear()
        self.audit_log.clear()
        self.consent_history.clear()
        if self._session_factory is not None:
            try:
                with self._session_factory() as db:
                    db.execute(delete(OperatorReview))
                    db.execute(delete(OperatorQueueRecord))
                    db.execute(delete(GuardianAlert))
                    db.execute(delete(Guardian))
                    db.execute(delete(ProtectedUser))
                    db.execute(delete(Household))
                    db.execute(delete(AuditLog))
                    db.commit()
            except SQLAlchemyError:
                pass

    def summary_stats(self) -> dict[str, Any]:
        return {
            "households": len(self.households),
            "alerts": len(self.alerts),
            "operator_queue": len(self.operator_queue),
            "operator_reviews": len(self.operator_reviews),
            "audit_events": len(self.audit_log),
            "households_data": [asdict(h) for h in self.households.values()],
        }


init_db()
DEFAULT_GUARDIAN_STORE = GuardianStore(session_factory=SessionLocal)
