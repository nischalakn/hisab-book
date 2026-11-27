"""Initial schema and default category seed.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-11-27
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "login",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("username"),
    )
    op.create_index("ix_login_username", "login", ["username"], unique=True)

    op.create_table(
        "user_profile",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("currency", sa.String(length=10), server_default="INR", nullable=False),
        sa.Column("timezone", sa.String(length=64), server_default="Asia/Kolkata", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["login.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_user_profile_email", "user_profile", ["email"], unique=True)

    op.create_table(
        "category",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("icon", sa.String(length=50), server_default="category", nullable=False),
        sa.Column("color", sa.String(length=20), server_default="#64748b", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["login.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "name", name="uq_category_user_name"),
    )
    op.create_index("ix_category_user_id", "category", ["user_id"], unique=False)
    op.create_index(
        "uq_category_system_name",
        "category",
        ["name"],
        unique=True,
        postgresql_where=sa.text("user_id IS NULL"),
    )

    op.create_table(
        "expense",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("category_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("expense_date", sa.Date(), nullable=False),
        sa.Column("description", sa.String(length=500), server_default="", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_expense_amount_positive"),
        sa.ForeignKeyConstraint(["category_id"], ["category.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["login.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_expense_user_category", "expense", ["user_id", "category_id"], unique=False)
    op.create_index("ix_expense_user_date", "expense", ["user_id", "expense_date"], unique=False)

    op.create_table(
        "budget",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("category_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("month", sa.Date(), nullable=False),
        sa.Column("limit_amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("limit_amount > 0", name="ck_budget_limit_positive"),
        sa.ForeignKeyConstraint(["category_id"], ["category.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["login.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "category_id", "month", name="uq_budget_user_cat_month"),
    )
    op.create_index("ix_budget_user_month", "budget", ["user_id", "month"], unique=False)

    op.create_table(
        "alert_rule",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("category_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("threshold_percent", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("threshold_percent >= 1 AND threshold_percent <= 200", name="ck_alert_rule_threshold_range"),
        sa.ForeignKeyConstraint(["category_id"], ["category.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["login.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_alert_rule_user", "alert_rule", ["user_id"], unique=False)

    op.create_table(
        "savings_goal",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("target_amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("target_date", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("target_amount > 0", name="ck_savings_goal_target_positive"),
        sa.ForeignKeyConstraint(["user_id"], ["login.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_savings_goal_user", "savings_goal", ["user_id"], unique=False)

    op.create_table(
        "savings_contribution",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("goal_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("contributed_on", sa.Date(), nullable=False),
        sa.Column("note", sa.String(length=255), server_default="", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_savings_contribution_amount_positive"),
        sa.ForeignKeyConstraint(["goal_id"], ["savings_goal.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_savings_contribution_goal", "savings_contribution", ["goal_id"], unique=False)

    op.create_table(
        "expense_group",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["created_by"], ["login.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "group_member",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("group_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["group_id"], ["expense_group.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["login.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("group_id", "user_id", name="uq_group_member_group_user"),
    )
    op.create_index("ix_group_member_user", "group_member", ["user_id"], unique=False)

    op.create_table(
        "shared_expense",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("group_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("paid_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("category_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("split_type", sa.String(length=20), server_default="equal", nullable=False),
        sa.Column("description", sa.String(length=500), server_default="", nullable=False),
        sa.Column("expense_date", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_shared_expense_amount_positive"),
        sa.CheckConstraint("split_type IN ('equal', 'exact', 'percentage')", name="ck_shared_expense_split_type"),
        sa.ForeignKeyConstraint(["category_id"], ["category.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["group_id"], ["expense_group.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["paid_by"], ["login.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_shared_expense_group_date", "shared_expense", ["group_id", "expense_date"], unique=False)

    op.create_table(
        "expense_split",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("shared_expense_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("share_amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("share_percent", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("share_amount >= 0", name="ck_expense_split_amount_non_negative"),
        sa.CheckConstraint(
            "share_percent IS NULL OR (share_percent >= 0 AND share_percent <= 100)",
            name="ck_expense_split_percent_range",
        ),
        sa.ForeignKeyConstraint(["shared_expense_id"], ["shared_expense.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["login.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("shared_expense_id", "user_id", name="uq_expense_split_expense_user"),
    )

    op.create_table(
        "settlement",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("group_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("from_user", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("to_user", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("settled_on", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_settlement_amount_positive"),
        sa.CheckConstraint("from_user <> to_user", name="ck_settlement_distinct_users"),
        sa.ForeignKeyConstraint(["group_id"], ["expense_group.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["from_user"], ["login.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["to_user"], ["login.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_settlement_group", "settlement", ["group_id"], unique=False)

    # Seed system default categories
    op.execute(
        """
        INSERT INTO category (id, user_id, name, icon, color)
        VALUES
            ('11111111-1111-1111-1111-111111111101', NULL, 'Food', 'restaurant', '#ef4444'),
            ('11111111-1111-1111-1111-111111111102', NULL, 'Transport', 'directions_car', '#3b82f6'),
            ('11111111-1111-1111-1111-111111111103', NULL, 'Entertainment', 'movie', '#a855f7'),
            ('11111111-1111-1111-1111-111111111104', NULL, 'Bills', 'receipt_long', '#f59e0b'),
            ('11111111-1111-1111-1111-111111111105', NULL, 'Shopping', 'shopping_bag', '#ec4899'),
            ('11111111-1111-1111-1111-111111111106', NULL, 'Health', 'medical_services', '#10b981'),
            ('11111111-1111-1111-1111-111111111107', NULL, 'Other', 'category', '#64748b')
        ON CONFLICT (name) WHERE user_id IS NULL DO NOTHING;
        """
    )


def downgrade() -> None:
    op.drop_index("ix_settlement_group", table_name="settlement")
    op.drop_table("settlement")
    op.drop_table("expense_split")
    op.drop_index("ix_shared_expense_group_date", table_name="shared_expense")
    op.drop_table("shared_expense")
    op.drop_index("ix_group_member_user", table_name="group_member")
    op.drop_table("group_member")
    op.drop_table("expense_group")
    op.drop_index("ix_savings_contribution_goal", table_name="savings_contribution")
    op.drop_table("savings_contribution")
    op.drop_index("ix_savings_goal_user", table_name="savings_goal")
    op.drop_table("savings_goal")
    op.drop_index("ix_alert_rule_user", table_name="alert_rule")
    op.drop_table("alert_rule")
    op.drop_index("ix_budget_user_month", table_name="budget")
    op.drop_table("budget")
    op.drop_index("ix_expense_user_date", table_name="expense")
    op.drop_index("ix_expense_user_category", table_name="expense")
    op.drop_table("expense")
    op.drop_index("uq_category_system_name", table_name="category")
    op.drop_index("ix_category_user_id", table_name="category")
    op.drop_table("category")
    op.drop_index("ix_user_profile_email", table_name="user_profile")
    op.drop_table("user_profile")
    op.drop_index("ix_login_username", table_name="login")
    op.drop_table("login")
