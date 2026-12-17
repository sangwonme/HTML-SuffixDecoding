"""Google Calendar: events, guests, invitations, free time and calendars."""
from __future__ import annotations

from copy import deepcopy as _deepcopy
from datetime import date as _date, datetime as _datetime, timedelta as _timedelta
from typing import Literal, Optional, TypedDict

from ._core import NOW, TODAY, Receipt, new_id, receipt, rng, state, write
from ._productivity import ME, changes as _changes, check_dates as _check_dates, find as _find, match as _match, person as _person, pick as _pick

Repeat = Literal["none", "daily", "weekdays", "weekly", "monthly"]
Weekday = Literal["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
Scope = Literal["this", "all"]
_WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


class Event(TypedDict):
    id: str
    title: str
    date: str
    weekday: str
    start_time: str
    end_time: str
    all_day: bool
    location: str
    attendees: list[str]
    repeats: Repeat
    calendar_id: str


class Guest(TypedDict):
    name: str
    email: str
    response: Literal["accepted", "declined", "tentative", "no_reply"]


class EventDetail(Event):
    description: str
    video_link: Optional[str]
    organizer: str
    my_response: Literal["accepted", "declined", "tentative", "no_reply"]
    guests: list[Guest]
    reminder_minutes: Optional[int]  # before the start
    repeat_until: Optional[str]


class FreeSlot(TypedDict):
    date: str
    weekday: str
    start_time: str
    end_time: str
    minutes: int


class Share(TypedDict):
    person: str
    permission: Literal["free_busy", "read", "edit"]


class Calendar(TypedDict):
    id: str
    name: str
    color: str
    visible: bool
    can_edit: bool
    shared_with: list[Share]


class CalendarHours(TypedDict):
    calendar: str
    hours: float
    event_count: int


class TimeInsights(TypedDict):
    start_date: str
    end_date: str
    total_hours: float
    busiest_date: Optional[str]
    busiest_date_hours: float
    by_calendar: list[CalendarHours]


_FRIENDS = ["Jaeseung", "Caitlin", "Geonwoo"]
# (id, repeat, weekdays as Mon=0 digits, first date, until, title, start, end, location, guests, calendar, organizer, description)
_EVENTS = [
    ("class", "weekdays", "01234", "2026-09-01", "2026-12-30", "School classes", "09:00", "15:30", "School, Room 204", [], "school", ME, ""),
    ("ball", "weekly", "02", "2026-09-02", None, "Basketball practice", "17:00", "19:00", "School gym", ["Geonwoo"], "personal", "Coach Lim", "Bring indoor shoes and water."),
    ("math", "weekly", "5", "2026-10-03", None, "Math study group", "10:00", "12:00", "Sinchon Study Cafe, Room 3", ["Caitlin", "Jiho"], "school", ME, "Work through the worksheet together."),
    ("e1", "none", "", "2026-12-17", None, "Science presentation check-in", "16:00", "17:00", "School library, 2F", _FRIENDS, "school", ME, "Review the slides and choose the result charts."),
    ("e2", "none", "", "2026-12-17", None, "Dinner with Jiho", "18:30", "19:30", "Hongdae Station, Exit 9", ["Jiho"], "personal", "Jiho", ""),
    ("e3", "none", "", "2026-12-18", None, "Dentist appointment", "16:30", "17:30", "Sinchon Dental Clinic", [], "personal", ME, "Regular check-up."),
    ("e5", "none", "", "2026-12-20", None, "Family lunch", "12:00", "14:00", "Grandparents' house", [], "family", ME, ""),
    ("e6", "none", "", "2026-12-22", None, "Meeting with Prof. Han", "16:00", "16:30", "Online (Google Meet)", ["Professor Han"], "school", "Professor Han", "Essay feedback."),
    ("e7", "none", "", "2026-12-24", None, "Holiday party", "18:00", "20:30", "Jaeseung's house", [*_FRIENDS, "Jiho"], "personal", "Jaeseung", "Bring a small gift."),
    ("e8", "none", "", "2026-12-25", None, "Science presentation due", None, None, "", [], "school", ME, "Turn in on Google Classroom by 23:59."),
    ("e9", "none", "", "2026-12-26", None, "Ice skating", "14:00", "16:30", "City ice rink", ["Jiho", "Caitlin"], "personal", "Jiho", "Skates can be rented there."),
    ("e10", "none", "", "2026-12-28", None, "Science club planning", "16:00", "17:00", "Online (Google Meet)", ["Caitlin", "Geonwoo"], "school", "Caitlin", "Pick topics for next term."),
    ("h1", "none", "", "2026-12-25", None, "Christmas Day", None, None, "", [], "holidays", "Google", ""),
    ("h2", "none", "", "2027-01-01", None, "New Year's Day", None, None, "", [], "holidays", "Google", ""),
]
_CALENDARS = [("personal", "Personal", "blue", True), ("school", "School", "green", True), ("family", "Family", "orange", True),
              ("holidays", "Holidays in South Korea", "red", False)]


def _record(id, repeat, weekdays, date, until, title, start, end, location, guests, calendar, organizer, description) -> dict:
    return {"id": id, "repeat": repeat, "weekdays": [int(d) for d in weekdays], "date": date, "repeat_until": until, "skip": [],
            "title": title, "all_day": start is None, "start_time": start or "00:00", "end_time": end or "24:00", "location": location,
            "guests": {g: "accepted" for g in guests}, "calendar_id": calendar, "organizer": organizer, "description": description,
            "my_response": "accepted", "reminder_minutes": 30 if start else None, "video": "Meet" in location}


def _records() -> list[dict]:
    rows = [_record(f"{e[0]}_{e[3]}" if e[1] == "none" else e[0], *e[1:]) for e in _EVENTS]
    for r in rows:
        if r["id"].startswith(("e9_", "e10_")):
            r["my_response"] = "no_reply"
        if r["id"] == "class":
            r["skip"] = ["2026-12-25"]
    rows[3]["guests"]["Geonwoo"] = "no_reply"
    return state("google_calendar.events", rows)


def _calendars() -> list[Calendar]:
    return state("google_calendar.calendars", [
        {"id": i, "name": n, "color": c, "visible": True, "can_edit": e,
         "shared_with": [{"person": "Mom", "permission": "edit"}] if i == "family" else []} for i, n, c, e in _CALENDARS])


def _editable(calendar_id: str) -> Calendar:
    c = _find(_calendars(), calendar_id)
    if not c["can_edit"]:
        raise ValueError(f"{c['name']} is read-only")
    return c


def _days(start: str, days: int) -> list[str]:
    if not 1 <= days <= 60:
        raise ValueError("days must be 1 to 60")
    return [str(_date.fromisoformat(start) + _timedelta(i)) for i in range(days)]


def _weekday(day: str) -> str:
    return _date.fromisoformat(day).strftime("%A")


def _occurs(r: dict, day: str) -> bool:
    if r["repeat"] == "none":
        return day == r["date"]
    if day < r["date"] or day > (r["repeat_until"] or "9999") or day in r["skip"]:
        return False
    if r["repeat"] == "monthly":
        return day[8:] == r["date"][8:]
    return r["repeat"] == "daily" or _date.fromisoformat(day).weekday() in r["weekdays"]


def _detail(r: dict, day: str) -> EventDetail:
    return {**{k: r[k] for k in ("title", "start_time", "end_time", "all_day", "location", "calendar_id", "description", "organizer",
                                 "my_response", "reminder_minutes", "repeat_until")},
            "id": r["id"] if r["repeat"] == "none" else f"{r['id']}_{day}", "date": day, "weekday": _weekday(day),
            "attendees": list(r["guests"]), "repeats": r["repeat"],
            "video_link": f"https://meet.google.com/{r['id'][:12].replace('_', '-')}" if r["video"] else None,
            "guests": [{"name": n, "email": _person(n)[1], "response": a} for n, a in r["guests"].items()]}


def _on(day: str) -> list[EventDetail]:
    """Events of a day that the user did not decline, all-day events first."""
    rows = [_detail(r, day) for r in _records() if r["my_response"] != "declined" and _occurs(r, day)]
    return sorted(rows, key=lambda e: (not e["all_day"], e["start_time"]))


def _locate(event_id: str) -> tuple:
    """(record, date) of an event; a repeating event's id ends with the date of one occurrence."""
    head, _, day = event_id.rpartition("_")
    for r in _records():
        if r["repeat"] == "none":
            if r["id"] == event_id:
                return r, r["date"]
        elif r["id"] == head:
            _check_dates(day)
            if _occurs(r, day):
                return r, day
    raise ValueError(f"unknown event_id: {event_id}")


def _target(event_id: str, scope: str) -> dict:
    """The record to change: the series for scope "all", otherwise this occurrence taken out of its series."""
    r, day = _locate(event_id)
    _editable(r["calendar_id"])
    if r["repeat"] == "none" or scope == "all":
        return r
    one = {**_deepcopy(r), "id": event_id, "date": day, "repeat": "none", "repeat_until": None}
    r["skip"].append(day)
    _records().append(one)
    return one


def _minutes(t: str) -> int:
    if t == "24:00":
        return 1440
    if len(t) != 5:
        raise ValueError(f"time must be HH:MM: {t}")
    return (_datetime.strptime(t, "%H:%M") - _datetime(1900, 1, 1)).seconds // 60


def _clock(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _check_times(start: str, end: str) -> None:
    if _minutes(start) >= _minutes(end):
        raise ValueError("end_time must be after start_time")


def _when(r: dict) -> str:
    return f"{r['date']} " + ("all day" if r["all_day"] else f"{r['start_time']}-{r['end_time']}")


def _overlap(r: dict) -> str:
    """Note for the confirmation screen about other events at the same time."""
    other = [e["title"] for e in _on(r["date"]) if not e["all_day"] and not r["all_day"] and e["id"] not in (r["id"], f"{r['id']}_{r['date']}")
             and e["start_time"] < r["end_time"] and r["start_time"] < e["end_time"]]
    return f" (overlaps {', '.join(other)})" if other else ""


def _gaps(date: str, days: int, min_minutes: int, day_start: str, day_end: str, extra_busy) -> list[FreeSlot]:
    _check_times(day_start, day_end)
    out = []
    for d in _days(date, days):
        if d < TODAY:
            continue
        t = max(day_start, NOW[11:]) if d == TODAY else day_start
        busy = [(e["start_time"], e["end_time"]) for e in _on(d) if not e["all_day"]] + extra_busy(d)
        for s, e in sorted(busy) + [(day_end, day_end)]:
            s = min(s, day_end)
            gap = _minutes(s) - _minutes(t)
            if gap >= max(min_minutes, 1):
                out.append({"date": d, "weekday": _weekday(d), "start_time": t, "end_time": s, "minutes": gap})
            t = max(t, e)
    return out


def list_events(date: str = TODAY, days: int = 1, query: str = "", calendar_id: Optional[str] = None, limit: int = 20) -> list[Event]:
    """List events for a number of days from a date, optionally matching a title, place or person, or in one calendar."""
    if calendar_id:
        _find(_calendars(), calendar_id)
    shown = {c["id"] for c in _calendars() if c["visible"]} if calendar_id is None else {calendar_id}
    return [_pick(e, Event) for d in _days(date, days) for e in _on(d)
            if e["calendar_id"] in shown and _match(query, e["title"], e["location"], *e["attendees"])][:limit]


def get_event(event_id: str) -> EventDetail:
    """Get an event with its description, guests and their answers, video link and reminder."""
    return _detail(*_locate(event_id))


def list_free_slots(date: str = TODAY, days: int = 1, min_minutes: int = 60,
                    day_start: str = "09:00", day_end: str = "22:00") -> list[FreeSlot]:
    """List gaps between events of at least min_minutes, within day_start to day_end; past time is excluded."""
    return _gaps(date, days, min_minutes, day_start, day_end, lambda d: [])


def search_meeting_times(people: list[str], date: str = TODAY, days: int = 5, min_minutes: int = 60,
                         day_start: str = "09:00", day_end: str = "22:00", limit: int = 10) -> list[FreeSlot]:
    """Search times when the user and all the given people are free."""
    names = [_person(p)[0] for p in people]

    def busy(d):
        weekend = _date.fromisoformat(d).weekday() > 4
        blocks = [("09:00", "11:00"), ("10:00", "12:00")] if weekend else [("16:00", "17:00"), ("17:30", "18:30"), ("20:00", "21:00")]
        return [rng("busy", n, d).choice(blocks) for n in names] + ([] if weekend else [("09:00", "15:30")])
    return _gaps(date, days, min_minutes, day_start, day_end, busy)[:limit]


@write
def create_event(title: str, date: str, start_time: Optional[str] = None, end_time: Optional[str] = None, location: str = "",
                 repeat: Repeat = "none", repeat_until: Optional[str] = None, weekdays: Optional[list[Weekday]] = None,
                 guests: Optional[list[str]] = None, description: str = "", calendar_id: str = "personal",
                 video_call: bool = False, reminder_minutes: Optional[int] = 30) -> Receipt:
    """Add an event: all day without start_time, one hour without end_time; weekly events may repeat on several weekdays."""
    _check_dates(date, repeat_until)
    _editable(calendar_id)
    if not title.strip() or (end_time and not start_time) or (repeat_until and repeat_until < date):
        raise ValueError("an event needs a title, a start_time when it has an end_time, and repeat_until after date")
    if start_time:
        end_time = end_time or _clock(min(_minutes(start_time) + 60, 1440))
        _check_times(start_time, end_time)
    digits = "01234" if repeat == "weekdays" else "".join(str(_WEEKDAYS.index(d)) for d in weekdays or []) or str(_date.fromisoformat(date).weekday())
    names = [_person(g)[0] for g in guests or []]
    if repeat in ("weekly", "weekdays"):  # the first occurrence is the first matching weekday
        date = next(d for d in _days(date, 7) if str(_date.fromisoformat(d).weekday()) in digits)
    r = _record(new_id("event"), repeat, digits, date, repeat_until, title, start_time, end_time, location, names, calendar_id, ME, description)
    r.update(guests={n: "no_reply" for n in names}, video=video_call, reminder_minutes=reminder_minutes)
    note = _overlap(r)
    _records().append(r)
    text = f"Added {title}: {_when(r)}" + (f" at {location}" if location else "") + (f" with {', '.join(names)}" if names else "")
    if repeat != "none":
        text += f", repeats {repeat}" + (f" until {repeat_until}" if repeat_until else "")
    return receipt("event", text + note, id=_detail(r, date)["id"])


@write
def update_event(event_id: str, title: Optional[str] = None, date: Optional[str] = None, start_time: Optional[str] = None,
                 end_time: Optional[str] = None, location: Optional[str] = None, description: Optional[str] = None,
                 calendar_id: Optional[str] = None, reminder_minutes: Optional[int] = None, scope: Scope = "this") -> Receipt:
    """Change the given fields of one event or, with scope "all", of the whole series; a new start keeps the length."""
    r, _ = _locate(event_id)
    _check_dates(date)
    new = _changes(title=title, date=date, start_time=start_time, end_time=end_time, location=location, description=description,
                   calendar_id=calendar_id, reminder_minutes=reminder_minutes)
    if calendar_id:
        _editable(calendar_id)
    if date and scope == "all" and r["repeat"] != "none":
        raise ValueError("the date can only change for one occurrence")
    start, end = start_time or r["start_time"], end_time or r["end_time"]
    if start_time and not end_time:
        end = _clock(min(_minutes(start) + (60 if r["all_day"] else _minutes(r["end_time"]) - _minutes(r["start_time"])), 1440))
    _check_times(start, end)
    r = _target(event_id, scope)
    given = {"title": title, "date": date, "location": location, "description": description, "calendar_id": calendar_id,
             "reminder_minutes": reminder_minutes}
    r.update({k: v for k, v in given.items() if v is not None}, start_time=start, end_time=end,
             all_day=r["all_day"] and not (start_time or end_time))
    every = " (all events in the series)" if r["repeat"] != "none" else ""
    return receipt("event", f"Updated {r['title']}{every}: {new}" + ("" if every else _overlap(r)), id=event_id)


@write
def delete_event(event_id: str, scope: Scope = "this") -> Receipt:
    """Delete one event or, with scope "all", the whole series."""
    r, day = _locate(event_id)
    _editable(r["calendar_id"])
    if r["repeat"] != "none" and scope == "this":
        r["skip"].append(day)
        text = f"Deleted {r['title']} on {day} at {r['start_time']}"
    else:
        _records().remove(r)
        text = f"Deleted {r['title']}: " + (f"all {r['repeat']} events" if r["repeat"] != "none" else _when(r))
    return receipt("event", text, id=event_id)


@write
def invite_guests(event_id: str, guests: list[str], scope: Scope = "this") -> Receipt:
    """Invite people to an event by contact name or email address."""
    names = [_person(g)[0] for g in guests]
    if not names:
        raise ValueError("guests is empty")
    r = _target(event_id, scope)
    for n in names:
        r["guests"].setdefault(n, "no_reply")
    return receipt("event", f"Invited {', '.join(names)} to {r['title']} ({_when(r)})", id=event_id)


@write
def remove_guest(event_id: str, guest: str) -> Receipt:
    """Remove a guest from an event."""
    name = _person(guest)[0]
    if name not in _locate(event_id)[0]["guests"]:
        raise ValueError(f"{name} is not a guest")
    r = _target(event_id, "this")
    del r["guests"][name]
    return receipt("event", f"Removed {name} from {r['title']} ({_when(r)})", id=event_id)


def list_invitations() -> list[EventDetail]:
    """List coming events that other people invited the user to and that still need an answer."""
    return sorted((_detail(r, r["date"]) for r in _records() if r["my_response"] == "no_reply" and r["date"] >= TODAY),
                  key=lambda e: (e["date"], e["start_time"]))


@write
def reply_invitation(event_id: str, response: Literal["accepted", "declined", "tentative"]) -> Receipt:
    """Answer an invitation; a declined event disappears from the calendar."""
    if _locate(event_id)[0]["organizer"] == ME:
        raise ValueError("this is the user's own event")
    r = _target(event_id, "this")
    r["my_response"] = response
    return receipt("event", f"{response.capitalize()} {r['title']} ({_when(r)}), {r['organizer']} is told", id=event_id)


def list_calendars() -> list[Calendar]:
    """List the user's calendars with color, visibility and the people they are shared with."""
    return _deepcopy(_calendars())


@write
def create_calendar(name: str, color: str = "purple") -> Receipt:
    """Create a calendar."""
    if not name.strip():
        raise ValueError("name is empty")
    cid = new_id("calendar")
    _calendars().append({"id": cid, "name": name, "color": color, "visible": True, "can_edit": True, "shared_with": []})
    return receipt("calendar", f"Created the calendar {name} ({color})", id=cid)


@write
def update_calendar(calendar_id: str, name: Optional[str] = None, color: Optional[str] = None, visible: Optional[bool] = None) -> Receipt:
    """Rename a calendar, change its color, or show or hide its events."""
    c, new = _find(_calendars(), calendar_id), {"name": name, "color": color, "visible": visible}
    text = f"Updated {c['name']}: {_changes(**new)}"
    c.update({k: v for k, v in new.items() if v is not None})
    return receipt("calendar", text, id=calendar_id)


@write
def share_calendar(calendar_id: str, person: str, permission: Literal["free_busy", "read", "edit"] = "read") -> Receipt:
    """Share a calendar with a person, or change the permission they have."""
    c, name = _editable(calendar_id), _person(person)[0]
    c["shared_with"] = [s for s in c["shared_with"] if s["person"] != name] + [{"person": name, "permission": permission}]
    return receipt("calendar", f"Shared {c['name']} with {name} ({permission})", id=calendar_id)


def get_time_insights(date: str = TODAY, days: int = 7) -> TimeInsights:
    """Get how many hours are planned per calendar and the busiest day in a period."""
    period, names = _days(date, days), {c["id"]: c["name"] for c in _calendars()}
    by_day, by_calendar = {}, {}
    for d in period:
        for e in _on(d):
            if not e["all_day"]:
                h = (_minutes(e["end_time"]) - _minutes(e["start_time"])) / 60
                by_day[d] = by_day.get(d, 0) + h
                by_calendar.setdefault(names[e["calendar_id"]], []).append(h)
    top = max(by_day, key=by_day.get) if by_day else None
    return {"start_date": period[0], "end_date": period[-1], "total_hours": round(sum(by_day.values()), 1), "busiest_date": top,
            "busiest_date_hours": round(by_day.get(top, 0), 1),
            "by_calendar": sorted(({"calendar": c, "hours": round(sum(h), 1), "event_count": len(h)} for c, h in by_calendar.items()),
                                  key=lambda x: -x["hours"])}
