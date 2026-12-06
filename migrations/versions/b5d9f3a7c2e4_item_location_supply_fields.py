"""DM-16 step 2b (T4.16, C-65, ADR-0099): item_locations also takes the supplier as typed, how
deliveries arrive (receive unit, pack size) and when the item was last counted there.

Expand and backfill; stock_items keeps its columns, written alongside, until step 5.

Revision ID: b5d9f3a7c2e4
Revises: a3c7e1f5b9d2
Create Date: 2026-12-02
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from app.db import Qty, UTCDateTime

revision = "b5d9f3a7c2e4"
down_revision = "a3c7e1f5b9d2"
branch_labels = None
depends_on = None

MOVED = ("supplier", "receive_unit", "pack_size_base", "last_counted_at")


def upgrade() -> None:
    with op.batch_alter_table("item_locations") as batch:
        batch.add_column(sa.Column("supplier", sa.String(length=200), nullable=True))
        batch.add_column(sa.Column("receive_unit", sa.String(length=16), nullable=True))
        batch.add_column(sa.Column("pack_size_base", Qty(), nullable=True))
        batch.add_column(sa.Column("last_counted_at", UTCDateTime(), nullable=True))
    for column in MOVED:
        op.execute(
            f"UPDATE item_locations SET {column} = (SELECT s.{column} FROM stock_items s"  # noqa: S608
            " WHERE s.item_location_id = item_locations.id)"
        )
    op.execute("UPDATE item_locations SET receive_unit = 'each' WHERE receive_unit IS NULL")
    with op.batch_alter_table("item_locations") as batch:
        batch.alter_column("receive_unit", existing_type=sa.String(length=16), nullable=False)
        batch.create_check_constraint(
            "ck_item_locations_pack_size_base_positive", "CAST(pack_size_base AS NUMERIC) > 0"
        )


def downgrade() -> None:
    with op.batch_alter_table("item_locations") as batch:
        batch.drop_constraint("ck_item_locations_pack_size_base_positive", type_="check")
        for column in reversed(MOVED):
            batch.drop_column(column)
