"""Square's copies deleted 30 days after a disconnect (T4.12, C-82, ADR-0107).

Additive. A connection records when it ended (disconnected or revoked), when what was copied from
the POS was deleted, and when the Owners were told of a disconnect. A connection that had already
ended counts from this upgrade, so its business gets the full 30 days. `delete_pos_copies` joins
the job kinds (CHECK and the pending index rebuilt).

Revision ID: c9e4a7b2d5f8
Revises: a4c7e2f9b6d1
Create Date: 2026-12-11
"""

from __future__ import annotations

from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

from app.db import UTCDateTime

revision = "c9e4a7b2d5f8"
down_revision = "a4c7e2f9b6d1"
branch_labels = None
depends_on = None

BEFORE = (
    "'evaluate_exceptions', 'send_alert_digest', 'send_weekly_report', 'extract_document',"
    " 'verify_ledger', 'consume_sale', 'connection_revoked_email', 'reprocess_mapping',"
    " 'ingest_orders', 'refresh_catalog', 'reconcile_orders', 'reprocess_recipe',"
    " 'sync_subscription', 'export_data', 'delete_business'"
)
AFTER = BEFORE + ", 'delete_pos_copies'"
PENDING = "status = 'pending' AND dedupe_key IS NOT NULL"


def _job_kinds(kinds: str) -> None:
    with op.batch_alter_table("jobs") as batch:
        batch.drop_constraint("ck_jobs_kind", type_="check")
        batch.create_check_constraint("ck_jobs_kind", f"kind IN ({kinds})")
    # Rebuilt explicitly: a table rebuild must not leave this index without its WHERE.
    op.drop_index("uq_jobs_pending", table_name="jobs")
    op.create_index(
        "uq_jobs_pending",
        "jobs",
        ["tenant_id", "kind", "dedupe_key"],
        unique=True,
        sqlite_where=sa.text(PENDING),
        postgresql_where=sa.text(PENDING),
    )


def upgrade() -> None:
    with op.batch_alter_table("provider_connections") as batch:
        batch.add_column(sa.Column("ended_at", UTCDateTime(), nullable=True))
        batch.add_column(sa.Column("copies_deleted_at", UTCDateTime(), nullable=True))
        batch.add_column(sa.Column("owners_told_at", UTCDateTime(), nullable=True))
    connections = sa.table(
        "provider_connections", sa.column("status", sa.String), sa.column("ended_at", UTCDateTime())
    )
    op.execute(
        connections.update()
        .where(connections.c.status != "active")
        .values(ended_at=datetime.now(UTC))
    )
    _job_kinds(AFTER)


def downgrade() -> None:
    op.execute("DELETE FROM jobs WHERE kind = 'delete_pos_copies'")
    _job_kinds(BEFORE)
    with op.batch_alter_table("provider_connections") as batch:
        batch.drop_column("owners_told_at")
        batch.drop_column("copies_deleted_at")
        batch.drop_column("ended_at")
