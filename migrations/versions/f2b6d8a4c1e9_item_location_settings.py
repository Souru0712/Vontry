"""DM-16 step 2 (T4.16, C-65, ADR-0099): item_locations takes the per-location fields that only
stock_items held: track mode, the current cost mirror, retail price, the POS's SKU, lead time.

Expand and backfill. stock_items keeps its columns, written alongside, until step 5 drops them.

Revision ID: f2b6d8a4c1e9
Revises: e7a2c9d4b1f8
Create Date: 2026-11-29
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from app.db import Qty

revision = "f2b6d8a4c1e9"
down_revision = "e7a2c9d4b1f8"
branch_labels = None
depends_on = None

MOVED = (
    "track_mode",
    "cost_per_base_cents",
    "retail_per_base_cents",
    "provider_variation_id",
    "lead_time_days",
)


def upgrade() -> None:
    # The stored enum type already exists, made for stock_items.track_mode.
    track_mode = sa.Enum("PROVIDER", "DERIVED", "MANUAL", name="trackmode", create_type=False)
    with op.batch_alter_table("item_locations") as batch:
        batch.add_column(sa.Column("track_mode", track_mode, nullable=True))
        batch.add_column(sa.Column("cost_per_base_cents", Qty(), nullable=True))
        batch.add_column(sa.Column("retail_per_base_cents", Qty(), nullable=True))
        batch.add_column(sa.Column("provider_variation_id", sa.String(length=120), nullable=True))
        batch.add_column(sa.Column("lead_time_days", sa.Integer(), nullable=True))
    for column in MOVED:
        op.execute(
            f"UPDATE item_locations SET {column} = (SELECT s.{column} FROM stock_items s"  # noqa: S608
            " WHERE s.item_location_id = item_locations.id)"
        )
    # A setting without a stock row (none is expected) takes the old defaults.
    op.execute("UPDATE item_locations SET track_mode = 'PROVIDER' WHERE track_mode IS NULL")
    op.execute(
        "UPDATE item_locations SET cost_per_base_cents = 0 WHERE cost_per_base_cents IS NULL"
    )
    op.execute("UPDATE item_locations SET lead_time_days = 2 WHERE lead_time_days IS NULL")
    with op.batch_alter_table("item_locations") as batch:
        batch.alter_column("track_mode", existing_type=track_mode, nullable=False)
        batch.alter_column("cost_per_base_cents", existing_type=Qty(), nullable=False)
        batch.alter_column("lead_time_days", existing_type=sa.Integer(), nullable=False)
        batch.create_index(
            "ix_item_locations_provider_variation_id", ["provider_variation_id"], unique=False
        )
        batch.create_check_constraint(
            "ck_item_locations_lead_time_days_not_negative",
            "CAST(lead_time_days AS NUMERIC) >= 0",
        )


def downgrade() -> None:
    with op.batch_alter_table("item_locations") as batch:
        batch.drop_constraint("ck_item_locations_lead_time_days_not_negative", type_="check")
        batch.drop_index("ix_item_locations_provider_variation_id")
        for column in reversed(MOVED):
            batch.drop_column(column)
