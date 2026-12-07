"""T4.04 run: when a cancelled subscription ends, so the plan page says so instead of "Renews".

Additive. Stripe's Customer Portal cancels at the period's end: the subscription stays active
until `cancel_at`, and the account must not promise a renewal meanwhile.

Revision ID: c4d2e7f9a1b5
Revises: a7c1d5e9b3f4
Create Date: 2026-11-27
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from app.db import UTCDateTime

revision = "c4d2e7f9a1b5"
down_revision = "a7c1d5e9b3f4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("tenants") as batch:
        batch.add_column(sa.Column("subscription_ends_at", UTCDateTime(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("tenants") as batch:
        batch.drop_column("subscription_ends_at")
