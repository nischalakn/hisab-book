"""Savings goals and contributions endpoints."""

import uuid
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database import get_db
from app.models.auth import Login
from app.schemas.finance import (
    ContributionCreate,
    SavingsGoalCreate,
    SavingsGoalOut,
    SavingsGoalUpdate,
)
from app.services import finance_service

router = APIRouter(prefix="/savings-goals", tags=["Savings Goals"])


@router.get("", response_model=list[SavingsGoalOut])
def list_goals(
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SavingsGoalOut]:
    """List user savings goals with progress percentages."""
    return finance_service.list_savings_goals(db, current_user.id)


@router.post("", response_model=SavingsGoalOut, status_code=status.HTTP_201_CREATED)
def create_goal(
    payload: SavingsGoalCreate,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SavingsGoalOut:
    """Create a savings goal."""
    return finance_service.create_savings_goal(db, current_user.id, payload)


@router.put("/{goal_id}", response_model=SavingsGoalOut)
def update_goal(
    goal_id: uuid.UUID,
    payload: SavingsGoalUpdate,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SavingsGoalOut:
    """Update a savings goal."""
    return finance_service.update_savings_goal(db, current_user.id, goal_id, payload)


@router.delete("/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_goal(
    goal_id: uuid.UUID,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a savings goal."""
    finance_service.delete_savings_goal(db, current_user.id, goal_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{goal_id}/contributions", response_model=SavingsGoalOut, status_code=status.HTTP_201_CREATED)
def add_contribution(
    goal_id: uuid.UUID,
    payload: ContributionCreate,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SavingsGoalOut:
    """Record a contribution toward a savings goal."""
    return finance_service.add_savings_contribution(db, current_user.id, goal_id, payload)
