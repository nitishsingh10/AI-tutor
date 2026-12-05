"""Standardized application error hierarchy for consistent API error responses."""

from __future__ import annotations

from typing import Any


class AppError(Exception):
    """Base error mapped directly to the standard ApiErrorResponse envelope."""

    def __init__(
        self,
        *,
        code: str,
        message: str,
        status_code: int = 400,
        details: list[dict[str, Any]] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or []
        self.headers = headers or {}


class ValidationAppError(AppError):
    def __init__(self, message: str, details: list[dict[str, Any]] | None = None) -> None:
        super().__init__(
            code="VALIDATION_ERROR",
            message=message,
            status_code=422,
            details=details,
        )


class BadRequestError(AppError):
    def __init__(self, message: str, code: str = "BAD_REQUEST", details: list[dict[str, Any]] | None = None) -> None:
        super().__init__(code=code, message=message, status_code=400, details=details)


class UnauthorizedError(AppError):
    def __init__(self, message: str = "Authentication required.") -> None:
        super().__init__(
            code="UNAUTHORIZED",
            message=message,
            status_code=401,
            headers={"WWW-Authenticate": "Bearer"},
        )


class ForbiddenError(AppError):
    def __init__(self, message: str = "You do not have access to this resource.") -> None:
        super().__init__(code="FORBIDDEN", message=message, status_code=403)


class NotFoundError(AppError):
    def __init__(self, resource: str, identifier: str = "") -> None:
        msg = f"{resource} '{identifier}' was not found." if identifier else f"{resource} not found."
        super().__init__(code="NOT_FOUND", message=msg, status_code=404)


class ConflictError(AppError):
    def __init__(self, message: str, code: str = "CONFLICT") -> None:
        super().__init__(code=code, message=message, status_code=409)


class CapabilityUnsupportedError(AppError):
    def __init__(self, message: str, code: str = "CAPABILITY_NOT_SUPPORTED") -> None:
        super().__init__(code=code, message=message, status_code=422)


class RateLimitExceededError(AppError):
    def __init__(self, retry_after_seconds: int) -> None:
        super().__init__(
            code="RATE_LIMIT_EXCEEDED",
            message=f"Rate limit exceeded. Retry after {retry_after_seconds} seconds.",
            status_code=429,
            headers={"Retry-After": str(retry_after_seconds)},
        )


class ServiceUnavailableAppError(AppError):
    def __init__(self, message: str, code: str = "SERVICE_UNAVAILABLE") -> None:
        super().__init__(code=code, message=message, status_code=503)
