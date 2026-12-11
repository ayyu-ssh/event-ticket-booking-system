"""Domain-specific exceptions independent of HTTP transport."""


class AppError(Exception):
    """Base application domain exception."""

    status_code: int = 400

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class AuthenticationError(AppError):
    """Raised when credentials or tokens are invalid."""

    status_code = 401


class AuthorizationError(AppError):
    """Raised when an authenticated user lacks required permissions."""

    status_code = 403


class NotFoundError(AppError):
    """Raised when a requested resource does not exist."""

    status_code = 404


class ConflictError(AppError):
    """Raised when an operation violates a uniqueness or state constraint."""

    status_code = 409


class ValidationError(AppError):
    """Raised when business rule validation fails."""

    status_code = 400

