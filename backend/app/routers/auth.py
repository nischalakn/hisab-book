"""Authentication endpoints."""

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database import get_db
from app.models.auth import Login
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
    UserSearchOut,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Register a new user account and issue a JWT access token."""
    return auth_service.register_user(db, payload)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate an existing user and issue a JWT access token."""
    return auth_service.login_user(db, payload)


@router.get("/me", response_model=UserOut)
def me(current_user: Login = Depends(get_current_user)) -> UserOut:
    """Return the authenticated user's profile."""
    profile = current_user.profile
    return UserOut(
        id=current_user.id,
        username=current_user.username,
        display_name=profile.display_name if profile else current_user.username,
        email=profile.email if profile else None,
        currency=profile.currency if profile else "INR",
        timezone=profile.timezone if profile else "Asia/Kolkata",
        avatar_url=profile.avatar_url if profile else None,
    )


@router.put("/me", response_model=UserOut)
def update_me(
    payload: ProfileUpdateRequest,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    """Update profile fields, currency, timezone, or username."""
    return auth_service.update_profile(db, current_user, payload)


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    payload: ChangePasswordRequest,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Change the authenticated user's password."""
    auth_service.change_password(db, current_user, payload)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/users/search", response_model=list[UserSearchOut])
def search_users(
    q: str = Query(default="", min_length=1, max_length=64),
    _current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[UserSearchOut]:
    """Search users by username or display name."""
    return auth_service.search_users(db, q)
