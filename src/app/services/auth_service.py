"""Authentication and user account business logic."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AuthenticationError, ConflictError, ValidationError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User, UserRole
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserResponse


def normalize_email(email: str) -> str:
    """Normalize email addresses consistently for lookup and storage."""
    return email.strip().lower()


def register_user(db: Session, payload: RegisterRequest, settings: Settings) -> AuthResponse:
    """Register a standard user and issue an access token."""
    cleaned_name = payload.name.strip()
    if not cleaned_name:
        raise ValidationError("Name cannot be blank.")

    email = normalize_email(str(payload.email))
    existing = db.scalar(select(User).where(User.email == email))
    if existing is not None:
        raise ConflictError("An account with this email already exists.")

    user = User(
        name=cleaned_name,
        email=email,
        password_hash=hash_password(payload.password),
        role=UserRole.USER,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(str(user.id), user.role.value, settings)
    return AuthResponse(access_token=token, user=UserResponse.model_validate(user))


def authenticate_user(db: Session, payload: LoginRequest, settings: Settings) -> AuthResponse:
    """Verify user credentials and issue a JWT access token."""
    email = normalize_email(str(payload.email))
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise AuthenticationError("Invalid email or password.")

    token = create_access_token(str(user.id), user.role.value, settings)
    return AuthResponse(access_token=token, user=UserResponse.model_validate(user))


def ensure_admin_user(db: Session, settings: Settings) -> User:
    """Create the configured initial admin user if it does not already exist."""
    email = normalize_email(settings.admin_email)
    existing = db.scalar(select(User).where(User.email == email))
    if existing is not None:
        return existing

    admin = User(
        name=settings.admin_name.strip() or "System Admin",
        email=email,
        password_hash=hash_password(settings.admin_password),
        role=UserRole.ADMIN,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin
