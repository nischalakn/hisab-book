"""Authentication service for registration and login."""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models.auth import Login
from app.repositories import auth_repo, finance_repo
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
    UserSearchOut,
)


def _to_user_out(login: Login) -> UserOut:
    """Convert a Login + UserProfile ORM pair into a public UserOut schema."""
    profile = login.profile
    return UserOut(
        id=login.id,
        username=login.username,
        display_name=profile.display_name if profile else login.username,
        email=profile.email if profile else None,
        currency=profile.currency if profile else "INR",
        timezone=profile.timezone if profile else "Asia/Kolkata",
        avatar_url=profile.avatar_url if profile else None,
    )


def register_user(db: Session, payload: RegisterRequest) -> TokenResponse:
    """Register a new user, seed default alert rules, and return a JWT token."""
    if auth_repo.get_login_by_username(db, payload.username) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username is already taken",
        )
    if payload.email and auth_repo.get_profile_by_email(db, str(payload.email)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )

    login = auth_repo.create_user_with_profile(
        db,
        username=payload.username,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name,
        email=str(payload.email) if payload.email else None,
        currency=payload.currency,
        timezone_name=payload.timezone,
    )

    # Seed default global alert rules: 100% (exceeded) and 90% (10% left warning).
    finance_repo.create_alert_rule(db, user_id=login.id, category_id=None, threshold_percent=100)
    finance_repo.create_alert_rule(db, user_id=login.id, category_id=None, threshold_percent=90)

    db.commit()
    db.refresh(login)

    token = create_access_token(str(login.id))
    return TokenResponse(access_token=token, user=_to_user_out(login))


def update_profile(db: Session, login: Login, payload: ProfileUpdateRequest) -> UserOut:
    """Update user profile, currency, timezone, or username."""
    if payload.username is not None and payload.username != login.username:
        if auth_repo.get_login_by_username(db, payload.username) is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username is already taken")
        login.username = payload.username

    profile = login.profile
    if payload.email is not None and (profile is None or str(payload.email) != profile.email):
        existing_email = auth_repo.get_profile_by_email(db, str(payload.email))
        if existing_email is not None and existing_email.user_id != login.id:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")
        if profile is not None:
            profile.email = str(payload.email)

    if profile is not None:
        if payload.display_name is not None:
            profile.display_name = payload.display_name.strip()
        if payload.currency is not None:
            profile.currency = payload.currency.upper()
        if payload.timezone is not None:
            profile.timezone = payload.timezone
        if "avatar_url" in payload.model_fields_set:
            profile.avatar_url = payload.avatar_url

    db.commit()
    db.refresh(login)
    return _to_user_out(login)


def change_password(db: Session, login: Login, payload: ChangePasswordRequest) -> None:
    """Verify current password and update password_hash in login table."""
    if not verify_password(payload.current_password, login.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")
    login.password_hash = hash_password(payload.new_password)
    db.commit()


def search_users(db: Session, query: str) -> list[UserSearchOut]:
    """Search active users by username or display name."""
    if not query.strip():
        return []
    users = auth_repo.search_users(db, query)
    return [
        UserSearchOut(
            id=u.id,
            username=u.username,
            display_name=u.profile.display_name if u.profile else u.username,
        )
        for u in users
    ]


def login_user(db: Session, payload: LoginRequest) -> TokenResponse:
    """Authenticate credentials against the login table and return a JWT token."""
    login = auth_repo.get_login_by_username(db, payload.username)
    if login is None or not verify_password(payload.password, login.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    if not login.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive",
        )

    auth_repo.update_last_login(db, login)
    db.commit()

    token = create_access_token(str(login.id))
    return TokenResponse(access_token=token, user=_to_user_out(login))


def update_profile(db: Session, login: Login, payload: ProfileUpdateRequest) -> UserOut:
    """Update user profile, currency, timezone, or username."""
    if payload.username is not None and payload.username != login.username:
        if auth_repo.get_login_by_username(db, payload.username) is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username is already taken")
        login.username = payload.username

    profile = login.profile
    if payload.email is not None and (profile is None or str(payload.email) != profile.email):
        existing_email = auth_repo.get_profile_by_email(db, str(payload.email))
        if existing_email is not None and existing_email.user_id != login.id:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")
        if profile is not None:
            profile.email = str(payload.email)

    if profile is not None:
        if payload.display_name is not None:
            profile.display_name = payload.display_name.strip()
        if payload.currency is not None:
            profile.currency = payload.currency.upper()
        if payload.timezone is not None:
            profile.timezone = payload.timezone
        if "avatar_url" in payload.model_fields_set:
            profile.avatar_url = payload.avatar_url

    db.commit()
    db.refresh(login)
    return _to_user_out(login)


def change_password(db: Session, login: Login, payload: ChangePasswordRequest) -> None:
    """Verify current password and update password_hash in login table."""
    if not verify_password(payload.current_password, login.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")
    login.password_hash = hash_password(payload.new_password)
    db.commit()


def search_users(db: Session, query: str) -> list[UserSearchOut]:
    """Search active users by username or display name."""
    if not query.strip():
        return []
    users = auth_repo.search_users(db, query)
    return [
        UserSearchOut(
            id=u.id,
            username=u.username,
            display_name=u.profile.display_name if u.profile else u.username,
        )
        for u in users
    ]
