"""DM-16 step 5 (T4.16, C-65, ADR-0099): stock_items is dropped.

Contract, approved by the owner (C-65). Nothing reads it since step 4: stock is held on the
location settings, its quantity is the ledger's balance. Exceptions about stock named the stock
row by id (subject_type "stock_item"); they are renamed to the row's setting, which is what the
code since step 4 writes. Take a backup immediately before running this in production (G-R1).

The downgrade rebuilds the table from the settings, their items and their balances, each row
with its setting's id, so exceptions keep pointing at the same row.

Revision ID: c8e2a4f6d1b3
Revises: b5d9f3a7c2e4
Create Date: 2026-12-02
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from app.db import Qty, UTCDateTime

revision = "c8e2a4f6d1b3"
down_revision = "b5d9f3a7c2e4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Before the rows go: an exception about a stock row is about its setting.
    op.execute(
        "UPDATE exceptions SET subject_id = ("
        "SELECT CAST(s.item_location_id AS VARCHAR(64)) FROM stock_items s"
        " WHERE CAST(s.id AS VARCHAR(64)) = exceptions.subject_id)"
        " WHERE subject_type = 'stock_item' AND EXISTS ("
        "SELECT 1 FROM stock_items s WHERE CAST(s.id AS VARCHAR(64)) = exceptions.subject_id"
        " AND s.item_location_id IS NOT NULL)"
    )
    op.drop_table("stock_items")


def downgrade() -> None:
    dimension = sa.Enum("COUNT", "WEIGHT", "VOLUME", name="dimension", create_type=False)
    track_mode = sa.Enum("PROVIDER", "DERIVED", "MANUAL", name="trackmode", create_type=False)
    op.create_table(
        "stock_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("tenant_id", sa.Integer(), nullable=False),
        sa.Column("location_id", sa.Integer(), nullable=False),
        sa.Column("slug", sa.String(length=160), nullable=False),
        sa.Column("name", sa.String(length=300), nullable=False),
        sa.Column("category", sa.String(length=200), nullable=True),
        sa.Column("dimension", dimension, nullable=False),
        sa.Column("stock_unit", sa.String(length=16), nullable=False),
        sa.Column("track_mode", track_mode, nullable=False),
        sa.Column("qty_base", Qty(), nullable=False),
        sa.Column("reorder_point_base", Qty(), nullable=False),
        sa.Column("par_level_base", Qty(), nullable=True),
        sa.Column("cost_per_base_cents", Qty(), nullable=False),
        sa.Column("provider_variation_id", sa.String(length=120), nullable=True),
        sa.Column("supplier", sa.String(length=200), nullable=True),
        sa.Column("lead_time_days", sa.Integer(), nullable=False),
        sa.Column("receive_unit", sa.String(length=16), nullable=False),
        sa.Column("pack_size_base", Qty(), nullable=True),
        sa.Column("last_counted_at", UTCDateTime(), nullable=True),
        sa.Column("last_synced_at", UTCDateTime(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("tracks_expiry", sa.Boolean(), nullable=True),
        sa.Column("retail_per_base_cents", Qty(), nullable=True),
        sa.Column("inventory_item_id", sa.Integer(), nullable=True),
        sa.Column("item_location_id", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "CAST(lead_time_days AS NUMERIC) >= 0",
            name="ck_stock_items_lead_time_days_not_negative",
        ),
        sa.CheckConstraint(
            "CAST(pack_size_base AS NUMERIC) > 0", name="ck_stock_items_pack_size_base_positive"
        ),
        sa.CheckConstraint(
            "CAST(par_level_base AS NUMERIC) >= 0",
            name="ck_stock_items_par_level_base_not_negative",
        ),
        sa.CheckConstraint(
            "CAST(reorder_point_base AS NUMERIC) >= 0",
            name="ck_stock_items_reorder_point_base_not_negative",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenants.id"], name="stock_items_tenant_id_fkey", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["location_id"],
            ["locations.id"],
            name="stock_items_location_id_fkey",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["inventory_item_id"],
            ["inventory_items.id"],
            name="stock_items_inventory_item_id_fkey",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["item_location_id"],
            ["item_locations.id"],
            name="stock_items_item_location_id_fkey",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("item_location_id", name="uq_stock_items_item_location_id"),
        sa.UniqueConstraint("tenant_id", "location_id", "slug"),
    )
    with op.batch_alter_table("stock_items") as batch:
        batch.create_index("ix_stock_items_inventory_item_id", ["inventory_item_id"])
        batch.create_index("ix_stock_items_location_id", ["location_id"])
        batch.create_index("ix_stock_items_provider_variation_id", ["provider_variation_id"])
        batch.create_index("ix_stock_items_tenant_id", ["tenant_id"])
        batch.create_index("ix_stock_items_tenant_location", ["tenant_id", "location_id"])
    postgres = op.get_bind().dialect.name == "postgresql"
    # The item's dimension is a lowercase string; the old column is the enum, which Postgres will
    # not fill from text without a cast.
    dimension_sql = "CAST(UPPER(ii.dimension) AS dimension)" if postgres else "UPPER(ii.dimension)"
    op.execute(
        "INSERT INTO stock_items (id, tenant_id, location_id, slug, name, category, dimension,"  # noqa: S608 (constants of this file)
        " stock_unit, track_mode, qty_base, reorder_point_base, par_level_base,"
        " cost_per_base_cents, provider_variation_id, supplier, lead_time_days, receive_unit,"
        " pack_size_base, last_counted_at, last_synced_at, is_active, tracks_expiry,"
        " retail_per_base_cents, inventory_item_id, item_location_id)"
        " SELECT il.id, il.tenant_id, il.location_id, ii.slug, ii.name, c.name,"
        f" {dimension_sql}, ii.display_unit, il.track_mode, COALESCE(b.qty_base, 0),"
        " il.reorder_point_base, il.par_level_base, il.cost_per_base_cents,"
        " il.provider_variation_id, il.supplier, il.lead_time_days, il.receive_unit,"
        " il.pack_size_base, il.last_counted_at, NULL, il.is_active, ii.tracks_expiry,"
        " il.retail_per_base_cents, ii.id, il.id"
        " FROM item_locations il"
        " JOIN inventory_items ii ON ii.id = il.inventory_item_id"
        " LEFT JOIN inventory_categories c ON c.id = ii.category_id"
        " LEFT JOIN stock_balances b ON b.location_id = il.location_id"
        " AND b.inventory_item_id = il.inventory_item_id"
    )
    if postgres:
        op.execute(
            "SELECT setval(pg_get_serial_sequence('stock_items', 'id'),"
            " COALESCE((SELECT MAX(id) FROM stock_items), 0) + 1, false)"
        )
