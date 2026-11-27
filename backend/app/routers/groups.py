"""Group expense sharing, balance simplification, and settlement endpoints."""

import uuid
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database import get_db
from app.models.auth import Login
from app.schemas.group import (
    BalanceTransferOut,
    GroupAddMemberRequest,
    GroupCreate,
    GroupDetailOut,
    GroupMemberOut,
    GroupOut,
    SettlementCreate,
    SettlementOut,
    SharedExpenseCreate,
    SharedExpenseOut,
)
from app.services import group_service

router = APIRouter(prefix="/groups", tags=["Groups"])


@router.get("", response_model=list[GroupOut])
def list_groups(
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[GroupOut]:
    """List groups the authenticated user belongs to."""
    return group_service.list_groups(db, current_user.id)


@router.post("", response_model=GroupOut, status_code=status.HTTP_201_CREATED)
def create_group(
    payload: GroupCreate,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GroupOut:
    """Create a new shared expense group."""
    return group_service.create_group(db, current_user.id, payload)


@router.get("/{group_id}", response_model=GroupDetailOut)
def get_group(
    group_id: uuid.UUID,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GroupDetailOut:
    """Get group members, shared expenses, and settlements."""
    return group_service.get_group_detail(db, current_user.id, group_id)


@router.post("/{group_id}/members", response_model=GroupMemberOut, status_code=status.HTTP_201_CREATED)
def add_member(
    group_id: uuid.UUID,
    payload: GroupAddMemberRequest,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GroupMemberOut:
    """Add an existing user to the group."""
    return group_service.add_member(db, current_user.id, group_id, payload)


@router.post("/{group_id}/expenses", response_model=SharedExpenseOut, status_code=status.HTTP_201_CREATED)
def add_shared_expense(
    group_id: uuid.UUID,
    payload: SharedExpenseCreate,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SharedExpenseOut:
    """Add a shared expense with equal, exact, or percentage splits."""
    return group_service.add_shared_expense(db, current_user.id, group_id, payload)


@router.get("/{group_id}/balances", response_model=list[BalanceTransferOut])
def get_balances(
    group_id: uuid.UUID,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[BalanceTransferOut]:
    """Compute simplified who-owes-whom balances for the group."""
    return group_service.get_group_balances(db, current_user.id, group_id)


@router.post("/{group_id}/settlements", response_model=SettlementOut, status_code=status.HTTP_201_CREATED)
def record_settlement(
    group_id: uuid.UUID,
    payload: SettlementCreate,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SettlementOut:
    """Record a settlement payment between two group members."""
    return group_service.record_settlement(db, current_user.id, group_id, payload)
