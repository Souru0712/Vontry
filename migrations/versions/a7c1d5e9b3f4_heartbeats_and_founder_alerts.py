"""Monitoring (T4.10, OBS-03, OBS-06): the scheduler's heartbeat and the founder alerts sent.

Additive. One row per background process kind with when it last reported; one row per alert
emailed to the founders, so the same problems are not resent within a day.

Revision ID: a7c1d5e9b3f4
Revises: f6b9c4e2a8d3
Create Date: 2026-11-27
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from app.db import UTCDateTime

revision = "a7c1d5e9b3f4"
down_revision = "f6b9c4e2a8d3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "heartbeats",
        sa.Column("name", sa.String(length=40), nullable=False),
        sa.Column("beat_at", UTCDateTime(), nullable=False),
        sa.PrimaryKeyConstraint("name"),
    )
    op.create_table(
        "founder_alerts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("fingerprint", sa.String(length=64), nullable=False),
        sa.Column("lines", sa.Text(), nullable=False),
        sa.Column("sent_at", UTCDateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("founder_alerts")
    op.drop_table("heartbeats")
