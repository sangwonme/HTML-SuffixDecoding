"""핑크다이어리: period records, cycle estimates, daily symptoms and medication (dummy history, not medical advice)."""
from __future__ import annotations

from typing import List, Literal, Optional, TypedDict

from ._core import TODAY, Receipt, new_id, receipt, state, write
from ._health import clock, days_between, find, last_days, not_future, shift

Symptom = Literal["복통", "두통", "허리 통증", "가슴 통증", "피로", "부종", "여드름", "식욕 증가"]
Mood = Literal["좋음", "보통", "예민", "우울", "불안"]
Flow = Literal["적음", "보통", "많음"]
ReminderKind = Literal["생리 예정일", "가임기", "배란 예정일"]


class Period(TypedDict):
    id: str
    start_date: str
    end_date: Optional[str]     # None = not recorded yet
    cycle_days: Optional[int]   # days until the next period started; None for the latest


class PeriodEstimate(TypedDict):
    start_date: str
    end_date: str
    days_left: int              # from today; negative = the expected date has passed
    fertile_start: str
    fertile_end: str
    ovulation_date: str
    average_cycle_days: int
    basis: str


class CycleStatus(TypedDict):
    date: str
    cycle_day: int              # 1 = first day of the period
    phase: Literal["생리 중", "난포기", "가임기", "황체기", "예정일 지남"]
    next_period_date: str
    days_to_next_period: int    # from date; negative = late
    basis: str


class CalendarEvent(TypedDict):
    kind: Literal["생리", "생리 예정", "가임기", "배란 예정일"]
    start_date: str
    end_date: str
    is_estimate: bool


class SymptomCount(TypedDict):
    symptom: str
    days: int


class CycleStats(TypedDict):
    recorded_cycles: int
    average_cycle_days: int
    shortest_cycle_days: Optional[int]
    longest_cycle_days: Optional[int]
    average_period_days: int
    is_regular: Optional[bool]  # cycles differ by at most 7 days; None = not enough records
    frequent_symptoms: List[SymptomCount]
    basis: str


class DailyRecord(TypedDict):
    date: str
    symptoms: List[str]
    mood: Optional[str]
    flow: Optional[str]
    temperature_c: Optional[float]
    memo: Optional[str]


class Medication(TypedDict):
    id: str
    name: str
    dose: str
    time: str
    date: str
    taken: bool                 # on date


class Reminder(TypedDict):
    kind: str
    days_before: int
    time: str
    enabled: bool
    next_date: Optional[str]    # estimate; None when off


_HISTORY = [("2026-12-08", 5), ("2026-11-10", 5), ("2026-10-14", 4), ("2026-09-15", 5), ("2026-08-18", 6), ("2026-07-21", 5)]
_DAILY = {d: {"date": d, "symptoms": s, "mood": m, "flow": f, "temperature_c": t, "memo": n} for d, s, m, f, t, n in [
    ("2026-12-15", [], "좋음", None, 36.4, None), ("2026-12-10", ["피로"], "보통", "보통", None, None),
    ("2026-12-09", ["복통", "허리 통증"], "예민", "많음", None, "따뜻한 물주머니가 도움이 됨"), ("2026-12-08", ["복통", "피로"], "예민", "보통", 36.5, None),
    ("2026-12-06", ["여드름", "식욕 증가"], "우울", None, 36.8, None), ("2026-11-11", ["복통", "두통"], "예민", "많음", None, None),
    ("2026-11-10", ["복통"], "보통", "보통", None, None), ("2026-11-08", ["부종", "식욕 증가"], "예민", None, None, None)]}
_MEDICATIONS = [{"id": "pm1", "name": "철분제", "dose": "1정", "time": "09:00"}, {"id": "pm2", "name": "비타민 D", "dose": "1캡슐", "time": "13:00"}]
_REMINDERS = [{"kind": "생리 예정일", "days_before": 2, "time": "09:00", "enabled": True},
              {"kind": "가임기", "days_before": 1, "time": "09:00", "enabled": False},
              {"kind": "배란 예정일", "days_before": 0, "time": "09:00", "enabled": False}]
_NOTE = "추정치이며 의학적 조언이 아닙니다"


def _periods() -> list:
    """Recorded periods, latest first."""
    rows = state("pinkdiary.periods", [{"id": f"pp{i}", "start_date": s, "end_date": shift(s, n - 1)} for i, (s, n) in enumerate(_HISTORY, 1)])
    rows.sort(key=lambda p: p["start_date"], reverse=True)
    return rows


def _daily() -> dict:
    return state("pinkdiary.daily", _DAILY)


def _cycles() -> list:
    return [p["cycle_days"] for p in list_periods(99) if p["cycle_days"] and 15 <= p["cycle_days"] <= 60]  # leave out record mistakes


def _averages() -> tuple:
    """Average cycle and period days, and what they are based on."""
    cycles = _cycles()[:6]
    lengths = [days_between(p["start_date"], p["end_date"]) + 1 for p in _periods()[:6] if p["end_date"]]
    return (round(sum(cycles) / len(cycles)) if cycles else 28, round(sum(lengths) / len(lengths)) if lengths else 5,
            f"최근 {len(cycles)}회 주기 평균으로 계산한 {_NOTE}" if cycles else f"기록이 부족해 28일 주기로 계산한 {_NOTE}")


def _check_period(start: str, end: Optional[str]) -> None:
    not_future(start)
    if end and not 0 <= days_between(start, not_future(end)) <= 14:
        raise ValueError("end_date must be 0-14 days after start_date")


def list_periods(limit: int = 6) -> list[Period]:
    """List recorded periods, latest first."""
    rows = _periods()
    later = [None] + rows
    return [{**p, "cycle_days": days_between(p["start_date"], nxt["start_date"]) if nxt else None} for p, nxt in zip(rows, later)][:max(limit, 0)]


def estimate_next_periods(last_start_date: Optional[str] = None, count: int = 1) -> list[PeriodEstimate]:
    """Estimate the next periods and fertile windows from the average cycle, counted from the last recorded start or a given one."""
    if not last_start_date and not _periods():
        raise ValueError("no period is recorded; give last_start_date")
    if not 1 <= count <= 12:
        raise ValueError("count must be 1-12")
    last = not_future(last_start_date or _periods()[0]["start_date"])
    cycle, length, basis = _averages()
    starts = [shift(last, cycle * i) for i in range(1, count + 1)]
    return [{"start_date": s, "end_date": shift(s, length - 1), "days_left": days_between(TODAY, s),
             "fertile_start": shift(s, -19), "fertile_end": shift(s, -13), "ovulation_date": shift(s, -14),
             "average_cycle_days": cycle, "basis": basis}
            for s in starts]


@write
def log_period(start_date: str, end_date: Optional[str] = None) -> Receipt:
    """Record a period's start date, and its end date if it is over; a start within 7 days of a recorded one corrects that record."""
    _check_period(start_date, end_date)
    text = f"{start_date} 시작" + (f", {end_date} 종료" if end_date else "")
    for p in _periods():
        if abs(days_between(p["start_date"], start_date)) <= 7:
            end = end_date or p["end_date"]
            p.update(start_date=start_date, end_date=end if end and end >= start_date else None)
            return receipt("period", f"생리 기록 수정: {text}", id=p["id"])
    pid = new_id("period")
    _periods().append({"id": pid, "start_date": start_date, "end_date": end_date})
    return receipt("period", f"생리 기록: {text}", id=pid)


@write
def update_period(period_id: str, start_date: Optional[str] = None, end_date: Optional[str] = None) -> Receipt:
    """Correct the start or end date of a recorded period."""
    p = find(_periods(), period_id)
    start, end = start_date or p["start_date"], end_date or p["end_date"]
    _check_period(start, end)
    p.update(start_date=start, end_date=end)
    return receipt("period", f"생리 기록 수정: {start} 시작, {end + ' 종료' if end else '진행 중'}", id=period_id)


@write
def delete_period(period_id: str) -> Receipt:
    """Delete a recorded period."""
    p = find(_periods(), period_id)
    _periods().remove(p)
    return receipt("period", f"{p['start_date']} 생리 기록 삭제", id=period_id)


def get_cycle_status(date: str = TODAY) -> CycleStatus:
    """Get the cycle day, the estimated phase and the days to the next period on a date."""
    estimates, recorded = estimate_next_periods(count=12), [p["start_date"] for p in _periods()]
    late = estimates[0]["days_left"] <= 0  # expected by now, but not recorded
    starts = sorted(recorded + [e["start_date"] for e in (estimates[:1] if late else estimates)])
    now = max((s for s in (recorded if late else starts) if days_between(s, date) >= 0), default=None)
    nxt = min((s for s in starts if now and s > now), default=None)
    if not now or not nxt:
        raise ValueError(f"no cycle data for {date}")
    ends = {p["start_date"]: p["end_date"] for p in _periods()}
    end, left = ends.get(now) or shift(now, _averages()[1] - 1), days_between(date, nxt)
    phase = ("예정일 지남" if left < 0 else "생리 중" if date <= end else "난포기" if left > 19 else "가임기" if left >= 13 else "황체기")
    return {"date": date, "cycle_day": days_between(now, date) + 1, "phase": phase, "next_period_date": nxt, "days_to_next_period": left,
            "basis": estimates[0]["basis"]}


def list_calendar_events(month: str = TODAY[:7]) -> list[CalendarEvent]:
    """List recorded periods and estimated periods, fertile windows and ovulation days of a month ("YYYY-MM"), in order."""
    first, length = f"{month}-01", _averages()[1]
    last = shift(f"{shift(first, 31)[:7]}-01", -1)
    rows = [("생리", p["start_date"], p["end_date"] or shift(p["start_date"], length - 1), False) for p in _periods()]
    estimates = estimate_next_periods(count=12)
    rows += [("생리 예정", e["start_date"], e["end_date"], True) for e in estimates]
    for s in [e["start_date"] for e in estimates] + [p["start_date"] for p in _periods()]:
        rows += [("가임기", shift(s, -19), shift(s, -13), True), ("배란 예정일", shift(s, -14), shift(s, -14), True)]
    return [{"kind": k, "start_date": a, "end_date": b, "is_estimate": e} for k, a, b, e in sorted(rows, key=lambda r: r[1]) if a <= last and b >= first]


def get_cycle_stats() -> CycleStats:
    """Get average, shortest and longest cycle, regularity and the most frequent symptoms."""
    cycles, (cycle, length, basis) = _cycles()[:6], _averages()
    symptoms = [s for r in _daily().values() for s in r["symptoms"]]
    top = sorted(dict.fromkeys(symptoms), key=lambda s: -symptoms.count(s))[:5]
    return {"recorded_cycles": len(cycles), "average_cycle_days": cycle, "shortest_cycle_days": min(cycles, default=None),
            "longest_cycle_days": max(cycles, default=None), "average_period_days": length,
            "is_regular": max(cycles) - min(cycles) <= 7 if len(cycles) > 1 else None,
            "frequent_symptoms": [{"symptom": s, "days": symptoms.count(s)} for s in top], "basis": basis}


def list_daily_records(end_date: str = TODAY, days: int = 14) -> list[DailyRecord]:
    """List daily records of symptoms, mood, flow and temperature for the days up to end_date, latest first."""
    return [{**_daily()[d]} for d in last_days(end_date, days, 92)[::-1] if d in _daily()][:12]


@write
def log_daily_record(date: str = TODAY, symptoms: Optional[List[Symptom]] = None, mood: Optional[Mood] = None, flow: Optional[Flow] = None,
                     temperature_c: Optional[float] = None, memo: Optional[str] = None) -> Receipt:
    """Record symptoms, mood, flow, body temperature or a memo for a day; fields left out keep their value."""
    new = {k: v for k, v in (("symptoms", symptoms), ("mood", mood), ("flow", flow), ("temperature_c", temperature_c), ("memo", memo)) if v is not None}
    if not new or (temperature_c is not None and not 34 <= temperature_c <= 43):
        raise ValueError("needs at least one value, and a temperature of 34-43")
    empty = {"date": date, "symptoms": [], "mood": None, "flow": None, "temperature_c": None, "memo": None}
    _daily().setdefault(not_future(date), empty).update(new)
    return receipt("daily", f"{date} 기록: " + ", ".join(", ".join(v) if isinstance(v, list) else str(v) for v in new.values()), id=date)


@write
def delete_daily_record(date: str) -> Receipt:
    """Delete the daily record of a date."""
    if date not in _daily():
        raise ValueError(f"no daily record on {date}")
    del _daily()[date]
    return receipt("daily", f"{date} 기록 삭제", id=date)


def _medications() -> list:
    return state("pinkdiary.medications", _MEDICATIONS)


def _taken() -> list:
    return state("pinkdiary.taken", [[m, shift(TODAY, -i)] for m in ("pm1", "pm2") for i in (1, 2, 4)])


def list_medications(date: str = TODAY) -> list[Medication]:
    """List medication reminders and whether each was taken on a date."""
    shift(date, 0)
    return [{**m, "date": date, "taken": [m["id"], date] in _taken()} for m in sorted(_medications(), key=lambda m: m["time"])]


@write
def add_medication(name: str, time: str, dose: str = "1정") -> Receipt:
    """Add a daily medication reminder."""
    if not name.strip():
        raise ValueError("name is empty")
    m = {"id": new_id("medication"), "name": name, "dose": dose, "time": clock(time)}
    _medications().append(m)
    return receipt("medication", f"매일 {m['time']} {name} {dose} 복용 알림 추가", id=m["id"])


@write
def log_medication(medication_id: str, taken: bool = True, date: str = TODAY) -> Receipt:
    """Mark a medication as taken or not taken on a date."""
    name, key = find(_medications(), medication_id)["name"], [medication_id, not_future(date)]
    if key in _taken():
        _taken().remove(key)
    if taken:
        _taken().append(key)
    return receipt("medication", f"{date} {name} {'복용 완료' if taken else '복용 취소'}", id=medication_id)


@write
def delete_medication(medication_id: str) -> Receipt:
    """Delete a medication reminder."""
    m = find(_medications(), medication_id)
    _medications().remove(m)
    return receipt("medication", f"{m['name']} 복용 알림 삭제", id=medication_id)


def list_reminders() -> list[Reminder]:
    """List cycle reminders with the estimated date each one comes next."""
    field = {"생리 예정일": "start_date", "가임기": "fertile_start", "배란 예정일": "ovulation_date"}
    estimates = estimate_next_periods(count=12) if _periods() else []

    def next_date(r: dict) -> Optional[str]:
        dates = [shift(e[field[r["kind"]]], -r["days_before"]) for e in estimates]
        return next((d for d in dates if d > TODAY), None) if r["enabled"] else None

    return [{**r, "next_date": next_date(r)} for r in state("pinkdiary.reminders", _REMINDERS)]


@write
def set_reminder(kind: ReminderKind, enabled: bool = True, days_before: Optional[int] = None, time: Optional[str] = None) -> Receipt:
    """Turn a cycle reminder on or off and change how many days before and at what time it comes."""
    if days_before is not None and not 0 <= days_before <= 7:
        raise ValueError("days_before must be 0-7")
    r = next(r for r in state("pinkdiary.reminders", _REMINDERS) if r["kind"] == kind)
    r.update(enabled=enabled, days_before=r["days_before"] if days_before is None else days_before, time=clock(time) if time else r["time"])
    when = "당일" if r["days_before"] == 0 else f"{r['days_before']}일 전"
    return receipt("reminder", f"{kind} {when} {r['time']} 알림 켜짐" if enabled else f"{kind} 알림 꺼짐", id=kind)
