"""Personal income CRUD and filtering endpoints."""

from datetime import date
import uuid
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database import get_db
from app.models.auth import Login
from app.schemas.finance import IncomeCreate, IncomeOut, IncomePageOut, IncomeUpdate
from app.services import finance_service

router = APIRouter(prefix="/incomes", tags=["Incomes"])


@router.get("", response_model=IncomePageOut)
def list_incomes(
    month: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    start_date: date | None = None,
    end_date: date | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncomePageOut:
    """List paginated personal income entries."""
    return finance_service.list_incomes(
        db,
        user_id=current_user.id,
        month=month,
        start_date=start_date,
        end_date=end_date,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=IncomeOut, status_code=status.HTTP_201_CREATED)
def create_income(
    payload: IncomeCreate,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncomeOut:
    """Record a personal income entry."""
    return finance_service.create_income(db, current_user.id, payload)


@router.put("/{income_id}", response_model=IncomeOut)
def update_income(
    income_id: uuid.UUID,
    payload: IncomeUpdate,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncomeOut:
    """Update an existing income entry."""
    return finance_service.update_income(db, current_user.id, income_id, payload)


@router.delete("/{income_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_income(
    income_id: uuid.UUID,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete an income entry."""
    finance_service.delete_income(db, current_user.id, income_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
