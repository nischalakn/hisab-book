"""Category CRUD endpoints."""

import uuid
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database import get_db
from app.models.auth import Login
from app.schemas.finance import CategoryCreate, CategoryOut, CategoryUpdate
from app.services import finance_service

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.get("", response_model=list[CategoryOut])
def list_categories(
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CategoryOut]:
    """List system default and user-owned categories."""
    return finance_service.list_categories(db, current_user.id)


@router.post("", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CategoryOut:
    """Create a custom category for the authenticated user."""
    return finance_service.create_category(db, current_user.id, payload)


@router.put("/{category_id}", response_model=CategoryOut)
def update_category(
    category_id: uuid.UUID,
    payload: CategoryUpdate,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CategoryOut:
    """Update a user-owned category."""
    return finance_service.update_category(db, current_user.id, category_id, payload)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: uuid.UUID,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a user-owned category."""
    finance_service.delete_category(db, current_user.id, category_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
