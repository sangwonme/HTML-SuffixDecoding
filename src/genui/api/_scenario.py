"""Helper shared by the scenario apps."""
from __future__ import annotations


def find(items: list, id: str) -> dict:
    for x in items:
        if x["id"] == id:
            return x
    raise ValueError(f"unknown id: {id}")
