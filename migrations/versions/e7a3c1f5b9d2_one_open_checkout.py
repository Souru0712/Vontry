"""One open Checkout page a business, and a second subscription as an exception (ADR-0113).

Additive.
- `tenants.stripe_checkout_session_id`: the last Checkout page begun, closed before another opens.
- The exceptions type CHECK gains `second_subscription`.

Revision ID: e7a3c1f5b9d2
Revises: c9e4a7b2d5f8
Create Date: 2026-12-25
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "e7a3c1f5b9d2"
down_revision = "c9e4a7b2d5f8"
branch_labels = None
depends_on = None

BEFORE = (
    "'unmapped_product', 'negative_balance', 'count_variance_high', 'batch_expired_unresolved',"
    " 'batch_shortfall', 'sync_failure', 'pos_reconciliation_mismatch', 'receiving_discrepancy',"
    " 'price_variance', 'balance_drift', 'missing_cost', 'conversion_missing', 'sales_missing',"
    " 'sales_source_overlap', 'out_of_stock', 'low_stock', 'stale_count', 'waste_risk',"
    " 'expiring_soon', 'adjustment_review', 'job_failed'"
)
AFTER = BEFORE + ", 'second_subscription'"
OPEN = "status IN ('open', 'acknowledged')"


def _exception_types(types: str) -> None:
    with op.batch_alter_table("exceptions") as batch:
        batch.drop_constraint("ck_exceptions_type", type_="check")
        batch.create_check_constraint("ck_exceptions_type", f"type IN ({types})")
    # Rebuilt explicitly: a table rebuild must not leave this index without its WHERE.
    op.drop_index("uq_exceptions_open", table_name="exceptions")
    op.create_index(
        "uq_exceptions_open",
        "exceptions",
        ["tenant_id", "type", "subject_type", "subject_id"],
        unique=True,
        sqlite_where=sa.text(OPEN),
        postgresql_where=sa.text(OPEN),
    )


def upgrade() -> None:
    with op.batch_alter_table("tenants") as batch:
        batch.add_column(
            sa.Column("stripe_checkout_session_id", sa.String(length=255), nullable=True)
        )
    _exception_types(AFTER)


def downgrade() -> None:
    op.execute("DELETE FROM exceptions WHERE type = 'second_subscription'")
    _exception_types(BEFORE)
    with op.batch_alter_table("tenants") as batch:
        batch.drop_column("stripe_checkout_session_id")
