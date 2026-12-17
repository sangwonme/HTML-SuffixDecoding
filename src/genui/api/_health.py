"""Small helpers shared by the health apps."""
from __future__ import annotations

from datetime import date as _date, datetime, timedelta

from ._core import TODAY


def find(rows: list, item_id: str) -> dict:
    for row in rows:
        if row["id"] == item_id:
            return row
    raise ValueError(f"unknown id: {item_id}")


def shift(day: str, days: int) -> str:
    return (_date.fromisoformat(day) + timedelta(days=days)).isoformat()


def days_between(start: str, end: str) -> int:
    return (_date.fromisoformat(end) - _date.fromisoformat(start)).days


def last_days(end_date: str, days: int, most: int = 31) -> list:
    """Dates of the period that ends on end_date, oldest first."""
    if not 1 <= days <= most:
        raise ValueError(f"days must be 1-{most}")
    return [shift(end_date, -i) for i in reversed(range(days))]


def not_future(day: str) -> str:
    if days_between(day, TODAY) < 0:
        raise ValueError(f"date is in the future: {day}")
    return day


def clock(time: str) -> str:
    return datetime.strptime(time, "%H:%M").strftime("%H:%M")  # ValueError for a bad time


def above_zero(**values) -> None:
    for name, v in values.items():
        if v is not None and v <= 0:
            raise ValueError(f"{name} must be more than 0")
