"""Initial Kavach schema (households, protected_users, guardians, checks, alerts, operator_queue, audit_log).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-04-17
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "households",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("language_default", sa.String(8), nullable=False, server_default="ta"),
    )

    op.create_table(
        "protected_users",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("household_id", sa.String(64), sa.ForeignKey("households.id"), nullable=False),
        sa.Column("wa_phone_hash", sa.String(128), nullable=False, unique=True),
        sa.Column("display_name", sa.String(120), nullable=False),
        sa.Column("age_band", sa.String(32), nullable=False, server_default="55+"),
        sa.Column("language", sa.String(8), nullable=False, server_default="ta"),
        sa.Column("language_explicit", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("consent_version", sa.String(32), nullable=False, server_default="v1"),
        sa.Column("consent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("alerts_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("monthly_summary_opt_in", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("total_checks", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("paused_payments", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_index("ix_protected_users_household_id", "protected_users", ["household_id"])
    op.create_index("ix_protected_users_wa_phone_hash", "protected_users", ["wa_phone_hash"])

    op.create_table(
        "guardians",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("household_id", sa.String(64), sa.ForeignKey("households.id"), nullable=False),
        sa.Column("phone_hash", sa.String(128), nullable=False),
        sa.Column("phone_e164", sa.String(32), nullable=True),
        sa.Column("display_name", sa.String(120), nullable=False),
        sa.Column("relationship", sa.String(64), nullable=False, server_default="adult_child"),
        sa.Column("consent_version", sa.String(32), nullable=False, server_default="v1"),
        sa.Column("consent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_index("ix_guardians_household_id", "guardians", ["household_id"])
    op.create_index("ix_guardians_phone_hash", "guardians", ["phone_hash"])

    op.create_table(
        "checks",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("household_id", sa.String(64), nullable=False),
        sa.Column("protected_user_id", sa.String(64), nullable=True),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("channel", sa.String(32), nullable=False, server_default="whatsapp"),
        sa.Column("input_type", sa.String(32), nullable=False),
        sa.Column("input_language", sa.String(8), nullable=False, server_default="en"),
        sa.Column("media_key", sa.String(255), nullable=True),
        sa.Column("media_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("money_credential_intent", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("scam_type", sa.String(64), nullable=True),
        sa.Column("verdict", sa.String(64), nullable=False),
        sa.Column("verdict_reasons", sa.JSON(), nullable=False),
        sa.Column("checked", sa.JSON(), nullable=False),
        sa.Column("not_checked", sa.JSON(), nullable=False),
        sa.Column("advice_text", sa.Text(), nullable=False),
        sa.Column("reply_language", sa.String(8), nullable=False, server_default="ta"),
        sa.Column("latency_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("decided_by", sa.String(32), nullable=False, server_default="rules"),
        sa.Column("llm_provider", sa.String(64), nullable=False, server_default="fake"),
        sa.Column("cost_paise", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_index("ix_checks_household_id", "checks", ["household_id"])
    op.create_index("ix_checks_protected_user_id", "checks", ["protected_user_id"])

    op.create_table(
        "entities",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("check_id", sa.String(64), sa.ForeignKey("checks.id"), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("value_hash", sa.String(128), nullable=False),
        sa.Column("value_redacted", sa.String(255), nullable=False),
    )
    op.create_index("ix_entities_check_id", "entities", ["check_id"])

    op.create_table(
        "check_results",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("check_id", sa.String(64), sa.ForeignKey("checks.id"), nullable=False),
        sa.Column("name", sa.String(64), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("source", sa.String(128), nullable=False),
        sa.Column("evidence", sa.JSON(), nullable=False),
    )
    op.create_index("ix_check_results_check_id", "check_results", ["check_id"])

    op.create_table(
        "guardian_alerts",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("check_id", sa.String(64), nullable=False),
        sa.Column("household_id", sa.String(64), nullable=False, server_default=""),
        sa.Column("guardian_id", sa.String(64), sa.ForeignKey("guardians.id"), nullable=True),
        sa.Column("guardian_phone_hash", sa.String(128), nullable=False, server_default=""),
        sa.Column("protected_user_name", sa.String(120), nullable=False, server_default="Family Member"),
        sa.Column("verdict", sa.String(64), nullable=False, server_default="STOP"),
        sa.Column("scam_type", sa.String(64), nullable=False, server_default="financial_fraud"),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("action", sa.String(32), nullable=False, server_default="none"),
        sa.Column("content_shared", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_paid_event", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("private_content", sa.Text(), nullable=False, server_default=""),
        sa.Column("private_checked", sa.JSON(), nullable=False),
        sa.Column("private_not_checked", sa.JSON(), nullable=False),
    )
    op.create_index("ix_guardian_alerts_check_id", "guardian_alerts", ["check_id"])
    op.create_index("ix_guardian_alerts_household_id", "guardian_alerts", ["household_id"])
    op.create_index("ix_guardian_alerts_guardian_phone_hash", "guardian_alerts", ["guardian_phone_hash"])

    op.create_table(
        "operator_queue",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("check_id", sa.String(64), nullable=False, unique=True),
        sa.Column("household_id", sa.String(64), nullable=False, server_default=""),
        sa.Column("received_at", sa.String(64), nullable=False, server_default=""),
        sa.Column("input_type", sa.String(32), nullable=False, server_default="text"),
        sa.Column("language", sa.String(8), nullable=False, server_default="en"),
        sa.Column("suggested_verdict", sa.String(64), nullable=False, server_default="PAUSE"),
        sa.Column("scam_type", sa.String(64), nullable=True),
        sa.Column("entities", sa.JSON(), nullable=False),
        sa.Column("checks", sa.JSON(), nullable=False),
        sa.Column("reply_preview", sa.Text(), nullable=False, server_default=""),
        sa.Column("reviewed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("final_verdict", sa.String(64), nullable=True),
    )
    op.create_index("ix_operator_queue_check_id", "operator_queue", ["check_id"])
    op.create_index("ix_operator_queue_household_id", "operator_queue", ["household_id"])

    op.create_table(
        "outcomes",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("check_id", sa.String(64), sa.ForeignKey("checks.id"), nullable=False),
        sa.Column("user_action", sa.String(32), nullable=False),
        sa.Column("reported_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source", sa.String(32), nullable=False, server_default="self"),
    )

    op.create_table(
        "recover_packs",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("check_id", sa.String(64), sa.ForeignKey("checks.id"), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ncrp_draft", sa.Text(), nullable=False),
        sa.Column("opened_steps", sa.JSON(), nullable=False),
    )

    op.create_table(
        "operator_reviews",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("check_id", sa.String(64), nullable=False),
        sa.Column("operator_id", sa.String(64), nullable=False),
        sa.Column("suggested_verdict", sa.String(64), nullable=False),
        sa.Column("final_verdict", sa.String(64), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_operator_reviews_check_id", "operator_reviews", ["check_id"])

    op.create_table(
        "audit_log",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("household_id", sa.String(64), nullable=True),
        sa.Column("actor", sa.String(128), nullable=False),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("target", sa.String(128), nullable=False, server_default=""),
        sa.Column("detail", sa.Text(), nullable=False, server_default=""),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_audit_log_household_id", "audit_log", ["household_id"])


def downgrade() -> None:
    op.drop_table("audit_log")
    op.drop_table("operator_reviews")
    op.drop_table("recover_packs")
    op.drop_table("outcomes")
    op.drop_table("operator_queue")
    op.drop_table("guardian_alerts")
    op.drop_table("check_results")
    op.drop_table("entities")
    op.drop_table("checks")
    op.drop_table("guardians")
    op.drop_table("protected_users")
    op.drop_table("households")
