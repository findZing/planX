"""Input parsing and validation helpers for planX MCP tools."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Optional

from app.core.exceptions import ValidationError


def parse_uuid(value: str, field_name: str = "id") -> uuid.UUID:
    """Parse a UUID string or raise a structured ValidationError.

    Args:
        value: Raw UUID string supplied by an MCP client.
        field_name: Parameter name included in error messages for clarity.

    Returns:
        Parsed uuid.UUID instance.

    Raises:
        ValidationError: If value is not a valid UUID string.
    """
    try:
        return uuid.UUID(value)
    except (ValueError, TypeError) as exc:
        raise ValidationError(
            f"Invalid UUID for '{field_name}': '{value}'.",
            details={"field": field_name, "value": value},
        ) from exc


def parse_date(value: Optional[str], field_name: str = "date") -> Optional[date]:
    """Parse an optional ISO YYYY-MM-DD date string.

    Args:
        value: Optional ISO date string or None/empty string.
        field_name: Parameter name included in error messages.

    Returns:
        Parsed datetime.date or None if value is empty.

    Raises:
        ValidationError: If a non-empty value is not a valid ISO YYYY-MM-DD date.
    """
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except (ValueError, TypeError) as exc:
        raise ValidationError(
            f"Invalid ISO date (expected YYYY-MM-DD) for '{field_name}': '{value}'.",
            details={"field": field_name, "value": value},
        ) from exc


def parse_required_date(value: str, field_name: str = "date") -> date:
    """Parse a required ISO YYYY-MM-DD date string.

    Args:
        value: Non-empty ISO date string.
        field_name: Parameter name included in error messages.

    Returns:
        Parsed datetime.date instance.

    Raises:
        ValidationError: If value is missing or not a valid ISO YYYY-MM-DD date.
    """
    parsed = parse_date(value, field_name=field_name)
    if parsed is None:
        raise ValidationError(
            f"Missing required ISO date for '{field_name}'.",
            details={"field": field_name},
        )
    return parsed
