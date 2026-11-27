"""Add income table and tags JSON columns to expense and shared_expense.

Revision ID: 0002_income_tags
Revises: 0001_initial_schema
Create Date: 2026-11-27
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0002_income_tags"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "income",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source", sa.String(length=80), nullable=False),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("income_date", sa.Date(), nullable=False),
        sa.Column("description", sa.String(length=500), server_default="", nullable=False),
        sa.Column("tags", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_income_amount_positive"),
        sa.ForeignKeyConstraint(["user_id"], ["login.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_income_user_date", "income", ["user_id", "income_date"], unique=False)

    op.add_column("expense", sa.Column("tags", sa.JSON(), server_default="[]", nullable=False))
    op.add_column("shared_expense", sa.Column("tags", sa.JSON(), server_default="[]", nullable=False))


def downgrade() -> None:
    op.drop_column("shared_expense", "tags")
    op.drop_column("expense", "tags")
    op.drop_index("ix_income_user_date", table_name="income")
    op.drop_table("income")
