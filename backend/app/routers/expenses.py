"""Personal expense CRUD and filtering endpoints."""

from datetime import date
import uuid
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database import get_db
from app.models.auth import Login
from app.schemas.finance import ExpenseCreate, ExpenseOut, ExpensePageOut, ExpenseUpdate
from app.services import finance_service

router = APIRouter(prefix="/expenses", tags=["Expenses"])


@router.get("", response_model=ExpensePageOut)
def list_expenses(
    month: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    category_id: uuid.UUID | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExpensePageOut:
    """List paginated personal expenses filtered by month, category, or date range."""
    return finance_service.list_expenses(
        db,
        user_id=current_user.id,
        month=month,
        category_id=category_id,
        start_date=start_date,
        end_date=end_date,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=ExpenseOut, status_code=status.HTTP_201_CREATED)
def create_expense(
    payload: ExpenseCreate,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExpenseOut:
    """Create a personal expense."""
    return finance_service.create_expense(db, current_user.id, payload)


@router.put("/{expense_id}", response_model=ExpenseOut)
def update_expense(
    expense_id: uuid.UUID,
    payload: ExpenseUpdate,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExpenseOut:
    """Update a personal expense."""
    return finance_service.update_expense(db, current_user.id, expense_id, payload)


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(
    expense_id: uuid.UUID,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a personal expense."""
    finance_service.delete_expense(db, current_user.id, expense_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
