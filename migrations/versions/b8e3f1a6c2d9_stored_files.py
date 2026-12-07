"""ADR-0024 / C-48: kept files in the database, and when an invoice photo was deleted.

Additive. `stored_files` holds invoice photos, imported files and exports by storage key, so
the web service and the scheduler see the same files on a host whose disks are per service.

Revision ID: b8e3f1a6c2d9
Revises: c4d2e7f9a1b5
Create Date: 2026-11-27
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from app.db import UTCDateTime

revision = "b8e3f1a6c2d9"
down_revision = "c4d2e7f9a1b5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "stored_files",
        sa.Column("key", sa.String(length=500), nullable=False),
        sa.Column("content", sa.LargeBinary(), nullable=False),
        sa.Column("content_type", sa.String(length=120), nullable=False),
        sa.Column("byte_size", sa.Integer(), nullable=False),
        sa.Column("stored_at", UTCDateTime(), nullable=False),
        sa.PrimaryKeyConstraint("key"),
    )
    with op.batch_alter_table("documents") as batch:
        batch.add_column(sa.Column("photo_deleted_at", UTCDateTime(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("documents") as batch:
        batch.drop_column("photo_deleted_at")
    op.drop_table("stored_files")
