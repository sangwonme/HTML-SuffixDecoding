"""Shared by the food apps: id lookup, distance from the user and times after now."""
from __future__ import annotations

from datetime import datetime, timedelta
from math import cos, hypot, radians

from ._core import NOW, USER


def find(rows: list, item_id: str) -> dict:
    for row in rows:
        if row["id"] == item_id:
            return row
    raise ValueError(f"unknown id: {item_id}")


def distance_m(lat: float, lng: float) -> int:
    return round(111000 * hypot(lat - USER["lat"], (lng - USER["lng"]) * cos(radians(lat))))


def after(minutes: int, start: str = NOW) -> str:
    return (datetime.fromisoformat(start) + timedelta(minutes=minutes)).strftime("%H:%M")
