"""Shared by kakaotalk, discord, band, instagram, tiktok and threads."""
from __future__ import annotations

from datetime import date, time
from typing import Optional, TypedDict

from ._core import NOW, TODAY, USER, new_id

ME = USER["name"]


class Message(TypedDict):
    sender: str
    text: str
    sent_at: str  # "YYYY-MM-DDTHH:MM"


class Reaction(TypedDict):
    name: str
    users: list[str]


class Comment(TypedDict):
    id: str
    author: str
    text: str
    posted_at: str


class Notification(TypedDict):
    id: str
    type: str       # like, comment, reply, follow or mention
    username: str
    text: str
    created_at: str


def find(rows: list, key: str, value: str) -> dict:
    """The row whose key equals value, else ValueError."""
    for r in rows:
        if r[key] == value:
            return r
    raise ValueError(f"unknown {key}: {value}")


def find_mine(rows: list, item_id: str, author_key: str, me: str) -> dict:
    """A row the user wrote; other people's rows cannot be changed."""
    r = find(rows, "id", item_id)
    if r[author_key] != me:
        raise ValueError(f"{item_id} was not written by the user")
    return r


def has(query: str, *fields: str) -> bool:
    """Case-insensitive match of every word of the query."""
    text = " ".join(fields).lower()
    return all(w in text for w in query.lower().split())


def check_text(text: str, limit: int) -> None:
    if not text.strip() or len(text) > limit:
        raise ValueError(f"text must have 1-{limit} characters")


def check_limit(limit: int) -> None:
    if limit < 1:
        raise ValueError("limit must be at least 1")


def check_when(day: str, clock: Optional[str] = None) -> None:
    """ValueError unless it is a real date ("YYYY-MM-DD") and time ("HH:MM") that has not passed."""
    date.fromisoformat(day)
    if clock is not None and (len(clock) != 5 or not time.fromisoformat(clock)):
        raise ValueError(f"time must be HH:MM: {clock}")
    if day < TODAY or (clock is not None and f"{day}T{clock}" < NOW):
        raise ValueError(f"{day} {clock or ''} has passed")


def check_image(image_url: str) -> None:
    if not image_url.startswith("/img/"):
        raise ValueError("image_url must start with /img/")


def newest(rows: list, key: str, limit: int) -> list:
    """Latest first; of rows with the same time, the last added comes first."""
    check_limit(limit)
    return sorted(rows[::-1], key=lambda r: r[key], reverse=True)[:limit]


def toggle(ids: list, item: str, on: bool) -> None:
    """Put an id at the front of a list (on) or take it out (off)."""
    if item in ids:
        ids.remove(item)
    if on:
        ids.insert(0, item)


def comments_of(rows: list, post_id: str, limit: int) -> list[Comment]:
    """Comments of one post without the post_id column."""
    return [{k: c[k] for k in ("id", "author", "text", "posted_at")}
            for c in newest([c for c in rows if c["post_id"] == post_id], "posted_at", limit)]


def add_comment(rows: list, post_id: str, author: str, text: str) -> str:
    check_text(text, 500)
    cid = new_id("comment")
    rows.append({"id": cid, "post_id": post_id, "author": author, "text": text, "posted_at": NOW})
    return cid


def seed_comments(rows: list) -> list:
    """(post_id, author, text, posted_at) -> comment rows."""
    return [{"id": f"c{n}", "post_id": p, "author": a, "text": t, "posted_at": at} for n, (p, a, t, at) in enumerate(rows, 1)]
