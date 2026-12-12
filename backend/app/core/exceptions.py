"""Domain exceptions mapped cleanly to HTTP and MCP error responses."""

from typing import Any, Optional


class PlanXError(Exception):
    """Base domain exception for planX business errors.

    Args:
        message: Human-readable error explanation.
        code: Stable machine-readable error code.
        status_code: Suggested HTTP status code.
        details: Optional structured metadata (e.g. conflicting child items).
    """

    def __init__(
        self,
        message: str,
        code: str = "PLANX_ERROR",
        status_code: int = 400,
        details: Optional[dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}


class NotFoundError(PlanXError):
    """Raised when a requested resource does not exist."""

    def __init__(self, resource: str, identifier: Any) -> None:
        super().__init__(
            message=f"{resource} '{identifier}' not found.",
            code="NOT_FOUND",
            status_code=404,
            details={"resource": resource, "id": str(identifier)},
        )


class ValidationError(PlanXError):
    """Raised when domain invariants are violated."""

    def __init__(
        self,
        message: str,
        code: str = "VALIDATION_ERROR",
        details: Optional[dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            message=message,
            code=code,
            status_code=422,
            details=details,
        )


class TimelineViolationError(ValidationError):
    """Raised when hierarchical Project -> Node -> WorkItem date bounds fail."""

    def __init__(self, message: str, details: Optional[dict[str, Any]] = None) -> None:
        super().__init__(
            message=message,
            code="TIMELINE_VIOLATION",
            details=details,
        )


class ConflictError(PlanXError):
    """Raised when an operation conflicts with current state (e.g. locked column)."""

    def __init__(self, message: str, details: Optional[dict[str, Any]] = None) -> None:
        super().__init__(
            message=message,
            code="CONFLICT",
            status_code=409,
            details=details,
        )


class UnauthorizedError(PlanXError):
    """Raised when authentication credentials are missing, invalid, or expired."""

    def __init__(
        self,
        message: str = "Authentication required.",
        code: str = "UNAUTHORIZED",
        details: Optional[dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            message=message,
            code=code,
            status_code=401,
            details=details,
        )


class ForbiddenError(PlanXError):
    """Raised when an authenticated actor lacks permission for the requested action."""

    def __init__(
        self,
        message: str = "You do not have permission to perform this action.",
        code: str = "FORBIDDEN",
        details: Optional[dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            message=message,
            code=code,
            status_code=403,
            details=details,
        )
