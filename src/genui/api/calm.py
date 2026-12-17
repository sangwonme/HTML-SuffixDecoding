"""Calm: sleep stories, meditations, music, programs, mood check-ins and mindfulness statistics."""
from __future__ import annotations

from typing import List, Literal, Optional, TypedDict

from ._core import NOW, TODAY, Receipt, new_id, receipt, state, write
from ._health import above_zero, clock, days_between, find, last_days, not_future, shift

Category = Literal["sleep_story", "meditation", "music", "breathing"]
Mood = Literal["happy", "calm", "okay", "tired", "anxious", "stressed", "sad"]
ReminderKind = Literal["mindfulness", "bedtime", "mood_check_in"]


class Session(TypedDict):
    id: str
    title: str
    category: str
    description: str
    narrator: Optional[str]
    minutes: int
    rating: float
    is_favorite: bool


class NowPlaying(TypedDict):
    session_id: Optional[str]  # None = nothing is playing
    title: Optional[str]
    minutes: Optional[int]
    is_paused: bool
    sleep_timer_minutes: Optional[int]


class HistoryItem(TypedDict):
    session_id: str
    title: str
    category: str
    minutes: int
    date: str
    time: str


class Stats(TypedDict):
    start_date: str
    end_date: str
    sessions: int
    mindful_minutes: int
    streak_days: int           # days in a row with a session, up to today or yesterday
    top_category: Optional[str]


class MoodCheckIn(TypedDict):
    id: str
    date: str
    time: str
    mood: str
    note: Optional[str]


class Program(TypedDict):
    id: str
    title: str
    description: str
    narrator: str
    days: int
    days_completed: int
    started: bool


class ProgramDay(TypedDict):
    day: int
    session_id: str
    title: str
    minutes: int
    completed: bool


class ProgramDetail(Program):
    sessions: List[ProgramDay]


class Reminder(TypedDict):
    kind: str
    time: str
    enabled: bool


_SESSIONS = [
    ("cm1", "The Night Train to the Sea", "sleep_story", "A slow train ride past quiet villages to the coast", "Elena", 32, 4.9),
    ("cm2", "Rain on the Cabin Roof", "sleep_story", "A rainy evening by the fire in a forest cabin", "Theo", 24, 4.8),
    ("cm3", "The Lavender Fields", "sleep_story", "An unhurried walk through lavender at dusk", "Maya", 18, 4.7),
    ("cm4", "The Sleepy Lighthouse", "sleep_story", "A lighthouse keeper closes up for the night", "Theo", 10, 4.6),
    ("cm5", "A Boat Under the Stars", "sleep_story", "Drifting down a calm river under the stars", "Elena", 43, 4.7),
    ("cm6", "Body Scan for Deep Sleep", "meditation", "Relax each part of the body before sleep", "Maya", 15, 4.8),
    ("cm7", "Letting Go of Stress", "meditation", "A short break to release stress and worry", "Noah", 10, 4.6),
    ("cm8", "Morning Focus", "meditation", "Start the day with clear attention", "Noah", 8, 4.5),
    ("cm13", "Easing Anxiety", "meditation", "Steady yourself when anxiety and worry rise", "Maya", 12, 4.7),
    ("cm14", "Gratitude Before Bed", "meditation", "Look back on three good moments of the day", "Elena", 7, 4.5),
    ("cm9", "Soft Piano for Sleep", "music", "Gentle piano that fades into silence", None, 60, 4.8),
    ("cm10", "Ocean Waves", "music", "Steady waves for sleep or focus", None, 45, 4.7),
    ("cm15", "Deep Focus Beats", "music", "Soft beats for study and work", None, 50, 4.6),
    ("cm11", "4-7-8 Breathing", "breathing", "Slow breathing to relax before sleep", None, 5, 4.6),
    ("cm12", "Box Breathing", "breathing", "Even breaths to calm stress quickly", None, 3, 4.4),
]
_DAILY = ["Noticing Small Things", "A Kinder Inner Voice", "Letting Thoughts Pass", "Starting Again", "The Space Between", "Listening", "Enough"]
_PROGRAMS = [  # id, title, description, narrator, sessions as (title, minutes)
    ("pg1", "7 Days of Calm", "Learn the basics of mindfulness in a week", "Maya",
     [("Arriving", 10), ("The Breath", 10), ("The Body", 11), ("Thoughts", 10), ("Feelings", 12), ("Kindness", 11), ("Carrying On", 10)]),
    ("pg2", "5 Nights to Better Sleep", "Build an evening routine that helps you fall asleep", "Elena",
     [("Winding Down", 12), ("Putting the Day Away", 13), ("Heavy and Warm", 15), ("When You Wake at Night", 12), ("Your Own Routine", 14)]),
    ("pg3", "Managing Stress", "Five short practices for busy weeks", "Noah",
     [("Spotting Stress", 8), ("Softening", 9), ("A Pause at Work", 7), ("Saying No", 10), ("Rest", 12)]),
]
_HISTORY = [("cm2", "2026-12-15", "23:10"), ("cm8", "2026-12-15", "07:40"), ("cm6", "2026-12-14", "23:25"), ("pg1-2", "2026-12-13", "09:15"),
            ("pg1-1", "2026-12-12", "09:05"), ("cm9", "2026-12-12", "23:40"), ("cm7", "2026-12-09", "15:20"), ("cm1", "2026-12-07", "23:15"),
            ("cm2", "2026-12-04", "23:30"), ("cm12", "2026-12-02", "14:10")]
_MOODS = [{"id": "md1", "date": "2026-12-15", "time": "22:50", "mood": "tired", "note": "Long day of studying"},
          {"id": "md2", "date": "2026-12-13", "time": "09:30", "mood": "calm", "note": None},
          {"id": "md3", "date": "2026-12-11", "time": "18:05", "mood": "stressed", "note": "Presentation tomorrow"},
          {"id": "md4", "date": "2026-12-08", "time": "21:15", "mood": "happy", "note": "Dinner with friends"}]
_REMINDERS = [{"kind": "mindfulness", "time": "08:00", "enabled": True}, {"kind": "bedtime", "time": "22:30", "enabled": False},
              {"kind": "mood_check_in", "time": "20:00", "enabled": False}]


def _favorites() -> list:
    return state("calm.favorites", ["cm2", "cm6"])


def _session(row: tuple) -> Session:
    keys = ("id", "title", "category", "description", "narrator", "minutes", "rating")
    return {**dict(zip(keys, row)), "is_favorite": row[0] in _favorites()}


def _get(session_id: str) -> Session:
    """Any playable session: the library, a Daily Calm or a day of a program."""
    if session_id.startswith("daily-"):
        return get_daily_calm(session_id[6:])
    days = [(f"{p}-{n}", t, "meditation", f"Day {n} of {title}", who, m, 4.8) for p, title, _, who, rows in _PROGRAMS for n, (t, m) in enumerate(rows, 1)]
    return find([_session(r) for r in _SESSIONS + days], session_id)


def _history() -> list:
    return state("calm.history", _HISTORY)


def _now() -> dict:
    return state("calm.now", {"session_id": None, "title": None, "minutes": None, "is_paused": False, "sleep_timer_minutes": None})


def _playing() -> dict:
    if not _now()["session_id"]:
        raise ValueError("nothing is playing")
    return _now()


def search_sessions(query: str = "", category: Optional[Category] = None, max_minutes: Optional[int] = None,
                    limit: int = 10) -> list[Session]:
    """Search sessions by keyword (rain, stress, focus), category and longest length in minutes, best rated first."""
    return sorted((s for s in map(_session, _SESSIONS)
                   if all(f" {w}" in f" {s['title']} {s['description']} {s['category']} {s['narrator'] or ''}".lower() for w in query.lower().split())
                   and category in (None, s["category"])
                   and (max_minutes is None or s["minutes"] <= max_minutes)), key=lambda s: -s["rating"])[:max(limit, 0)]


def get_daily_calm(date: str = TODAY) -> Session:
    """Get the Daily Calm, a new 10-minute meditation every day."""
    title = _DAILY[days_between("2026-01-01", not_future(date)) % len(_DAILY)]
    return _session((f"daily-{date}", f"Daily Calm: {title}", "meditation", f"The Daily Calm for {date}", "Maya", 10, 4.8))


@write
def play_session(session_id: str, sleep_timer_minutes: Optional[int] = None) -> Receipt:
    """Open Calm and play a session, with an optional sleep timer; it is added to the history."""
    above_zero(sleep_timer_minutes=sleep_timer_minutes)
    s = _get(session_id)
    _now().update(session_id=session_id, title=s["title"], minutes=s["minutes"], is_paused=False, sleep_timer_minutes=sleep_timer_minutes)
    _history().insert(0, (session_id, TODAY, NOW[11:]))
    timer = f", sleep timer {sleep_timer_minutes} min" if sleep_timer_minutes else ""
    return receipt("play", f"Playing \"{s['title']}\" in Calm ({s['minutes']} min{timer})", id=session_id)


def get_now_playing() -> NowPlaying:
    """Get the session that is playing or paused, and its sleep timer."""
    return {**_now()}


@write
def pause_session() -> Receipt:
    """Pause the session that is playing."""
    n = _playing()
    if n["is_paused"]:
        raise ValueError("already paused")
    n["is_paused"] = True
    return receipt("play", f"Paused \"{n['title']}\"", id=n["session_id"])


@write
def resume_session() -> Receipt:
    """Resume the paused session."""
    n = _playing()
    if not n["is_paused"]:
        raise ValueError("not paused")
    n["is_paused"] = False
    return receipt("play", f"Resumed \"{n['title']}\"", id=n["session_id"])


@write
def set_sleep_timer(minutes: int) -> Receipt:
    """Stop the current session after some minutes; 0 turns the timer off."""
    if minutes < 0:
        raise ValueError("minutes must be 0 or more")
    n = _playing()
    n["sleep_timer_minutes"] = minutes or None
    return receipt("timer", f"Sleep timer {f'{minutes} min' if minutes else 'off'} for \"{n['title']}\"", id=n["session_id"])


def list_favorites() -> list[Session]:
    """List favorite sessions, newest first."""
    return [_get(i) for i in _favorites()]


@write
def save_session(session_id: str, saved: bool = True) -> Receipt:
    """Add a session to favorites, or remove it with saved=False."""
    title, ids = _get(session_id)["title"], _favorites()
    if (session_id in ids) == saved:
        raise ValueError(f"already {'a favorite' if saved else 'not a favorite'}: {title}")
    ids.insert(0, session_id) if saved else ids.remove(session_id)
    return receipt("favorite", f"{'Added' if saved else 'Removed'} \"{title}\" {'to' if saved else 'from'} favorites", id=session_id)


def list_history(category: Optional[Category] = None, limit: int = 10) -> list[HistoryItem]:
    """List sessions the user has played, latest first."""
    rows = [(_get(i), d, t) for i, d, t in _history()]
    return [{"session_id": s["id"], "title": s["title"], "category": s["category"], "minutes": s["minutes"], "date": d, "time": t}
            for s, d, t in rows if category in (None, s["category"])][:max(0, min(limit, 12))]


def get_stats(days: int = 7) -> Stats:
    """Get sessions, mindful minutes, the day streak and the most played category for the last days up to today."""
    dates, played = last_days(TODAY, days), {d for _, d, _ in _history()}
    rows = [_get(i) for i, d, _ in _history() if d in dates]
    day, streak = TODAY if TODAY in played else shift(TODAY, -1), 0
    while day in played:
        day, streak = shift(day, -1), streak + 1
    categories = [s["category"] for s in rows]
    return {"start_date": dates[0], "end_date": TODAY, "sessions": len(rows), "mindful_minutes": sum(s["minutes"] for s in rows),
            "streak_days": streak, "top_category": max(sorted(set(categories)), key=categories.count, default=None)}


def list_mood_check_ins(days: int = 14) -> list[MoodCheckIn]:
    """List mood check-ins of the last days, latest first."""
    dates = last_days(TODAY, days)
    return [{**m} for m in state("calm.moods", _MOODS) if m["date"] in dates]


@write
def log_mood(mood: Mood, note: Optional[str] = None) -> Receipt:
    """Check in with how the user feels now."""
    mid = new_id("mood")
    state("calm.moods", _MOODS).insert(0, {"id": mid, "date": TODAY, "time": NOW[11:], "mood": mood, "note": note})
    return receipt("mood", f"Mood check-in: {mood}" + (f" ({note})" if note else ""), id=mid)


def list_programs() -> list[Program]:
    """List multi-day programs with the user's progress."""
    played = {i for i, _, _ in _history()}
    started = state("calm.programs", ["pg1"])
    return [{"id": p, "title": t, "description": d, "narrator": who, "days": len(rows),
             "days_completed": sum(f"{p}-{n}" in played for n in range(1, len(rows) + 1)), "started": p in started}
            for p, t, d, who, rows in _PROGRAMS]


def get_program(program_id: str) -> ProgramDetail:
    """Get a program with the session of each day; a day is completed when its session has been played."""
    p, played = find(list_programs(), program_id), {i for i, _, _ in _history()}
    rows = next(r[4] for r in _PROGRAMS if r[0] == program_id)
    return {**p, "sessions": [{"day": n, "session_id": f"{program_id}-{n}", "title": t, "minutes": m, "completed": f"{program_id}-{n}" in played}
                              for n, (t, m) in enumerate(rows, 1)]}


@write
def start_program(program_id: str) -> Receipt:
    """Join a program so that it shows as started; play its sessions to make progress."""
    p = find(list_programs(), program_id)
    if p["started"]:
        raise ValueError(f"already started: {p['title']}")
    state("calm.programs", ["pg1"]).append(program_id)
    return receipt("program", f"Started \"{p['title']}\" ({p['days']} days)", id=program_id)


def list_reminders() -> list[Reminder]:
    """List daily reminders for mindfulness, bedtime and mood check-ins."""
    return [{**r} for r in state("calm.reminders", _REMINDERS)]


@write
def set_reminder(kind: ReminderKind, time: Optional[str] = None, enabled: bool = True) -> Receipt:
    """Turn a daily reminder on or off and optionally change its time."""
    r = next(r for r in state("calm.reminders", _REMINDERS) if r["kind"] == kind)
    r.update(enabled=enabled, time=clock(time) if time else r["time"])
    return receipt("reminder", f"{kind.replace('_', ' ').capitalize()} reminder {'at ' + r['time'] + ' every day' if enabled else 'off'}", id=kind)
