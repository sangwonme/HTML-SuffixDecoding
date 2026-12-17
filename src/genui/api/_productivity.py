"""Helpers shared by the productivity apps."""
from __future__ import annotations

from datetime import date, timedelta

from ._core import CONTACTS, USER

ME = USER["name"]
PEOPLE = {ME: "minseo@mail.example", **{n: f"{n.lower()}@mail.example" for n in CONTACTS},
          "Professor Han": "prof.han@university.example", "Coach Lim": "coach.lim@school.example",
          "School Office": "office@school.example"}


def match(query: str, *fields: str) -> bool:
    """True if every word of the query appears in the fields (case-insensitive)."""
    text = " ".join(fields).lower()
    return all(w in text for w in query.lower().split())


def check_dates(*dates) -> None:
    """Raise ValueError for a malformed date; None is allowed."""
    for d in dates:
        if d is not None:
            date.fromisoformat(d)


def find(rows: list, row_id: str) -> dict:
    for r in rows:
        if r["id"] == row_id:
            return r
    raise ValueError(f"unknown id: {row_id}")


def changes(**fields) -> str:
    """Summary text of the fields to update, e.g. 'status: Done'."""
    text = ", ".join(f"{k.replace('_', ' ')}: {v}" for k, v in fields.items() if v is not None)
    if not text:
        raise ValueError("nothing to update")
    return text


def pick(row: dict, typ) -> dict:
    """Keep only the fields of a TypedDict (a list item has no full text)."""
    return {k: row[k] for k in typ.__annotations__}


def person(text: str) -> tuple:
    """(name, email address) for a known name or any address."""
    text = text.strip()
    for name, email in PEOPLE.items():
        if text.lower() in (name.lower(), email):
            return name, email
    if "@" not in text[1:-1] or " " in text:
        raise ValueError(f"unknown person: {text}; use an email address or one of {', '.join(PEOPLE)}")
    return text, text


_NTH = {"us": (3, 8, 11, 1), "eu": (3, 25, 10, 25), "au": (10, 1, 4, 1)}  # start month, first possible day, end month, day
_CITIES = """Seoul|서울,korea,busan,부산,jeju,제주|540|
Tokyo|도쿄,japan,osaka,오사카,fukuoka,후쿠오카|540|
Beijing|베이징,china,shanghai,상하이|480|
Taipei|타이베이,taiwan|480|
Hong Kong|홍콩|480|
Singapore|싱가포르|480|
Bangkok|방콕,thailand,hanoi,vietnam,danang|420|
Delhi|델리,india,mumbai|330|
Dubai|두바이|240|
Paris|파리,france,berlin,germany,frankfurt,rome,italy,madrid,spain,amsterdam,zurich,switzerland|60|eu
London|런던,uk,england|0|eu
New York|뉴욕,boston,washington,toronto|-300|us
Chicago|시카고|-360|us
Los Angeles|la,로스앤젤레스,san francisco,샌프란시스코,seattle,vancouver|-480|us
Honolulu|hawaii,하와이|-600|
Sydney|시드니,australia,melbourne|600|au
UTC|gmt|0|"""


def utc_offset(city: str, day: str) -> int:
    """Minutes ahead of UTC in a city on a date. ponytail: daylight saving switches at midnight, not at the exact hour."""
    for line in _CITIES.splitlines():
        name, aliases, minutes, dst = line.split("|")
        if city.strip().lower() in [name.lower(), *aliases.split(",")]:
            break
    else:
        raise ValueError(f"unknown city: {city}")
    if not dst:
        return int(minutes)
    d, (m1, d1, m2, d2) = date.fromisoformat(day), _NTH[dst]
    start, end = (x + timedelta((6 - x.weekday()) % 7) for x in (date(d.year, m1, d1), date(d.year, m2, d2)))  # Sundays
    summer = start <= d < end if start < end else not end <= d < start
    return int(minutes) + 60 * summer
