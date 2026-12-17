"""Types and helpers shared by the news apps."""
from __future__ import annotations

import re
from datetime import time as _time
from typing import Optional, TypedDict

from ._core import NOW, USER, new_id, rng, state


class Article(TypedDict):
    id: str
    title: str
    topic: str
    published_at: str  # "YYYY-MM-DDTHH:MM"
    summary: str       # one line


class Comment(TypedDict):
    id: str
    author: str
    text: str
    created_at: str
    like_count: int
    is_mine: bool


def matches(query: str, *fields: str) -> bool:
    """True if every query word occurs in the fields; English words match from their start ("AI" is not in "fair")."""
    text = " ".join(fields).lower()
    return all(re.search((r"\b" if w[0].isascii() and w[0].isalnum() else "") + re.escape(w), text) for w in query.lower().split())


def by_id(rows: list, key: str, name: str) -> dict:
    """The row with this id, else ValueError."""
    row: Optional[dict] = next((r for r in rows if r["id"] == key), None)
    if row is None:
        raise ValueError(f"unknown {name}: {key}")
    return row


def pick(row: dict, typ) -> dict:
    """Keep only the fields of a TypedDict (a list item has no full text)."""
    return {k: row[k] for k in typ.__annotations__}


def toggle(ids: list, key: str, on: bool) -> None:
    """Put a key first in a session list, or take it out; taking out a missing key is an error."""
    if key in ids:
        ids.remove(key)
    elif not on:
        raise ValueError(f"not in the list: {key}")
    if on:
        ids.insert(0, key)


def change(settings: dict, **new) -> None:
    """Update the given (not None) settings; names ending in "_at" are "HH:MM" times."""
    new = {k: v for k, v in new.items() if v is not None}
    if not new:
        raise ValueError("no setting to change")
    for k, v in new.items():
        if k.endswith("_at") and _time.fromisoformat(v).strftime("%H:%M") != v:
            raise ValueError(f"not a HH:MM time: {v}")
    settings.update(new)


def comments(app: str, item_id: str, pool: list) -> list[Comment]:
    """Session list of the comments on one item, oldest first; starts with 3 (author, text) pairs from the pool."""
    items = state(f"{app}.comments", {})
    if item_id not in items:
        g = rng(app, "comments", item_id)
        items[item_id] = [{"id": f"{item_id}-c{n}", "author": a, "text": t, "created_at": f"{NOW[:11]}09:{40 + n * 4}",
                           "like_count": g.randint(0, 40), "is_mine": False} for n, (a, t) in enumerate(g.sample(pool, 3), 1)]
    return items[item_id]


def add_comment(app: str, item_id: str, pool: list, text: str) -> str:
    """Add the user's comment and return its id."""
    if not text.strip():
        raise ValueError("empty comment")
    cid = new_id("comment")
    comments(app, item_id, pool).append({"id": cid, "author": USER["name"], "text": text, "created_at": NOW,
                                         "like_count": 0, "is_mine": True})
    return cid


def drop_comment(app: str, comment_id: str) -> str:
    """Delete one of the user's own comments and return its text."""
    for rows in state(f"{app}.comments", {}).values():
        for c in rows:
            if c["id"] == comment_id and c["is_mine"]:
                rows.remove(c)
                return c["text"]
    raise ValueError(f"not a comment of the user: {comment_id}")
