"""Application exception types with API-facing metadata."""

from __future__ import annotations

from typing import Any


class AppError(Exception):
    """Base class for expected, user-visible errors."""

    status_code = 400
    code = "error"
    detail = "Bad request"

    def __init__(self, detail: str | None = None, **extra: Any) -> None:
        self.detail = detail or self.detail
        self.extra = extra
        super().__init__(self.detail)

    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "detail": self.detail, **self.extra}


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"
    detail = "Resource not found"


class ConflictError(AppError):
    status_code = 409
    code = "conflict"
    detail = "Conflict"


class AuthorizationError(AppError):
    status_code = 403
    code = "forbidden"
    detail = "Not authorized"


class ValidationFailed(AppError):
    status_code = 422
    code = "validation_failed"
    detail = "Validation failed"


class IllegalTransition(AppError):
    status_code = 409
    code = "illegal_transition"
    detail = "Illegal state transition"
