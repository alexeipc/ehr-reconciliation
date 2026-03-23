from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional


def parse_date(date_str: Optional[str]) -> Optional[datetime]:
    """Parse string from YYYY-MM-DD to datetime type

    Args:
        date_str (Optional[str]): the string representing the date

    Returns:
        Optional[datetime]: converted datetime type
    """
    if not date_str:
        return None
    try:
        # Supports YYYY-MM-DD
        return datetime.fromisoformat(date_str).replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def days_since(date_str: Optional[str]) -> Optional[int]:
    """Helper function to calculate how many date from the given date to now

    Args:
        date_str (Optional[str]): the given date in string

    Returns:
        Optional[int]: the number of days passed
    """
    dt = parse_date(date_str)
    if not dt:
        return None
    now = datetime.now(timezone.utc)
    return (now - dt).days


def clamp(value: float, low: float, high: float) -> float:
    """Helper function that clamps the value in range [low, high]

    Args:
        value (float): the given value
        low (float): lowest possible value
        high (float): highest possible value

    Returns:
        float: the clamped value
    """
    return max(low, min(high, value))