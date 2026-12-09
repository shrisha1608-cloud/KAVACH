"""Guardian consent & STOP-only privacy-preserving alert store."""

from __future__ import annotations

import secrets
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any

from kavach.auth import hash_identifier


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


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
    alerts_enabled: bool = True
    monthly_summary_opt_in: bool = False
    guardian_phone_hash: str | None = None
    guardian_name: str = "Family Guardian"
    total_checks: int = 0
    paused_payments: int = 0


class GuardianStore:
    """In-memory consent, household, alert, and operator review store for fast offline tests & demo."""

    MAX_OPERATOR_QUEUE = 500

    def __init__(self) -> None:
        self.households: dict[str, HouseholdState] = {}  # protected_phone_hash -> HouseholdState
        self.alerts: dict[str, GuardianAlertItem] = {}  # alert_id -> GuardianAlertItem
        self.operator_queue: list[dict[str, Any]] = []
        self.operator_reviews: list[dict[str, Any]] = []
        self.audit_log: list[dict[str, Any]] = []
        self.consent_history: list[dict[str, Any]] = []

    def record_consent_event(self, household_id: str, actor_hash: str, action: str, detail: str = "") -> None:
        entry = {
            "household_id": household_id,
            "actor": actor_hash[:12],
            "action": action,
            "detail": detail,
            "at": _now_iso(),
        }
        self.consent_history.append(entry)
        self.audit_log.append(entry)

    def enqueue_operator_item(self, item: dict[str, Any]) -> None:
        self.operator_queue.append(item)
        if len(self.operator_queue) > self.MAX_OPERATOR_QUEUE:
            del self.operator_queue[: len(self.operator_queue) - self.MAX_OPERATOR_QUEUE]

    def acknowledge_alert(self, alert_id: str, action: str) -> GuardianAlertItem | None:
        item = self.alerts.get(alert_id)
        if not item:
            return None
        item.action = action
        item.acknowledged_at = _now_iso()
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
            self.households[p_hash] = HouseholdState(
                household_id=household_id or f"hh_{p_hash[:8]}",
                protected_phone_hash=p_hash,
                protected_name=name,
                language=language,
            )
        return self.households[p_hash]

    def link_guardian(self, protected_phone: str, guardian_phone: str, guardian_name: str = "Guardian") -> HouseholdState:
        hh = self.get_or_create_household(protected_phone)
        hh.guardian_phone_hash = hash_identifier(guardian_phone)
        hh.guardian_name = guardian_name
        hh.alerts_enabled = True
        self.record_consent_event(hh.household_id, hh.protected_phone_hash, "GUARDIAN_ADD", "STOP-only alerts enabled")
        return hh

    def remove_guardian(self, protected_phone: str) -> HouseholdState:
        hh = self.get_or_create_household(protected_phone)
        hh.guardian_phone_hash = None
        hh.alerts_enabled = False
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
        return item

    def share_check_with_guardian(self, protected_phone: str, check_id: str | None = None) -> GuardianAlertItem | None:
        """Per-incident consent: protected user explicitly enables content_shared for one alert."""
        hh = self.get_or_create_household(protected_phone)
        matching = [a for a in self.alerts.values() if a.household_id == hh.household_id]
        if not matching:
            return None
        target = next((a for a in matching if a.check_id == check_id), matching[-1])
        target.content_shared = True
        self.record_consent_event(hh.household_id, hh.protected_phone_hash, "SHARE", f"Shared alert {target.id}")
        return target

    def delete_user_data(self, protected_phone: str) -> dict[str, int]:
        """DPDP right-to-erasure: remove user's household and alerts and write audit entry."""
        p_hash = hash_identifier(protected_phone)
        hh = self.households.pop(p_hash, None)
        removed_alerts = 0
        if hh:
            to_del = [aid for aid, a in self.alerts.items() if a.household_id == hh.household_id]
            for aid in to_del:
                self.alerts.pop(aid, None)
                removed_alerts += 1
        self.audit_log.append({"actor": p_hash[:12], "action": "DELETE_MY_DATA", "at": _now_iso()})
        return {"households_removed": 1 if hh else 0, "alerts_removed": removed_alerts}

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
        review = {
            "check_id": check_id,
            "operator_id": operator_id,
            "suggested_verdict": suggested_verdict,
            "final_verdict": final_verdict,
            "notes": notes,
            "reviewed_at": _now_iso(),
        }
        self.operator_reviews.append(review)
        for q in self.operator_queue:
            if q.get("check_id") == check_id:
                q["reviewed"] = True
                q["final_verdict"] = final_verdict
        return review

    def clear(self) -> None:
        self.households.clear()
        self.alerts.clear()
        self.operator_queue.clear()
        self.operator_reviews.clear()
        self.audit_log.clear()
        self.consent_history.clear()

    def summary_stats(self) -> dict[str, Any]:
        return {
            "households": len(self.households),
            "alerts": len(self.alerts),
            "operator_queue": len(self.operator_queue),
            "operator_reviews": len(self.operator_reviews),
            "audit_events": len(self.audit_log),
            "households_data": [asdict(h) for h in self.households.values()],
        }


DEFAULT_GUARDIAN_STORE = GuardianStore()
