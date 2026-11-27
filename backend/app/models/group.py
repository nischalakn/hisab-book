"""Group expense sharing and settlement ORM models."""

from datetime import date, datetime
from decimal import Decimal
import uuid
from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    JSON,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, uuid_pk


class ExpenseGroup(TimestampMixin, Base):
    """Group for sharing expenses among multiple users."""

    __tablename__ = "expense_group"

    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("login.id", ondelete="CASCADE"),
        nullable=False,
    )

    members: Mapped[list["GroupMember"]] = relationship(
        back_populates="group",
        cascade="all, delete-orphan",
    )
    shared_expenses: Mapped[list["SharedExpense"]] = relationship(
        back_populates="group",
        cascade="all, delete-orphan",
    )
    settlements: Mapped[list["Settlement"]] = relationship(
        back_populates="group",
        cascade="all, delete-orphan",
    )


class GroupMember(TimestampMixin, Base):
    """Membership link between a user and an expense group."""

    __tablename__ = "group_member"
    __table_args__ = (
        UniqueConstraint("group_id", "user_id", name="uq_group_member_group_user"),
        Index("ix_group_member_user", "user_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    group_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("expense_group.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("login.id", ondelete="CASCADE"),
        nullable=False,
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    group: Mapped["ExpenseGroup"] = relationship(back_populates="members")


class SharedExpense(TimestampMixin, Base):
    """Expense paid by one group member and split across members."""

    __tablename__ = "shared_expense"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_shared_expense_amount_positive"),
        CheckConstraint(
            "split_type IN ('equal', 'exact', 'percentage')",
            name="ck_shared_expense_split_type",
        ),
        Index("ix_shared_expense_group_date", "group_id", "expense_date"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    group_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("expense_group.id", ondelete="CASCADE"),
        nullable=False,
    )
    paid_by: Mapped[uuid.UUID] = mapped_column(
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
    split_type: Mapped[str] = mapped_column(String(20), default="equal", server_default="equal", nullable=False)
    description: Mapped[str] = mapped_column(String(500), default="", server_default="", nullable=False)
    expense_date: Mapped[date] = mapped_column(Date, nullable=False)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list, server_default="[]", nullable=False)

    group: Mapped["ExpenseGroup"] = relationship(back_populates="shared_expenses")
    splits: Mapped[list["ExpenseSplit"]] = relationship(
        back_populates="shared_expense",
        cascade="all, delete-orphan",
    )


class ExpenseSplit(TimestampMixin, Base):
    """Individual user's owed share of a shared expense."""

    __tablename__ = "expense_split"
    __table_args__ = (
        UniqueConstraint("shared_expense_id", "user_id", name="uq_expense_split_expense_user"),
        CheckConstraint("share_amount >= 0", name="ck_expense_split_amount_non_negative"),
        CheckConstraint(
            "share_percent IS NULL OR (share_percent >= 0 AND share_percent <= 100)",
            name="ck_expense_split_percent_range",
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    shared_expense_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("shared_expense.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("login.id", ondelete="CASCADE"),
        nullable=False,
    )
    share_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    share_percent: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)

    shared_expense: Mapped["SharedExpense"] = relationship(back_populates="splits")


class Settlement(TimestampMixin, Base):
    """Recorded payment from one group member to another to settle balances."""

    __tablename__ = "settlement"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_settlement_amount_positive"),
        CheckConstraint("from_user <> to_user", name="ck_settlement_distinct_users"),
        Index("ix_settlement_group", "group_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    group_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("expense_group.id", ondelete="CASCADE"),
        nullable=False,
    )
    from_user: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("login.id", ondelete="CASCADE"),
        nullable=False,
    )
    to_user: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("login.id", ondelete="CASCADE"),
        nullable=False,
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    settled_on: Mapped[date] = mapped_column(Date, nullable=False)

    group: Mapped["ExpenseGroup"] = relationship(back_populates="settlements")
