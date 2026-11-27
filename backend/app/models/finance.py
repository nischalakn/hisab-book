"""Personal finance ORM models: categories, expenses, budgets, alerts, savings."""

from datetime import date
from decimal import Decimal
import uuid
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, uuid_pk


class Category(TimestampMixin, Base):
    """Expense category; user_id IS NULL indicates a system default category."""

    __tablename__ = "category"
    __table_args__ = (
        UniqueConstraint("user_id", "name", name="uq_category_user_name"),
        Index(
            "uq_category_system_name",
            "name",
            unique=True,
            postgresql_where=text("user_id IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("login.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    icon: Mapped[str] = mapped_column(String(50), default="category", server_default="category", nullable=False)
    color: Mapped[str] = mapped_column(String(20), default="#64748b", server_default="#64748b", nullable=False)


class Expense(TimestampMixin, Base):
    """Individual user expense transaction."""

    __tablename__ = "expense"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_expense_amount_positive"),
        Index("ix_expense_user_date", "user_id", "expense_date"),
        Index("ix_expense_user_category", "user_id", "category_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("login.id", ondelete="CASCADE"),
        nullable=False,
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("category.id", ondelete="RESTRICT"),
        nullable=False,
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    expense_date: Mapped[date] = mapped_column(Date, nullable=False)
    description: Mapped[str] = mapped_column(String(500), default="", server_default="", nullable=False)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list, server_default="[]", nullable=False)

    category: Mapped["Category"] = relationship()


class Income(TimestampMixin, Base):
    """Individual user income transaction (salary, friend transfer, freelance, etc.)."""

    __tablename__ = "income"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_income_amount_positive"),
        Index("ix_income_user_date", "user_id", "income_date"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("login.id", ondelete="CASCADE"),
        nullable=False,
    )
    source: Mapped[str] = mapped_column(String(80), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    income_date: Mapped[date] = mapped_column(Date, nullable=False)
    description: Mapped[str] = mapped_column(String(500), default="", server_default="", nullable=False)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list, server_default="[]", nullable=False)


class Budget(TimestampMixin, Base):
    """Monthly spending limit per user and category (month stored as 1st of month)."""

    __tablename__ = "budget"
    __table_args__ = (
        UniqueConstraint("user_id", "category_id", "month", name="uq_budget_user_cat_month"),
        CheckConstraint("limit_amount > 0", name="ck_budget_limit_positive"),
        Index("ix_budget_user_month", "user_id", "month"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("login.id", ondelete="CASCADE"),
        nullable=False,
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("category.id", ondelete="CASCADE"),
        nullable=False,
    )
    month: Mapped[date] = mapped_column(Date, nullable=False)
    limit_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    category: Mapped["Category"] = relationship()


class AlertRule(TimestampMixin, Base):
    """Configurable budget threshold alert rule (category_id NULL applies to all)."""

    __tablename__ = "alert_rule"
    __table_args__ = (
        CheckConstraint(
            "threshold_percent >= 1 AND threshold_percent <= 200",
            name="ck_alert_rule_threshold_range",
        ),
        Index("ix_alert_rule_user", "user_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("login.id", ondelete="CASCADE"),
        nullable=False,
    )
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("category.id", ondelete="CASCADE"),
        nullable=True,
    )
    threshold_percent: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)

    category: Mapped["Category | None"] = relationship()


class SavingsGoal(TimestampMixin, Base):
    """User-defined savings target."""

    __tablename__ = "savings_goal"
    __table_args__ = (
        CheckConstraint("target_amount > 0", name="ck_savings_goal_target_positive"),
        Index("ix_savings_goal_user", "user_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("login.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    target_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    target_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    contributions: Mapped[list["SavingsContribution"]] = relationship(
        back_populates="goal",
        cascade="all, delete-orphan",
    )


class SavingsContribution(TimestampMixin, Base):
    """Individual deposit toward a savings goal."""

    __tablename__ = "savings_contribution"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_savings_contribution_amount_positive"),
        Index("ix_savings_contribution_goal", "goal_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    goal_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("savings_goal.id", ondelete="CASCADE"),
        nullable=False,
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    contributed_on: Mapped[date] = mapped_column(Date, nullable=False)
    note: Mapped[str] = mapped_column(String(255), default="", server_default="", nullable=False)

    goal: Mapped["SavingsGoal"] = relationship(back_populates="contributions")
