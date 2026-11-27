"""Monthly category budget CRUD and month-copy endpoints."""

import uuid
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database import get_db
from app.models.auth import Login
from app.schemas.finance import BudgetCopyResponse, BudgetCreate, BudgetOut, BudgetUpdate
from app.services import finance_service

router = APIRouter(prefix="/budgets", tags=["Budgets"])


@router.get("", response_model=list[BudgetOut])
def list_budgets(
    month: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[BudgetOut]:
    """List user budgets, optionally filtered by YYYY-MM."""
    return finance_service.list_budgets(db, current_user.id, month)


@router.post("", response_model=BudgetOut, status_code=status.HTTP_201_CREATED)
def create_budget(
    payload: BudgetCreate,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BudgetOut:
    """Create or update a monthly budget for a category."""
    return finance_service.create_or_upsert_budget(db, current_user.id, payload)


@router.post("/copy", response_model=BudgetCopyResponse)
def copy_budgets(
    from_month: str = Query(alias="from", pattern=r"^\d{4}-\d{2}$"),
    to_month: str = Query(alias="to", pattern=r"^\d{4}-\d{2}$"),
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BudgetCopyResponse:
    """Copy budgets from one month (YYYY-MM) to another (YYYY-MM)."""
    return finance_service.copy_budgets(db, current_user.id, from_month, to_month)


@router.put("/{budget_id}", response_model=BudgetOut)
def update_budget(
    budget_id: uuid.UUID,
    payload: BudgetUpdate,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BudgetOut:
    """Update a budget's limit amount."""
    return finance_service.update_budget(db, current_user.id, budget_id, payload)


@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_budget(
    budget_id: uuid.UUID,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a budget."""
    finance_service.delete_budget(db, current_user.id, budget_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
