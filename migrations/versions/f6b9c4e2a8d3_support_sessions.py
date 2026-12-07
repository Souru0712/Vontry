"""Founder console and audited support access (T4.07, SAAS-T-10): support sessions.

Additive. One row per time Vontry support enters a business (who, why, until when, when it
ended); a signed-in session notes the support access it uses and until when the founder console
is open on it.

Revision ID: f6b9c4e2a8d3
Revises: e5a8b3d1f7c2
Create Date: 2026-11-27
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from app.db import UTCDateTime

revision = "f6b9c4e2a8d3"
down_revision = "e5a8b3d1f7c2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "support_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("tenant_id", sa.Integer(), nullable=False),
        sa.Column("founder_user_id", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=300), nullable=False),
        sa.Column("started_at", UTCDateTime(), nullable=False),
        sa.Column("expires_at", UTCDateTime(), nullable=False),
        sa.Column("ended_at", UTCDateTime(), nullable=True),
        sa.CheckConstraint("reason <> ''", name="ck_support_sessions_reason"),
        sa.CheckConstraint("expires_at > started_at", name="ck_support_sessions_window"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["founder_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_support_sessions_tenant_id", "support_sessions", ["tenant_id"])
    with op.batch_alter_table("sessions") as batch:
        batch.add_column(sa.Column("founder_until", UTCDateTime(), nullable=True))
        batch.add_column(sa.Column("support_session_id", sa.Integer(), nullable=True))
        batch.create_foreign_key(
            "sessions_support_session_id_fkey",
            "support_sessions",
            ["support_session_id"],
            ["id"],
            ondelete="RESTRICT",
        )


def downgrade() -> None:
    with op.batch_alter_table("sessions") as batch:
        batch.drop_constraint("sessions_support_session_id_fkey", type_="foreignkey")
        batch.drop_column("support_session_id")
        batch.drop_column("founder_until")
    op.drop_index("ix_support_sessions_tenant_id", table_name="support_sessions")
    op.drop_table("support_sessions")
