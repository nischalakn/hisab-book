"""Repository for expense groups, members, shared expenses, and settlements."""

from datetime import date
from decimal import Decimal
import uuid
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.auth import Login
from app.models.group import (
    ExpenseGroup,
    ExpenseSplit,
    GroupMember,
    Settlement,
    SharedExpense,
)


def list_user_groups(db: Session, user_id: uuid.UUID) -> list[ExpenseGroup]:
    """Return all groups where user_id is a member."""
    stmt = (
        select(ExpenseGroup)
        .join(GroupMember, GroupMember.group_id == ExpenseGroup.id)
        .options(joinedload(ExpenseGroup.members))
        .where(GroupMember.user_id == user_id)
        .order_by(ExpenseGroup.created_at.desc())
    )
    return list(db.scalars(stmt).unique().all())


def get_group(db: Session, group_id: uuid.UUID) -> ExpenseGroup | None:
    """Fetch an ExpenseGroup with members, shared expenses, and settlements."""
    stmt = (
        select(ExpenseGroup)
        .options(
            joinedload(ExpenseGroup.members),
            joinedload(ExpenseGroup.shared_expenses).joinedload(SharedExpense.splits),
            joinedload(ExpenseGroup.settlements),
        )
        .where(ExpenseGroup.id == group_id)
    )
    return db.scalar(stmt)


def is_group_member(db: Session, group_id: uuid.UUID, user_id: uuid.UUID) -> bool:
    """Check if user_id belongs to group_id."""
    stmt = select(GroupMember.id).where(
        GroupMember.group_id == group_id,
        GroupMember.user_id == user_id,
    )
    return db.scalar(stmt) is not None


def create_group(db: Session, *, name: str, created_by: uuid.UUID) -> ExpenseGroup:
    """Create a group and automatically add the creator as a member."""
    group = ExpenseGroup(name=name, created_by=created_by)
    db.add(group)
    db.flush()
    db.add(GroupMember(group_id=group.id, user_id=created_by))
    db.flush()
    return group


def add_group_member(db: Session, *, group_id: uuid.UUID, user_id: uuid.UUID) -> GroupMember:
    """Add a user to a group."""
    member = GroupMember(group_id=group_id, user_id=user_id)
    db.add(member)
    db.flush()
    return member


def create_shared_expense(
    db: Session,
    *,
    group_id: uuid.UUID,
    paid_by: uuid.UUID,
    category_id: uuid.UUID,
    amount: Decimal,
    split_type: str,
    description: str,
    expense_date: date,
    tags: list[str] | None = None,
    splits: list[tuple[uuid.UUID, Decimal, Decimal | None]],
) -> SharedExpense:
    """Persist a SharedExpense and its ExpenseSplit rows."""
    shared = SharedExpense(
        group_id=group_id,
        paid_by=paid_by,
        category_id=category_id,
        amount=amount,
        split_type=split_type,
        description=description,
        expense_date=expense_date,
        tags=tags or [],
    )
    for user_id, share_amount, share_percent in splits:
        shared.splits.append(
            ExpenseSplit(
                user_id=user_id,
                share_amount=share_amount,
                share_percent=share_percent,
            )
        )
    db.add(shared)
    db.flush()
    return shared


def create_settlement(
    db: Session,
    *,
    group_id: uuid.UUID,
    from_user: uuid.UUID,
    to_user: uuid.UUID,
    amount: Decimal,
    settled_on: date,
) -> Settlement:
    """Record a settlement payment between two members."""
    settlement = Settlement(
        group_id=group_id,
        from_user=from_user,
        to_user=to_user,
        amount=amount,
        settled_on=settled_on,
    )
    db.add(settlement)
    db.flush()
    return settlement


def get_usernames_map(db: Session, user_ids: set[uuid.UUID]) -> dict[uuid.UUID, tuple[str, str]]:
    """Return {user_id: (username, display_name)} for a set of user IDs."""
    if not user_ids:
        return {}
    stmt = select(Login).options(joinedload(Login.profile)).where(Login.id.in_(user_ids))
    users = db.scalars(stmt).all()
    return {
        u.id: (u.username, u.profile.display_name if u.profile else u.username)
        for u in users
    }
