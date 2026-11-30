"""Shared validation helper functions."""

from typing import Any


def ensure_in_choices(value: Any, choices: tuple[Any, ...] | set[Any] | frozenset[Any], field: str) -> Any:
    """Validate that value belongs to an allowed set of choices."""
    if value not in choices:
        raise ValueError(f"Invalid {field}: {value!r}. Expected one of {sorted(map(str, choices))}.")
    return value


def ensure_number_range(
    value: Any,
    min_val: float,
    max_val: float,
    field: str,
) -> float:
    """Validate that value is a finite number within [min_val, max_val]."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be a number, got {type(value).__name__}.")
    numeric = float(value)
    if numeric < min_val or numeric > max_val:
        raise ValueError(f"{field} must be between {min_val} and {max_val}, got {numeric}.")
    return numeric


def ensure_bool(value: Any, field: str) -> bool:
    """Validate that value is a boolean."""
    if not isinstance(value, bool):
        raise ValueError(f"{field} must be a boolean, got {type(value).__name__}.")
    return value
