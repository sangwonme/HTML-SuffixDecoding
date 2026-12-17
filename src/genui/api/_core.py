"""Shared contract for the dummy vendor APIs (no database, no network, deterministic).

Rules, enforced by scripts/check_api.py:
- One file per app. Public functions are the API; helpers and data start with "_".
- Function names start with a verb from READ_VERBS or WRITE_VERBS.
- Every parameter and return value is typed; every function has a one-line docstring.
- Read functions return a TypedDict or list[TypedDict]. Their arguments really filter/sort the dummy data.
- Functions with side effects use @write and return Receipt. The executor asks the user before every write.
  Payments set handoff (the vendor's own secure screen) and stay "needs_approval".
- Dates are "YYYY-MM-DD", times "HH:MM", money is int KRW unless the field name says otherwise.
- 10-20 functions per app: what its regular users do, from search and details to acting, history, change and cancel.
- Data that a write can change lives in state(): writes update it, so later reads show the change. reset() starts a new session.
- A write that creates something returns the new item's id as Receipt.id. Payments update the state as if the user approved them.
- Image fields are local paths under /img/ (the frontend server draws placeholders); nothing loads from the internet.
- Python 3.9: use Optional[X], not X | None.
"""
from __future__ import annotations

import copy
import random
from typing import Optional, TypedDict

NOW = "2026-12-16T10:00"  # Wednesday; the only clock. Never call datetime.now().
TODAY = NOW[:10]

READ_VERBS = {"get", "list", "search", "check", "calculate", "estimate", "explain", "compare", "translate", "ask", "convert"}
WRITE_VERBS = {"send", "create", "post", "update", "delete", "cancel", "reserve", "order", "pay", "transfer",
               "exchange", "request", "connect", "disconnect", "start", "play", "log", "add", "remove", "use",
               "reply", "share", "call", "charge", "complete", "join", "leave", "save", "unsave", "follow", "unfollow", "like",
               "unlike", "subscribe", "unsubscribe", "mark", "move", "set", "stop", "pause", "resume", "register", "report",
               "invite", "accept", "reject", "apply", "rate", "upload", "extend", "pin", "unpin", "mute", "unmute", "restore", "forward"}


class Place(TypedDict):
    id: str
    name: str
    category: str
    address: str
    lat: float
    lng: float


class Receipt(TypedDict):
    id: str
    status: str             # "done" | "needs_approval"
    summary: str            # one line for the confirmation screen
    handoff: Optional[str]  # app that must approve (payments), else None


USER = {"name": "Minseo", "home": "서울 마포구 신촌로 100", "lat": 37.5559, "lng": 126.9368, "city": "서울"}
CONTACTS = ["Jaeseung", "Caitlin", "Geonwoo", "Jiho"]  # friends; Jaeseung, Caitlin and Geonwoo share a group chat with the user

NAMES = {"재승": "Jaeseung", "케이틀린": "Caitlin", "건우": "Geonwoo", "지호": "Jiho", "민서": "Minseo"}


def canonical(value):
    """Map a person's Korean spelling to the stored name; the executor applies it to every argument ("지호" -> "Jiho")."""
    if isinstance(value, list):
        return [canonical(v) for v in value]
    return NAMES.get(value, value) if isinstance(value, str) else value


def write(fn):
    """Mark a function with side effects: the executor must ask the user before calling it."""
    fn.is_write = True
    return fn


def rng(*key) -> random.Random:
    """Deterministic random generator for a key, e.g. rng("weather", city, date)."""
    return random.Random("|".join(map(str, key)))


_STATE: dict = {}  # the current session's store; the server swaps it per participant with use()


def state(key: str, initial):
    """Session copy of changeable data, e.g. state("coupang.cart", _CART). Mutate the returned list or dict in place."""
    if key not in _STATE:
        _STATE[key] = copy.deepcopy(initial)
    return _STATE[key]


def current() -> dict:
    return _STATE


def use(store: dict) -> dict:
    """Make store the current session and return the previous one."""
    global _STATE
    old, _STATE = _STATE, store
    return old


def reset() -> None:
    """Forget every change; call before each participant or test."""
    _STATE.clear()


def new_id(kind: str) -> str:
    """Next id in this session: "order-1", "order-2", ..."""
    n = state("_ids", {})
    n[kind] = n.get(kind, 0) + 1
    return f"{kind}-{n[kind]}"


def receipt(kind: str, summary: str, handoff: Optional[str] = None, id: Optional[str] = None) -> Receipt:
    """Result of a write; pass the id of the item it created or changed."""
    return {"id": id or new_id(kind), "status": "needs_approval" if handoff else "done", "summary": summary, "handoff": handoff}
