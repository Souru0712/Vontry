"""Links that open sign-up (T4.19, C-127).

Additive: one table of links that still work. A link names an email address and a plan, and only
its token's hash is stored; the row is deleted once the link is used, withdrawn or expired.

Revision ID: d3f8b1c6a9e4
Revises: c9e4a7b2d5f8
Create Date: 2026-12-31
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from app.db import UTCDateTime

revision = "d3f8b1c6a9e4"
down_revision = "c9e4a7b2d5f8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "signup_links",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("plan_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("created_at", UTCDateTime(), nullable=False),
        sa.Column("expires_at", UTCDateTime(), nullable=False),
        sa.ForeignKeyConstraint(["plan_id"], ["plans.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("email"),
        sa.UniqueConstraint("token_hash"),
    )


def downgrade() -> None:
    op.drop_table("signup_links")
