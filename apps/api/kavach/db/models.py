"""SQLAlchemy 2.0 data model for Kavach (Postgres 16 in prod, SQLite in unit tests)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Household(Base):
    __tablename__ = "households"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    language_default: Mapped[str] = mapped_column(String(8), default="ta")


class ProtectedUser(Base):
    __tablename__ = "protected_users"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    household_id: Mapped[str] = mapped_column(ForeignKey("households.id"), index=True)
    wa_phone_hash: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(120))
    age_band: Mapped[str] = mapped_column(String(32), default="55+")
    language: Mapped[str] = mapped_column(String(8), default="ta")
    consent_version: Mapped[str] = mapped_column(String(32), default="v1")
    consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    alerts_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    monthly_summary_opt_in: Mapped[bool] = mapped_column(Boolean, default=False)


class Guardian(Base):
    __tablename__ = "guardians"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    household_id: Mapped[str] = mapped_column(ForeignKey("households.id"), index=True)
    phone_hash: Mapped[str] = mapped_column(String(128), index=True)
    display_name: Mapped[str] = mapped_column(String(120))
    relationship: Mapped[str] = mapped_column(String(64), default="adult_child")
    consent_version: Mapped[str] = mapped_column(String(32), default="v1")
    consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class CheckRecord(Base):
    __tablename__ = "checks"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    household_id: Mapped[str] = mapped_column(ForeignKey("households.id"), index=True)
    protected_user_id: Mapped[str] = mapped_column(ForeignKey("protected_users.id"), index=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    channel: Mapped[str] = mapped_column(String(32), default="whatsapp")
    input_type: Mapped[str] = mapped_column(String(32))
    input_language: Mapped[str] = mapped_column(String(8), default="en")
    media_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    media_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    money_credential_intent: Mapped[bool] = mapped_column(Boolean, default=False)
    scam_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    verdict: Mapped[str] = mapped_column(String(64))
    verdict_reasons: Mapped[list[str]] = mapped_column(JSON, default=list)
    checked: Mapped[list[str]] = mapped_column(JSON, default=list)
    not_checked: Mapped[list[str]] = mapped_column(JSON, default=list)
    advice_text: Mapped[str] = mapped_column(Text)
    reply_language: Mapped[str] = mapped_column(String(8), default="ta")
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    decided_by: Mapped[str] = mapped_column(String(32), default="rules")
    llm_provider: Mapped[str] = mapped_column(String(64), default="fake")
    cost_paise: Mapped[int] = mapped_column(Integer, default=0)


class EntityRecord(Base):
    __tablename__ = "entities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    check_id: Mapped[str] = mapped_column(ForeignKey("checks.id"), index=True)
    kind: Mapped[str] = mapped_column(String(32))
    value_hash: Mapped[str] = mapped_column(String(128))
    value_redacted: Mapped[str] = mapped_column(String(255))


class CheckResultRecord(Base):
    __tablename__ = "check_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    check_id: Mapped[str] = mapped_column(ForeignKey("checks.id"), index=True)
    name: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(32))
    source: Mapped[str] = mapped_column(String(128))
    evidence: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class GuardianAlert(Base):
    __tablename__ = "guardian_alerts"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    check_id: Mapped[str] = mapped_column(ForeignKey("checks.id"), index=True)
    guardian_id: Mapped[str] = mapped_column(ForeignKey("guardians.id"), index=True)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    opened_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    action: Mapped[str] = mapped_column(String(32), default="none")
    content_shared: Mapped[bool] = mapped_column(Boolean, default=False)


class Outcome(Base):
    __tablename__ = "outcomes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    check_id: Mapped[str] = mapped_column(ForeignKey("checks.id"), index=True)
    user_action: Mapped[str] = mapped_column(String(32))
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    source: Mapped[str] = mapped_column(String(32), default="self")


class RecoverPackRecord(Base):
    __tablename__ = "recover_packs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    check_id: Mapped[str] = mapped_column(ForeignKey("checks.id"), index=True)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    ncrp_draft: Mapped[str] = mapped_column(Text)
    opened_steps: Mapped[list[str]] = mapped_column(JSON, default=list)


class OperatorReview(Base):
    __tablename__ = "operator_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    check_id: Mapped[str] = mapped_column(ForeignKey("checks.id"), index=True)
    operator_id: Mapped[str] = mapped_column(String(64))
    suggested_verdict: Mapped[str] = mapped_column(String(64))
    final_verdict: Mapped[str] = mapped_column(String(64))
    notes: Mapped[str] = mapped_column(Text, default="")
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor: Mapped[str] = mapped_column(String(128))
    action: Mapped[str] = mapped_column(String(64))
    target: Mapped[str] = mapped_column(String(128))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
