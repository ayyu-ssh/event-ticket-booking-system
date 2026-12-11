"""Pydantic schemas for authentication endpoints."""

from datetime import datetime
import re
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.models.user import UserRole

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_email(value: str) -> str:
    cleaned = value.strip().lower()
    if not _EMAIL_PATTERN.match(cleaned):
        raise ValueError("Invalid email address format.")
    return cleaned


ValidEmail = Annotated[str, AfterValidator(_validate_email)]


class RegisterRequest(BaseModel):
    """Payload for registering a new user account."""

    name: str = Field(min_length=1, max_length=120)
    email: ValidEmail
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    """Payload for user login."""

    email: ValidEmail
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    """Public user representation without sensitive fields."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: UserRole
    created_at: datetime


class AuthResponse(BaseModel):
    """Authentication response containing JWT and user details."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse
