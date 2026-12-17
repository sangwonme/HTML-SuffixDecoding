"""드리미: sleep tracking, sleep goal, alarms and sleep sounds."""
from __future__ import annotations

from datetime import date as _date, datetime, timedelta
from typing import List, Literal, Optional, TypedDict

from ._core import NOW, TODAY, Receipt, new_id, receipt, rng, state, write
from ._health import above_zero, clock, find, last_days, not_future, shift

Day = Literal["월", "화", "수", "목", "금", "토", "일"]
Mood = Literal["상쾌함", "보통", "피곤함"]
Factor = Literal["카페인", "음주", "야식", "운동", "스트레스", "낮잠"]
SoundCategory = Literal["자연", "백색소음", "음악"]


class SleepStage(TypedDict):
    stage: str          # 깊은 수면, 얕은 수면, 렘 수면, 깸
    minutes: int
    percent: int        # share of time in bed


class SleepRecord(TypedDict):
    date: str           # the morning the user woke up
    bedtime: str
    wake_time: str
    total_sleep_minutes: int  # without time awake
    score: int          # 0-100
    stages: List[SleepStage]  # empty for a record entered by hand
    source: str         # "measured" or "manual"
    mood: Optional[str]
    factors: List[str]
    memo: Optional[str]


class SleepStats(TypedDict):
    start_date: str
    end_date: str
    average_sleep_minutes: int
    average_score: int
    average_bedtime: str
    average_wake_time: str
    goal_minutes: int
    nights_goal_met: int
    sleep_debt_minutes: int   # sum of the minutes missing to the goal
    best_date: str
    worst_date: str


class NightSound(TypedDict):
    time: str
    kind: str           # 코골이, 잠꼬대, 뒤척임
    seconds: int


class SleepGoal(TypedDict):
    target_minutes: int
    wake_time: str
    recommended_bedtime: str  # wake_time minus target_minutes


class Alarm(TypedDict):
    id: str
    time: str
    repeat_days: List[str]    # empty = rings once
    smart_wake: bool          # wakes in light sleep up to 30 minutes earlier
    enabled: bool
    next_ring: Optional[str]  # "YYYY-MM-DDTHH:MM"; None when off


class SleepSound(TypedDict):
    id: str
    title: str
    category: str
    description: str


class SleepStatus(TypedDict):
    is_tracking: bool
    tracking_since: Optional[str]
    playing_sound: Optional[str]
    sound_timer_minutes: Optional[int]
    next_alarm: Optional[str]


_DAYS = "월화수목금토일"
_NOTES = {"2026-12-15": {"mood": "피곤함", "factors": ["카페인", "야식"], "memo": "늦게 커피를 마심"},
          "2026-12-12": {"mood": "피곤함", "factors": ["스트레스"], "memo": None},
          "2026-12-10": {"mood": "상쾌함", "factors": ["운동"], "memo": None}}
_ALARMS = [{"id": "al1", "time": "07:00", "repeat_days": ["월", "화", "수", "목", "금"], "smart_wake": True, "enabled": True},
           {"id": "al2", "time": "09:00", "repeat_days": ["토", "일"], "smart_wake": False, "enabled": False}]
_SOUNDS = [("ds1", "창밖의 빗소리", "자연", "잔잔하게 내리는 비"), ("ds2", "밤바다 파도", "자연", "느리게 밀려오는 파도"),
           ("ds3", "숲속 귀뚜라미", "자연", "여름밤 숲의 소리"), ("ds4", "모닥불", "자연", "타닥타닥 타는 장작"),
           ("ds5", "선풍기 소리", "백색소음", "일정한 바람 소리"), ("ds6", "핑크 노이즈", "백색소음", "부드러운 저음 소음"),
           ("ds7", "느린 피아노", "음악", "점점 작아지는 피아노 연주"), ("ds8", "자장가 오르골", "음악", "따뜻한 오르골 멜로디")]


def _alarms() -> list:
    return state("dreami.alarms", _ALARMS)


def _now() -> dict:
    return state("dreami.now", {"tracking_since": None, "sound": None, "timer": None})


def _to_minutes(time: str) -> int:
    return int(time[:2]) * 60 + int(time[3:])


def _to_time(minutes: float) -> str:
    h, m = divmod(round(minutes) % 1440, 60)
    return f"{h:02d}:{m:02d}"


def _hours(minutes: int) -> str:
    return f"{minutes // 60}시간" + (f" {minutes % 60}분" if minutes % 60 else "")


def get_sleep_record(date: str = TODAY) -> SleepRecord:
    """Get one night's sleep: total, stages, score and notes; date is the morning of waking up, so today means last night."""
    not_future(date)
    r = rng("dreami", date)
    deep, light, rem, awake = r.randint(50, 100), r.randint(190, 270), r.randint(60, 115), r.randint(8, 45)
    total, in_bed = deep + light + rem, deep + light + rem + awake
    bed = datetime(2026, 1, 1, 23, 0) + timedelta(minutes=r.randint(0, 100))
    return {"date": date, "bedtime": bed.strftime("%H:%M"), "wake_time": (bed + timedelta(minutes=in_bed)).strftime("%H:%M"),
            "total_sleep_minutes": total,
            "score": round(min(total / 480, 1) * 60 + min((deep + rem) / 200, 1) * 30 + 10 * (1 - awake / 60)),
            "stages": [{"stage": s, "minutes": m, "percent": round(100 * m / in_bed)}
                       for s, m in (("깊은 수면", deep), ("얕은 수면", light), ("렘 수면", rem), ("깸", awake))],
            "source": "measured", "mood": None, "factors": [], "memo": None, **state("dreami.changes", _NOTES).get(date, {})}


def list_sleep_records(end_date: str = TODAY, days: int = 7) -> list[SleepRecord]:
    """List nightly sleep records for up to 14 days that end on end_date, oldest first."""
    return [get_sleep_record(d) for d in last_days(end_date, days, 14)]


def get_sleep_stats(end_date: str = TODAY, days: int = 7) -> SleepStats:
    """Get averages, nights that met the sleep goal and sleep debt for the days up to end_date."""
    rows, goal = [get_sleep_record(d) for d in last_days(end_date, days)], get_sleep_goal()["target_minutes"]

    def mean(values: list) -> float:
        return sum(values) / len(values)

    best = sorted(rows, key=lambda r: r["score"])
    return {"start_date": rows[0]["date"], "end_date": end_date,
            "average_sleep_minutes": round(mean([r["total_sleep_minutes"] for r in rows])),
            "average_score": round(mean([r["score"] for r in rows])),
            "average_bedtime": _to_time(mean([(_to_minutes(r["bedtime"]) - 720) % 1440 for r in rows]) + 720),  # averages across midnight
            "average_wake_time": _to_time(mean([_to_minutes(r["wake_time"]) for r in rows])),
            "goal_minutes": goal, "nights_goal_met": sum(r["total_sleep_minutes"] >= goal for r in rows),
            "sleep_debt_minutes": sum(max(0, goal - r["total_sleep_minutes"]) for r in rows),
            "best_date": best[-1]["date"], "worst_date": best[0]["date"]}


def list_night_sounds(date: str = TODAY) -> list[NightSound]:
    """List snoring, sleep talking and tossing detected in the night before date, in order."""
    rec, r = get_sleep_record(date), rng("dreami-sounds", date)
    if rec["source"] == "manual":
        return []
    length = (_to_minutes(rec["wake_time"]) - _to_minutes(rec["bedtime"])) % 1440
    return [{"time": _to_time(_to_minutes(rec["bedtime"]) + m), "kind": r.choice(["코골이", "코골이", "잠꼬대", "뒤척임"]), "seconds": r.randint(5, 90)}
            for m in sorted(r.sample(range(20, length - 10), r.randint(3, 7)))]


@write
def log_sleep(bedtime: str, wake_time: str, date: str = TODAY) -> Receipt:
    """Enter a night by hand, replacing the measured record of that date."""
    bedtime, wake_time = clock(bedtime), clock(wake_time)
    total = (_to_minutes(wake_time) - _to_minutes(bedtime)) % 1440
    if total == 0:
        raise ValueError("bedtime and wake_time are the same")
    state("dreami.changes", _NOTES).setdefault(not_future(date), {}).update(
        bedtime=bedtime, wake_time=wake_time, total_sleep_minutes=total, stages=[], source="manual",
        score=round(min(total / 480, 1) * 100))  # only the length is known
    return receipt("sleep", f"{date} 수면 기록: {bedtime}~{wake_time}, {_hours(total)}", id=date)


@write
def update_sleep_note(date: str = TODAY, mood: Optional[Mood] = None, factors: Optional[List[Factor]] = None,
                      memo: Optional[str] = None) -> Receipt:
    """Add the morning mood, factors that affected sleep or a memo to a sleep record."""
    new = {k: v for k, v in (("mood", mood), ("factors", factors), ("memo", memo)) if v is not None}
    if not new:
        raise ValueError("nothing to change")
    state("dreami.changes", _NOTES).setdefault(not_future(date), {}).update(new)
    return receipt("sleep", f"{date} 수면 메모 저장: " + ", ".join(", ".join(v) if isinstance(v, list) else v for v in new.values()), id=date)


def get_sleep_goal() -> SleepGoal:
    """Get the sleep goal: target length, wake time and recommended bedtime."""
    g = state("dreami.goal", {"target_minutes": 450, "wake_time": "07:00"})
    return {**g, "recommended_bedtime": _to_time(_to_minutes(g["wake_time"]) - g["target_minutes"])}


@write
def set_sleep_goal(target_minutes: Optional[int] = None, wake_time: Optional[str] = None) -> Receipt:
    """Change the target sleep length or the wake time; the recommended bedtime follows."""
    if target_minutes is not None and not 180 <= target_minutes <= 720:
        raise ValueError("target_minutes must be 180-720")
    get_sleep_goal()
    new = {"target_minutes": target_minutes, "wake_time": clock(wake_time) if wake_time else None}
    state("dreami.goal", {}).update({k: v for k, v in new.items() if v is not None})
    g = get_sleep_goal()
    return receipt("goal", f"수면 목표 {_hours(g['target_minutes'])}, {g['recommended_bedtime']} 취침 {g['wake_time']} 기상", id="goal")


def _next_ring(alarm: dict) -> Optional[str]:
    for d in (shift(TODAY, i) for i in range(8)):
        if alarm["enabled"] and f"{d}T{alarm['time']}" > NOW and (
                not alarm["repeat_days"] or _DAYS[_date.fromisoformat(d).weekday()] in alarm["repeat_days"]):
            return f"{d}T{alarm['time']}"
    return None


def _alarm_text(a: dict) -> str:
    return f"{a['time']} 알람 ({'·'.join(a['repeat_days']) or '한 번'}{', 스마트 기상' if a['smart_wake'] else ''}{'' if a['enabled'] else ', 꺼짐'})"


def list_alarms() -> list[Alarm]:
    """List alarms with the next time each one rings."""
    return [{**a, "next_ring": _next_ring(a)} for a in sorted(_alarms(), key=lambda a: a["time"])]


@write
def create_alarm(time: str, repeat_days: Optional[List[Day]] = None, smart_wake: bool = True) -> Receipt:
    """Create an alarm; without repeat_days it rings once at the next such time."""
    a = {"id": new_id("alarm"), "time": clock(time), "repeat_days": sorted(set(repeat_days or []), key=_DAYS.index),
         "smart_wake": smart_wake, "enabled": True}
    _alarms().append(a)
    return receipt("alarm", f"{_alarm_text(a)} 추가", id=a["id"])


@write
def update_alarm(alarm_id: str, time: Optional[str] = None, repeat_days: Optional[List[Day]] = None,
                 smart_wake: Optional[bool] = None, enabled: Optional[bool] = None) -> Receipt:
    """Change an alarm's time, days or smart wake, or turn it on or off."""
    a = find(_alarms(), alarm_id)
    new = {"time": clock(time) if time else None, "smart_wake": smart_wake, "enabled": enabled,
           "repeat_days": None if repeat_days is None else sorted(set(repeat_days), key=_DAYS.index)}
    a.update({k: v for k, v in new.items() if v is not None})
    return receipt("alarm", f"알람 변경: {_alarm_text(a)}", id=alarm_id)


@write
def delete_alarm(alarm_id: str) -> Receipt:
    """Delete an alarm."""
    a = find(_alarms(), alarm_id)
    _alarms().remove(a)
    return receipt("alarm", f"{_alarm_text(a)} 삭제", id=alarm_id)


def list_sleep_sounds(category: Optional[SoundCategory] = None) -> list[SleepSound]:
    """List sounds to fall asleep to."""
    return [{"id": i, "title": t, "category": c, "description": d} for i, t, c, d in _SOUNDS if category in (None, c)]


@write
def play_sleep_sound(sound_id: str, timer_minutes: int = 30) -> Receipt:
    """Play a sleep sound that stops after timer_minutes."""
    above_zero(timer_minutes=timer_minutes)
    title = find(list_sleep_sounds(), sound_id)["title"]
    _now().update(sound=title, timer=timer_minutes)
    return receipt("sound", f"'{title}' 재생, {timer_minutes}분 뒤 꺼짐", id=sound_id)


@write
def stop_sleep_sound() -> Receipt:
    """Stop the sleep sound that is playing."""
    title = _now()["sound"]
    if not title:
        raise ValueError("no sound is playing")
    _now().update(sound=None, timer=None)
    return receipt("sound", f"'{title}' 정지")


@write
def start_tracking() -> Receipt:
    """Start measuring sleep now."""
    if _now()["tracking_since"]:
        raise ValueError("sleep is already being measured")
    _now()["tracking_since"] = NOW
    return receipt("tracking", f"{NOW[11:]} 수면 측정 시작")


@write
def stop_tracking() -> Receipt:
    """Stop the sleep measurement that is running."""
    if not _now()["tracking_since"]:
        raise ValueError("sleep is not being measured")
    _now()["tracking_since"] = None  # the demo clock stands still, so no new night is recorded
    return receipt("tracking", "수면 측정 종료")


def get_status() -> SleepStatus:
    """Get what is running now: sleep measurement, sleep sound and the next alarm."""
    n = _now()
    return {"is_tracking": bool(n["tracking_since"]), "tracking_since": n["tracking_since"], "playing_sound": n["sound"],
            "sound_timer_minutes": n["timer"], "next_alarm": min((a["next_ring"] for a in list_alarms() if a["next_ring"]), default=None)}
