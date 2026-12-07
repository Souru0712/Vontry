"""DM-16 step 1 (T4.16, C-65, ADR-0099): drop users.tenant_id and the legacy tenants.plan.

Contract, approved by the owner (C-65). A person reaches a business only through a membership
(ADR-0028); plans are data since T4.01 (ADR-0089), so nothing reads either column.

Revision ID: d1f4a8c3e6b2
Revises: b8e3f1a6c2d9
Create Date: 2026-11-29
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "d1f4a8c3e6b2"
down_revision = "b8e3f1a6c2d9"
branch_labels = None
depends_on = None

PLAN = sa.Enum("TRIAL", "STARTER", "PRO", "CANCELED", name="plan")


def _foreign_key(table: str, column: str) -> str | None:
    """The foreign key on table.column as this database names it (SQLite reflects it unnamed)."""
    for fk in sa.inspect(op.get_bind()).get_foreign_keys(table):
        if fk["constrained_columns"] == [column]:
            return fk["name"] or f"fk_{table}_{column}_{fk['referred_table']}"
    return None


def upgrade() -> None:
    # SQLite rebuilds the table in batch mode and would copy the index and the key across.
    fk = _foreign_key("users", "tenant_id")
    with op.batch_alter_table(
        "users",
        naming_convention={"fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s"},
    ) as batch:
        batch.drop_index("ix_users_tenant_id")
        if fk:
            batch.drop_constraint(fk, type_="foreignkey")
        batch.drop_column("tenant_id")
    with op.batch_alter_table("tenants") as batch:
        batch.drop_column("plan")
    if op.get_bind().dialect.name == "postgresql":
        PLAN.drop(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    # Back as nullable columns: a person's first membership stands in for the business they
    # signed up with, and every business reads as Pro, the old default.
    if op.get_bind().dialect.name == "postgresql":
        PLAN.create(op.get_bind(), checkfirst=True)
    with op.batch_alter_table("tenants") as batch:
        batch.add_column(sa.Column("plan", PLAN, nullable=True))
    op.execute("UPDATE tenants SET plan = 'PRO'")
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("tenant_id", sa.Integer(), nullable=True))
        batch.create_foreign_key("fk_users_tenant_id_tenants", "tenants", ["tenant_id"], ["id"])
        batch.create_index("ix_users_tenant_id", ["tenant_id"])
    op.execute(
        "UPDATE users SET tenant_id = (SELECT m.tenant_id FROM memberships m "
        "WHERE m.user_id = users.id ORDER BY m.id LIMIT 1)"
    )
