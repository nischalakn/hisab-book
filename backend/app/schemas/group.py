"""Schemas for group expense sharing, splits, balances, and settlements."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal
import uuid
from pydantic import BaseModel, ConfigDict, Field


class GroupCreate(BaseModel):
    """Create a new shared expense group."""

    name: str = Field(min_length=1, max_length=120)


class GroupAddMemberRequest(BaseModel):
    """Add an existing user to a group by username or user_id."""

    username: str | None = Field(default=None, min_length=1, max_length=64)
    user_id: uuid.UUID | None = None


class GroupMemberOut(BaseModel):
    """Group member summary."""

    user_id: uuid.UUID
    username: str
    display_name: str
    joined_at: datetime


class SplitItemInput(BaseModel):
    """Per-user split specification for exact or percentage splits."""

    user_id: uuid.UUID
    share_amount: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    share_percent: Decimal | None = Field(default=None, ge=0, le=100, max_digits=5, decimal_places=2)


class SharedExpenseCreate(BaseModel):
    """Create a shared expense with equal, exact, or percentage splits."""

    paid_by: uuid.UUID | None = None
    category_id: uuid.UUID
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    split_type: Literal["equal", "exact", "percentage"] = "equal"
    description: str = Field(default="", max_length=500)
    expense_date: date
    tags: list[str] = Field(default_factory=list, max_length=20)
    member_ids: list[uuid.UUID] | None = None
    splits: list[SplitItemInput] | None = None


class ExpenseSplitOut(BaseModel):
    """Resolved split row for a shared expense."""

    user_id: uuid.UUID
    username: str = ""
    share_amount: Decimal
    share_percent: Decimal | None = None


class SharedExpenseOut(BaseModel):
    """Shared expense with its resolved splits."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    group_id: uuid.UUID
    paid_by: uuid.UUID
    paid_by_username: str = ""
    category_id: uuid.UUID
    amount: Decimal
    split_type: str
    description: str
    expense_date: date
    tags: list[str] = []
    splits: list[ExpenseSplitOut] = []


class SettlementCreate(BaseModel):
    """Record a settlement payment between two group members."""

    from_user: uuid.UUID | None = None
    to_user: uuid.UUID
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    settled_on: date


class SettlementOut(BaseModel):
    """Settlement record response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    group_id: uuid.UUID
    from_user: uuid.UUID
    from_username: str = ""
    to_user: uuid.UUID
    to_username: str = ""
    amount: Decimal
    settled_on: date


class BalanceTransferOut(BaseModel):
    """Simplified debt edge: from_user owes to_user the given amount."""

    from_user: uuid.UUID
    from_username: str
    to_user: uuid.UUID
    to_username: str
    amount: Decimal


class GroupOut(BaseModel):
    """Summary of an expense group."""

    id: uuid.UUID
    name: str
    created_by: uuid.UUID
    member_count: int = 0


class GroupDetailOut(BaseModel):
    """Detailed view of a group including members, expenses, and settlements."""

    id: uuid.UUID
    name: str
    created_by: uuid.UUID
    members: list[GroupMemberOut]
    shared_expenses: list[SharedExpenseOut]
    settlements: list[SettlementOut]
