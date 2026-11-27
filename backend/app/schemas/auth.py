"""Authentication and user profile schemas."""

import uuid
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    """Payload to register a new user account."""

    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=6, max_length=128)
    display_name: str = Field(min_length=1, max_length=120)
    email: EmailStr | None = None
    currency: str = Field(default="INR", min_length=3, max_length=10)
    timezone: str = Field(default="Asia/Kolkata", min_length=1, max_length=64)


class LoginRequest(BaseModel):
    """Payload to authenticate an existing user."""

    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    """Public user representation (never includes password_hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    username: str
    display_name: str
    email: str | None = None
    currency: str
    timezone: str
    avatar_url: str | None = None


class TokenResponse(BaseModel):
    """JWT access token response paired with user metadata."""

    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ProfileUpdateRequest(BaseModel):
    """Payload to update user profile, currency, or username."""

    username: str | None = Field(default=None, min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    currency: str | None = Field(default=None, min_length=3, max_length=10)
    timezone: str | None = Field(default=None, min_length=1, max_length=64)
    avatar_url: str | None = None


class ChangePasswordRequest(BaseModel):
    """Payload to change the authenticated user's password."""

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=6, max_length=128)


class UserSearchOut(BaseModel):
    """Public user search result for group member discovery."""

    id: uuid.UUID
    username: str
    display_name: str
