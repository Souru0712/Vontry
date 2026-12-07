"""Daily movement totals (T4.14, PD-66, ADR-0100): movement_days, backfilled from the movements,
and two indexes the load test found missing (a location's movements by time; a sale's revisions).

One row per item, location, business day (the location's, ADR-0027), movement type (a reversal
under the type it undid) and expired flag (waste logged with the "expiration" reason): how many
movements, their quantity in base units x 10,000, and their values at their own costs, rounded
to whole cents each and summed by sign, with how many had no cost. From here on the posting
service keeps it (`app/ledger/daily.py`).

Additive. The backfill writes with SQL, not through app/ledger: a migration must not depend on
application code that will keep changing. Its rules are `app/ledger/daily.py`'s.

Revision ID: e7a2c9d4b1f8
Revises: d1f4a8c3e6b2
Create Date: 2026-11-29
"""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import sqlalchemy as sa
from alembic import op

from app.db import Qty, UTCDateTime

revision = "e7a2c9d4b1f8"
down_revision = "d1f4a8c3e6b2"
branch_labels = None
depends_on = None

PLACES = Decimal("0.0001")
BATCH = 2000

locations = sa.table(
    "locations",
    sa.column("id"),
    sa.column("timezone"),
    sa.column("business_day_cutoff_hour"),
)
movements = sa.table(
    "inventory_movements",
    sa.column("id"),
    sa.column("tenant_id"),
    sa.column("transaction_id"),
    sa.column("location_id"),
    sa.column("inventory_item_id"),
    sa.column("movement_type"),
    sa.column("qty_base", Qty()),
    sa.column("unit_cost_snapshot", Qty()),
    sa.column("reverses_movement_id"),
    sa.column("occurred_at", UTCDateTime()),
)
transactions = sa.table(
    "inventory_transactions", sa.column("id"), sa.column("source_type"), sa.column("source_id")
)
waste_events = sa.table("waste_events", sa.column("id"), sa.column("reason_id"))
waste_reasons = sa.table("waste_reasons", sa.column("id"), sa.column("code"))


def upgrade() -> None:
    op.create_table(
        "movement_days",
        sa.Column(
            "location_id",
            sa.Integer(),
            sa.ForeignKey("locations.id", ondelete="RESTRICT"),
            primary_key=True,
        ),
        sa.Column(
            "inventory_item_id",
            sa.Integer(),
            sa.ForeignKey("inventory_items.id", ondelete="RESTRICT"),
            primary_key=True,
        ),
        sa.Column("business_date", sa.Date(), primary_key=True),
        sa.Column("movement_type", sa.String(24), primary_key=True),
        sa.Column("expired", sa.Boolean(), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.Integer(),
            sa.ForeignKey("tenants.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("movements", sa.Integer(), nullable=False),
        sa.Column("qty_e4", sa.BigInteger(), nullable=False),
        sa.Column("short_cents", sa.BigInteger(), nullable=False),
        sa.Column("over_cents", sa.BigInteger(), nullable=False),
        sa.Column("uncosted", sa.Integer(), nullable=False),
        sa.CheckConstraint("movements > 0", name="ck_movement_days_movements_positive"),
        sa.CheckConstraint("short_cents <= 0", name="ck_movement_days_short_cents_not_positive"),
        sa.CheckConstraint("over_cents >= 0", name="ck_movement_days_over_cents_not_negative"),
        sa.CheckConstraint("uncosted >= 0", name="ck_movement_days_uncosted_not_negative"),
    )
    op.create_index("ix_movement_days_tenant_id", "movement_days", ["tenant_id"])
    op.create_index(
        "ix_movement_days_place_day",
        "movement_days",
        ["tenant_id", "location_id", "business_date"],
    )
    # A location's movements over a window, every item: the item-first index cannot seek on time.
    op.create_index(
        "ix_inventory_movements_place_time",
        "inventory_movements",
        ["tenant_id", "location_id", "occurred_at"],
    )
    # A sale's revisions, looked up by every consumption, tenant first (SQLite's planner).
    op.create_index(
        "ix_sales_transactions_reference",
        "sales_transactions",
        ["tenant_id", "sales_source_id", "source_reference"],
    )
    _backfill()


def _backfill() -> None:
    bind = op.get_bind()
    places = {
        row.id: (ZoneInfo(row.timezone), row.business_day_cutoff_hour)
        for row in bind.execute(sa.select(locations))
    }
    expired = {
        str(event_id)
        for (event_id,) in bind.execute(
            sa.select(waste_events.c.id)
            .join(waste_reasons, waste_reasons.c.id == waste_events.c.reason_id)
            .where(waste_reasons.c.code == "expiration")
        )
    }
    original = movements.alias("original")
    # The option goes on the statement: Connection.execution_options() changes the migration's
    # shared connection in place, and on Postgres every later statement, Alembic's version
    # update included, would then run through a server-side cursor and fail.
    rows = bind.execute(
        sa.select(
            movements.c.tenant_id,
            movements.c.location_id,
            movements.c.inventory_item_id,
            movements.c.occurred_at,
            movements.c.movement_type,
            original.c.movement_type,
            movements.c.qty_base,
            movements.c.unit_cost_snapshot,
            transactions.c.source_type,
            transactions.c.source_id,
        )
        .join(transactions, transactions.c.id == movements.c.transaction_id)
        .outerjoin(original, original.c.id == movements.c.reverses_movement_id)
        .execution_options(yield_per=BATCH)
    )
    sums: dict[tuple, list[int]] = defaultdict(lambda: [0, 0, 0, 0, 0, 0])
    for tenant_id, location_id, item_id, at, kind, undid, qty, cost, source_type, source_id in rows:
        zone, cutoff = places[location_id]
        local = at.astimezone(zone)
        day = local.date() - timedelta(days=1) if local.hour < cutoff else local.date()
        stored_qty = Decimal(str(qty)).quantize(PLACES)
        stored_cost = Decimal(str(cost)).quantize(PLACES)
        cents = int((stored_qty * stored_cost).quantize(Decimal("1")))
        is_expired = source_type == "waste_event" and source_id in expired
        found = sums[(location_id, item_id, day, undid or kind, is_expired, tenant_id)]
        found[0] += 1
        found[1] += int(stored_qty.scaleb(4))
        found[2] += min(cents, 0)
        found[3] += max(cents, 0)
        found[4] += 1 if stored_cost == 0 else 0
    days = sa.table(
        "movement_days",
        sa.column("location_id"),
        sa.column("inventory_item_id"),
        sa.column("business_date"),
        sa.column("movement_type"),
        sa.column("expired"),
        sa.column("tenant_id"),
        sa.column("movements"),
        sa.column("qty_e4"),
        sa.column("short_cents"),
        sa.column("over_cents"),
        sa.column("uncosted"),
    )
    values = [
        {
            "location_id": location_id,
            "inventory_item_id": item_id,
            "business_date": day,
            "movement_type": kind,
            "expired": is_expired,
            "tenant_id": tenant_id,
            "movements": found[0],
            "qty_e4": found[1],
            "short_cents": found[2],
            "over_cents": found[3],
            "uncosted": found[4],
        }
        for (location_id, item_id, day, kind, is_expired, tenant_id), found in sums.items()
    ]
    for start in range(0, len(values), BATCH):
        bind.execute(sa.insert(days), values[start : start + BATCH])


def downgrade() -> None:
    op.drop_index("ix_sales_transactions_reference", table_name="sales_transactions")
    op.drop_index("ix_inventory_movements_place_time", table_name="inventory_movements")
    op.drop_index("ix_movement_days_place_day", table_name="movement_days")
    op.drop_index("ix_movement_days_tenant_id", table_name="movement_days")
    op.drop_table("movement_days")
