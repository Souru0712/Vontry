"""DM-16 step 3 (T4.16, C-65, ADR-0099): the eight references to stock_items name item_locations.

Contract, approved by the owner (C-65). Each row's stock item stands for exactly one location
setting (DM-5), so `item_location_id` is copied from it and `stock_item_id` dropped. The frozen
history (inventory_counts, inventory_events, alerts) keeps every row, re-pointed.

Revision ID: a3c7e1f5b9d2
Revises: f2b6d8a4c1e9
Create Date: 2026-11-29
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "a3c7e1f5b9d2"
down_revision = "f2b6d8a4c1e9"
branch_labels = None
depends_on = None

# table: (nullable, composite indexes on the reference: name -> second column)
TABLES = {
    "inventory_counts": (False, {"ix_counts_item_time": "counted_at"}),
    "alerts": (False, {}),
    "document_lines": (True, {}),
    "product_identifiers": (False, {}),
    "inventory_events": (False, {}),
    "stock_batches": (False, {"ix_batches_item_expiry": "expires_on"}),
    "promotions": (False, {}),
    "stock_aliases": (False, {}),
}
NAMES = {"fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s"}


def _foreign_key(table: str, column: str) -> str | None:
    for fk in sa.inspect(op.get_bind()).get_foreign_keys(table):
        if fk["constrained_columns"] == [column]:
            return fk["name"] or f"fk_{table}_{column}_{fk['referred_table']}"
    return None


def _move(
    table: str,
    nullable: bool,
    composite: dict[str, str],
    old: str,
    new: str,
    referent: str,
    through: str,
) -> None:
    """Add `new` naming `referent`, filled through the stock row mapping, then drop `old`."""
    with op.batch_alter_table(table) as batch:
        batch.add_column(sa.Column(new, sa.Integer(), nullable=True))
    op.execute(
        f"UPDATE {table} SET {new} = ({through} {table}.{old})"  # noqa: S608
    )
    fk = _foreign_key(table, old)
    with op.batch_alter_table(table, naming_convention=NAMES) as batch:
        for name in composite:
            batch.drop_index(name)
        batch.drop_index(f"ix_{table}_{old}")
        if fk:
            batch.drop_constraint(fk, type_="foreignkey")
        batch.drop_column(old)
        batch.alter_column(new, existing_type=sa.Integer(), nullable=nullable)
        batch.create_foreign_key(
            f"{table}_{new}_fkey", referent, [new], ["id"], ondelete="RESTRICT"
        )
        batch.create_index(f"ix_{table}_{new}", [new], unique=False)
        for name, second in composite.items():
            batch.create_index(name, [new, second], unique=False)


def upgrade() -> None:
    through = "SELECT s.item_location_id FROM stock_items s WHERE s.id ="
    for table, (nullable, composite) in TABLES.items():
        _move(
            table,
            nullable,
            composite,
            "stock_item_id",
            "item_location_id",
            "item_locations",
            through,
        )


def downgrade() -> None:
    back = "SELECT s.id FROM stock_items s WHERE s.item_location_id ="
    for table, (nullable, composite) in TABLES.items():
        _move(table, nullable, composite, "item_location_id", "stock_item_id", "stock_items", back)
