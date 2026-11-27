"""Repository for login and user_profile persistence."""

from datetime import datetime, timezone
import uuid
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.auth import Login, UserProfile


def get_login_by_username(db: Session, username: str) -> Login | None:
    """Fetch a Login record with its profile by username."""
    stmt = select(Login).options(joinedload(Login.profile)).where(Login.username == username)
    return db.scalar(stmt)


def get_login_by_id(db: Session, user_id: uuid.UUID) -> Login | None:
    """Fetch a Login record with its profile by primary key."""
    stmt = select(Login).options(joinedload(Login.profile)).where(Login.id == user_id)
    return db.scalar(stmt)


def get_profile_by_email(db: Session, email: str) -> UserProfile | None:
    """Fetch a UserProfile by email address."""
    stmt = select(UserProfile).where(UserProfile.email == email)
    return db.scalar(stmt)


def create_user_with_profile(
    db: Session,
    *,
    username: str,
    password_hash: str,
    display_name: str,
    email: str | None,
    currency: str,
    timezone_name: str,
) -> Login:
    """Create a Login and linked 1:1 UserProfile in the current transaction."""
    login = Login(username=username, password_hash=password_hash)
    profile = UserProfile(
        display_name=display_name,
        email=email,
        currency=currency,
        timezone=timezone_name,
    )
    login.profile = profile
    db.add(login)
    db.flush()
    return login


def update_last_login(db: Session, login: Login) -> None:
    """Record the latest login timestamp."""
    login.last_login_at = datetime.now(timezone.utc)
    db.add(login)
    db.flush()


def search_users(db: Session, query: str, limit: int = 15) -> list[Login]:
    """Search active users by username or display_name (case-insensitive)."""
    pattern = f"%{query.strip()}%"
    stmt = (
        select(Login)
        .join(UserProfile, UserProfile.user_id == Login.id)
        .options(joinedload(Login.profile))
        .where(
            Login.is_active.is_(True),
            or_(
                Login.username.ilike(pattern),
                UserProfile.display_name.ilike(pattern),
            ),
        )
        .order_by(UserProfile.display_name.asc())
        .limit(limit)
    )
    return list(db.scalars(stmt).all())
