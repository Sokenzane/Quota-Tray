"""Small parsing helpers shared by the readers."""
from __future__ import annotations

from datetime import datetime
from typing import Optional


def is_number(value: object) -> bool:
    """True for ints and floats (booleans do not count)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def to_epoch(value: object) -> Optional[float]:
    """Unix seconds from a number or an ISO 8601 string, otherwise None."""
    if is_number(value):
        return float(value)  # type: ignore[arg-type]
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
        except ValueError:
            return None
    return None
