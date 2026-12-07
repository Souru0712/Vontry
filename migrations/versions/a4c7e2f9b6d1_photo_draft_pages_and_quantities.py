"""The photo draft to the owner's purpose (T4.18, C-72): pages and quantities.

Additive. `document_pages` holds the pages after the first of a several-page invoice (PD-67): the
document keeps page one, so every invoice stored before this is a one-page invoice as it was. A
document line keeps what arrived and what was accepted beside the invoiced quantity
(`received_qty_base`), with the reason for anything not accepted (RCV-FR-05/07); lines received
before this have none, and their receiving lines still say invoiced = arrived = accepted.

Revision ID: a4c7e2f9b6d1
Revises: d6f1b8e3a5c7
Create Date: 2026-12-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from app.db import Qty, UTCDateTime

revision = "a4c7e2f9b6d1"
down_revision = "d6f1b8e3a5c7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "document_pages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("tenant_id", sa.Integer(), nullable=False),
        sa.Column("document_id", sa.Integer(), nullable=False),
        sa.Column("page_no", sa.Integer(), nullable=False),
        sa.Column("storage_key", sa.String(length=500), nullable=False),
        sa.Column("content_type", sa.String(length=80), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("byte_size", sa.Integer(), nullable=False),
        sa.Column("uploaded_at", UTCDateTime(), nullable=False),
        sa.CheckConstraint("page_no >= 2", name="ck_document_pages_after_the_first"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("document_id", "page_no", name="uq_document_pages_page"),
    )
    with op.batch_alter_table("document_pages") as batch:
        batch.create_index("ix_document_pages_tenant_id", ["tenant_id"], unique=False)
        batch.create_index("ix_document_pages_document_id", ["document_id"], unique=False)
    with op.batch_alter_table("document_lines") as batch:
        batch.add_column(sa.Column("arrived_qty_base", Qty(), nullable=True))
        batch.add_column(sa.Column("accepted_qty_base", Qty(), nullable=True))
        batch.add_column(sa.Column("reject_reason", sa.String(length=200), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("document_lines") as batch:
        batch.drop_column("reject_reason")
        batch.drop_column("accepted_qty_base")
        batch.drop_column("arrived_qty_base")
    with op.batch_alter_table("document_pages") as batch:
        batch.drop_index("ix_document_pages_document_id")
        batch.drop_index("ix_document_pages_tenant_id")
    op.drop_table("document_pages")
