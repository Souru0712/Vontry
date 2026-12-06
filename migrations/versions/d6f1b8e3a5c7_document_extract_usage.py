"""documents.extract_usage (T4.15): the tokens every reading of an invoice used.

The extraction trial reports cost per invoice from what the API said each reading used, summed
over re-reads, as JSON shaped like the API's usage ({"input_tokens": n, "output_tokens": n}).
Additive and nullable: invoices read before this, or entered by hand, have none.

Revision ID: d6f1b8e3a5c7
Revises: c8e2a4f6d1b3
Create Date: 2026-12-03
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "d6f1b8e3a5c7"
down_revision = "c8e2a4f6d1b3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("documents") as batch:
        batch.add_column(sa.Column("extract_usage", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("documents") as batch:
        batch.drop_column("extract_usage")
