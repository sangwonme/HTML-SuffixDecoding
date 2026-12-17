"""물때와날씨: tides, sea weather, fishing index and points, catch logs, saved spots and tide alarms."""
from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Literal, Optional, TypedDict

from . import _weather as _w
from ._core import NOW, TODAY, Place, Receipt, new_id, receipt, rng, state, write
from ._weather import Condition, SunMoon

TideType = Literal["만조", "간조"]  # high tide, low tide


class Tide(TypedDict):
    type: TideType
    time: str
    height_cm: int


class TideForecast(TypedDict):
    spot_id: str
    spot: str
    date: str
    tide_stage: str  # 물때 (7물때식)
    tides: list[Tide]
    wave_height_m: float  # the day's highest
    water_temp_c: float


class TideDay(TypedDict):
    date: str
    weekday: str
    lunar_day: int
    tide_stage: str
    high_tides: list[str]
    low_tides: list[str]
    tidal_range_cm: int


class SeaWeather(TypedDict):
    time: str
    condition: Condition
    temp_c: int
    rain_chance: int  # percent
    wind_ms: float
    wind_direction: str
    wave_height_m: float


class FishingIndex(TypedDict):
    date: str
    weekday: str
    grade: Literal["매우좋음", "좋음", "보통", "나쁨", "매우나쁨"]
    score: int  # 0-100
    best_time: str  # around the daytime high tide
    tide_stage: str
    wave_height_m: float
    max_wind_ms: float
    condition: Condition


class FishingPoint(TypedDict):
    id: str
    name: str
    type: Literal["방파제", "갯바위", "선착장", "백사장"]
    depth_m: int
    fish: list[str]
    bait: str
    has_parking: bool
    has_toilet: bool
    image_url: str


class MarineAlert(TypedDict):
    id: str
    title: str
    region: str
    starts_at: str
    ends_at: str
    status: Literal["발효중", "예정"]


class CatchReport(TypedDict):
    id: str
    author: str
    spot: str
    date: str
    fish: str
    count: int
    max_size_cm: int
    text: str


class CatchLog(TypedDict):
    id: str
    spot_id: str
    spot: str
    date: str
    tide_stage: str
    fish: str
    count: int
    max_size_cm: Optional[int]
    memo: str


class SavedSpot(TypedDict):
    id: str
    name: str
    address: str
    tide_stage: str  # today
    next_high_tide: str
    next_low_tide: str


class TideAlarm(TypedDict):
    id: str
    spot_id: str
    spot: str
    tide: TideType
    minutes_before: int
    enabled: bool
    next_alarm: Optional[str]


# id, name, other names, address, lat, lng, high tide delay after the moon's transit (h), mean level (cm), spring amplitude (cm), weather region
_SPOTS = [
    ("mt1", "을왕리", "Eurwangni Eulwangni Incheon", "인천 중구 을왕동", 37.4477, 126.3725, 4.5, 460, 390, "인천"),
    ("mt2", "대부도 방아머리", "Daebudo Ansan", "경기 안산시 단원구 대부북동", 37.2900, 126.5730, 4.6, 450, 380, "인천"),
    ("mt3", "안면도 방포항", "Anmyeondo Taean", "충남 태안군 안면읍", 36.5040, 126.3350, 3.6, 360, 300, "태안"),
    ("mt4", "군산 비응항", "Gunsan", "전북 군산시 비응도동", 35.9350, 126.5270, 3.1, 360, 290, "군산"),
    ("mt5", "목포 북항", "Mokpo", "전남 목포시 죽교동", 34.8060, 126.3650, 2.2, 250, 190, "목포"),
    ("mt6", "여수 국동항", "Yeosu", "전남 여수시 국동", 34.7270, 127.7220, 9.2, 190, 150, "여수"),
    ("mt7", "부산 다대포", "Busan Dadaepo", "부산 사하구 다대동", 35.0470, 128.9660, 8.2, 70, 55, "부산"),
    ("mt8", "제주 애월항", "Jeju Aewol", "제주 제주시 애월읍", 33.4670, 126.3180, 10.8, 150, 110, "제주"),
    ("mt9", "속초 동명항", "Sokcho", "강원 속초시 동명동", 38.2130, 128.6010, 3.0, 25, 12, "속초"),
    ("mt10", "강릉 사천진항", "Gangneung Sacheonjin", "강원 강릉시 사천면", 37.8370, 128.8760, 3.2, 25, 12, "강릉"),
    ("mt11", "포항 영일만항", "Pohang Yeongilman", "경북 포항시 북구 흥해읍", 36.1100, 129.4330, 4.0, 25, 11, "포항"),
    ("mt12", "울산 방어진항", "Ulsan Bangeojin", "울산 동구 방어동", 35.4830, 129.4300, 7.3, 40, 25, "울산"),
]
_FISH = {  # sea -> (fish, bait)
    "서해": [("우럭", "미꾸라지"), ("광어", "루어 웜"), ("노래미", "갯지렁이"), ("숭어", "크릴"), ("망둥어", "갯지렁이")],
    "남해": [("감성돔", "크릴"), ("볼락", "청갯지렁이"), ("학꽁치", "곤쟁이"), ("전갱이", "크릴"), ("농어", "루어 미노우")],
    "동해": [("가자미", "갯지렁이"), ("도루묵", "카드채비"), ("임연수어", "크릴"), ("황어", "갯지렁이"), ("볼락", "청갯지렁이")],
    "제주": [("벵에돔", "크릴"), ("방어", "메탈지그"), ("무늬오징어", "에기"), ("전갱이", "크릴"), ("참돔", "크릴")]}
_SEA_OF = {"인천": "서해", "태안": "서해", "군산": "서해", "목포": "서해", "여수": "남해", "부산": "남해", "제주": "제주"}  # others: 동해
_POINTS = [("방파제", "방파제", 6, True, True), ("갯바위", "갯바위", 9, False, False), ("선착장", "선착장", 4, True, True), ("백사장", "백사장", 2, True, True)]
_REPORTS = [("바다소년", "물 돌 때 입질이 몰렸어요."), ("새벽출조", "바람이 약해서 낚시하기 편했습니다."), ("초보강태공", "처음인데 손맛을 봤어요."),
            ("주말조사", "사람은 많았지만 자리는 있었어요."), ("방파제지기", "해 질 무렵이 가장 좋았습니다.")]
_WINDS = ("북풍", "북동풍", "동풍", "남동풍", "남풍", "남서풍", "서풍", "북서풍")
_STAGES = [*(f"{i}물" for i in range(7, 14)), "조금", "무시", *(f"{i}물" for i in range(1, 7))]  # lunar day 1 is 7물
_HALF_TIDE = timedelta(hours=_w.LUNAR_DAY / 4)  # from high tide to low tide


def _spot(spot_id: str) -> tuple:
    for s in _SPOTS:
        if s[0] == spot_id:
            return s
    raise ValueError(f"unknown spot_id: {spot_id}")


def _stage(date: str) -> str:
    return _STAGES[int(_w.moon_age(date)) % 15]


def _tides(spot_id: str, start: datetime, end: datetime) -> list[tuple]:
    """(time, type, height in cm) of every high and low tide from start until end."""
    delay, level, spring = _spot(spot_id)[6:9]
    first = _w.MOON_TRANSIT + timedelta(hours=delay)
    out = []
    for k in range(math.ceil((start - first) / _HALF_TIDE), math.ceil((end - first) / _HALF_TIDE)):
        t = first + k * _HALF_TIDE
        age = _w.moon_age(t.strftime("%Y-%m-%d"))
        amplitude = spring * (0.72 + 0.28 * math.cos(4 * math.pi * (age - 2) / 29.53))  # spring tide about 2 days after new/full moon
        out.append((t, "간조" if k % 2 else "만조", round(level + (-amplitude if k % 2 else amplitude))))
    return out


def _day_tides(spot_id: str, date: str) -> list[tuple]:
    start = datetime.strptime(date, "%Y-%m-%d")
    return _tides(spot_id, start, start + timedelta(days=1))


def _next_tide(spot_id: str, tide: str, minutes_before: int = 0) -> str:
    now, before = datetime.fromisoformat(NOW), timedelta(minutes=minutes_before)
    t = next(t for t, kind, _ in _tides(spot_id, now + before, now + before + timedelta(days=1)) if kind == tide)
    return (t - before).strftime("%Y-%m-%dT%H:%M")


def _logs() -> list[CatchLog]:
    return state("multtae.logs", [
        {"id": "ml1", "spot_id": "mt1", "spot": "을왕리", "date": "2026-11-28", "tide_stage": _stage("2026-11-28"), "fish": "우럭", "count": 3,
         "max_size_cm": 27, "memo": "친구들과 첫 출조"},
        {"id": "ml2", "spot_id": "mt2", "spot": "대부도 방아머리", "date": "2026-10-17", "tide_stage": _stage("2026-10-17"), "fish": "망둥어", "count": 12,
         "max_size_cm": 19, "memo": "오전에 많이 잡힘"}])


def _alarms() -> list[dict]:
    return state("multtae.alarms", [{"id": "ma1", "spot_id": "mt1", "tide": "만조", "minutes_before": 60, "enabled": True}])


def search_spots(query: str = "", limit: int = 12) -> list[Place]:
    """Search fishing spots by Korean or English name or region (empty query: all)."""
    return [{"id": i, "name": n, "category": "낚시터", "address": a, "lat": la, "lng": ln}
            for i, n, en, a, la, ln, *_ in _SPOTS if _w.matches(query, n, en, a)][:limit]


def get_tide_forecast(spot_id: str, date: str = TODAY) -> TideForecast:
    """Get high and low tide times, wave height and water temperature at a fishing spot on a date."""
    s = _spot(spot_id)
    return {"spot_id": spot_id, "spot": s[1], "date": date, "tide_stage": _stage(date),
            "tides": [{"type": kind, "time": t.strftime("%H:%M"), "height_cm": cm} for t, kind, cm in _day_tides(spot_id, date)],
            "wave_height_m": _w.wave_height(s[9], date), "water_temp_c": _w.water_temp(s[9], date)}


def list_tide_calendar(spot_id: str, start_date: str = TODAY, days: int = 7) -> list[TideDay]:
    """List the tide table (물때표) of a spot for 1-15 days from start_date."""
    out = []
    for d in _w.dates(start_date, days, 15):
        tides = _day_tides(spot_id, d)
        levels = [cm for _, _, cm in tides]
        out.append({"date": d, "weekday": _w.weekday(d), "lunar_day": int(_w.moon_age(d)) + 1, "tide_stage": _stage(d),
                    "high_tides": [t.strftime("%H:%M") for t, kind, _ in tides if kind == "만조"],
                    "low_tides": [t.strftime("%H:%M") for t, kind, _ in tides if kind == "간조"], "tidal_range_cm": max(levels) - min(levels)})
    return out


def list_sea_weather(spot_id: str, date: str = TODAY) -> list[SeaWeather]:
    """List sky, temperature, wind and waves at a spot every 3 hours of a day."""
    region, out = _spot(spot_id)[9], []
    for h in range(0, 24, 3):
        w, (wind, direction) = _w.hour(region, date, h), _w.wind(region, date, h)
        out.append({"time": f"{h:02d}:00", "condition": w.condition, "temp_c": w.temp, "rain_chance": w.rain, "wind_ms": round(wind, 1),
                    "wind_direction": _WINDS[direction], "wave_height_m": _w.wave_height(region, date, h)})
    return out


def get_sun_moon_times(spot_id: str, date: str = TODAY) -> SunMoon:
    """Get sunrise, sunset, moonrise, moonset, moon phase and lunar day at a spot."""
    s = _spot(spot_id)
    return _w.sun_moon(s[1], s[4], s[5], date)


def list_fishing_index(spot_id: str, start_date: str = TODAY, days: int = 7) -> list[FishingIndex]:
    """List how good each of 1-10 days is for fishing at a spot, from waves, wind, rain and tide, with the best time."""
    region, out = _spot(spot_id)[9], []
    for d in _w.dates(start_date, days, 10):
        wave, (wind, _), (low, high, rain, _) = _w.wave_height(region, d), _w.wind(region, d, 15), _w.day(region, d)
        stage = _stage(d)
        score = 100 - 18 * wave - 2.5 * wind - (25 if rain >= 60 else 0) - (10 if stage in ("조금", "무시") else 0)
        score = max(0, min(100, round(score)))
        day_highs = [t for t, kind, _ in _day_tides(spot_id, d) if kind == "만조"]
        t = min(day_highs, key=lambda t: abs(t.hour + t.minute / 60 - 12.5))
        t = min(max(t, t.replace(hour=2, minute=0)), t.replace(hour=21, minute=59))
        out.append({"date": d, "weekday": _w.weekday(d), "grade": ("매우나쁨", "나쁨", "보통", "좋음", "매우좋음")[sum(score >= x for x in (25, 45, 60, 75))],
                    "score": score, "best_time": f"{t - timedelta(hours=2):%H:%M}-{t + timedelta(hours=2):%H:%M}", "tide_stage": stage,
                    "wave_height_m": wave, "max_wind_ms": round(wind, 1), "condition": _w.condition(rain, (low + high) / 2)})
    return out


def list_fishing_points(spot_id: str, fish: Optional[str] = None) -> list[FishingPoint]:
    """List fishing points at a spot with depth, fish, bait and facilities, optionally only those with a certain fish."""
    s = _spot(spot_id)
    species, out = _FISH[_SEA_OF.get(s[9], "동해")], []
    for n, (label, kind, depth, parking, toilet) in enumerate(_POINTS, 1):
        here = rng("point", spot_id, n).sample(species, 2)
        out.append({"id": f"{spot_id}-p{n}", "name": f"{s[1]} {label}", "type": kind, "depth_m": depth + rng("depth", spot_id, n).randint(0, 3),
                    "fish": [f for f, _ in here], "bait": here[0][1], "has_parking": parking, "has_toilet": toilet,
                    "image_url": f"/img/multtae/{spot_id}-p{n}.jpg"})
    return [p for p in out if fish is None or fish in p["fish"]]


def list_marine_alerts(spot_id: Optional[str] = None) -> list[MarineAlert]:
    """List high-wave alerts (풍랑특보) from today to the day after tomorrow, for one spot or every coast (default)."""
    regions = [_spot(spot_id)[9]] if spot_id else list(dict.fromkeys(s[9] for s in _SPOTS))
    return [{"id": a["id"], "title": "풍랑경보" if a["severe"] else "풍랑주의보", "region": a["region"], "starts_at": a["starts_at"],
             "ends_at": a["ends_at"], "status": "발효중" if a["active"] else "예정"} for a in _w.alerts(regions, sea_only=True)]


def list_catch_reports(spot_id: str, fish: Optional[str] = None) -> list[CatchReport]:
    """List what other anglers recently caught at a spot, newest first."""
    s, r = _spot(spot_id), rng("reports", spot_id)
    species = [f for f, _ in _FISH[_SEA_OF.get(s[9], "동해")]]
    rows = [{"id": f"{spot_id}-r{n}", "author": author, "spot": s[1], "date": f"2026-12-{16 - 2 * n + r.randint(0, 1):02d}", "fish": r.choice(species),
             "count": r.randint(1, 9), "max_size_cm": r.randint(17, 34), "text": text} for n, (author, text) in enumerate(r.sample(_REPORTS, 5), 1)]
    return [c for c in rows if fish is None or fish == c["fish"]]


def list_catch_logs(spot_id: Optional[str] = None, fish: Optional[str] = None) -> list[CatchLog]:
    """List the user's own catch records, latest date first."""
    rows = [c for c in _logs() if spot_id in (None, c["spot_id"]) and fish in (None, c["fish"])]
    return sorted(rows, key=lambda c: c["date"], reverse=True)


@write
def log_catch(spot_id: str, fish: str, count: int, date: str = TODAY, max_size_cm: Optional[int] = None, memo: str = "") -> Receipt:
    """Record a catch: where, when, which fish, how many and the biggest size."""
    name, stage = _spot(spot_id)[1], _stage(date)
    if count < 1 or not fish.strip() or date > TODAY or (max_size_cm is not None and max_size_cm < 1):
        raise ValueError("a catch needs a fish, a count and size of at least 1 and a date up to today")
    cid = new_id("catch")
    _logs().append({"id": cid, "spot_id": spot_id, "spot": name, "date": date, "tide_stage": stage, "fish": fish, "count": count,
                    "max_size_cm": max_size_cm, "memo": memo})
    return receipt("catch", f"{date} {name} {fish} {count}마리 기록", id=cid)


@write
def delete_catch_log(log_id: str) -> Receipt:
    """Delete one of the user's catch records."""
    c = _w.find_row(_logs(), log_id)
    _logs().remove(c)
    return receipt("catch", f"{c['date']} {c['spot']} {c['fish']} 기록 삭제", id=log_id)


def list_saved_spots() -> list[SavedSpot]:
    """List the user's favorite fishing spots with today's tide stage and the next high and low tides."""
    return [{"id": i, "name": _spot(i)[1], "address": _spot(i)[3], "tide_stage": _stage(TODAY), "next_high_tide": _next_tide(i, "만조"),
             "next_low_tide": _next_tide(i, "간조")} for i in state("multtae.saved", ["mt1", "mt2"])]


@write
def save_spot(spot_id: str, saved: bool = True) -> Receipt:
    """Add a fishing spot to favorites, or remove it with saved=False."""
    name, ids = _spot(spot_id)[1], state("multtae.saved", ["mt1", "mt2"])
    if saved and spot_id not in ids:
        ids.append(spot_id)
    if not saved:
        if spot_id not in ids:
            raise ValueError(f"{name} is not in favorites")
        ids.remove(spot_id)
    return receipt("saved", f"{name} {'즐겨찾기에 추가' if saved else '즐겨찾기에서 삭제'}", id=spot_id)


def list_tide_alarms() -> list[TideAlarm]:
    """List the user's tide alarms and when each one rings next."""
    return [{**a, "spot": _spot(a["spot_id"])[1],
             "next_alarm": _next_tide(a["spot_id"], a["tide"], a["minutes_before"]) if a["enabled"] else None} for a in _alarms()]


@write
def create_tide_alarm(spot_id: str, tide: TideType = "만조", minutes_before: int = 60) -> Receipt:
    """Ring an alarm before every high or low tide at a spot."""
    name = _spot(spot_id)[1]
    if not 0 <= minutes_before <= 360:
        raise ValueError("minutes_before must be 0-360")
    aid = new_id("alarm")
    _alarms().append({"id": aid, "spot_id": spot_id, "tide": tide, "minutes_before": minutes_before, "enabled": True})
    return receipt("alarm", f"{name} {tide} {minutes_before}분 전 알람 추가", id=aid)


@write
def update_tide_alarm(alarm_id: str, minutes_before: Optional[int] = None, enabled: Optional[bool] = None) -> Receipt:
    """Change how early a tide alarm rings, or turn it on or off."""
    a = _w.find_row(_alarms(), alarm_id)
    if minutes_before is not None and not 0 <= minutes_before <= 360:
        raise ValueError("minutes_before must be 0-360")
    a.update(minutes_before=a["minutes_before"] if minutes_before is None else minutes_before, enabled=a["enabled"] if enabled is None else enabled)
    return receipt("alarm", f"{_spot(a['spot_id'])[1]} {a['tide']} {a['minutes_before']}분 전 알람 {'켜짐' if a['enabled'] else '꺼짐'}", id=alarm_id)


@write
def delete_tide_alarm(alarm_id: str) -> Receipt:
    """Delete a tide alarm."""
    a = _w.find_row(_alarms(), alarm_id)
    _alarms().remove(a)
    return receipt("alarm", f"{_spot(a['spot_id'])[1]} {a['tide']} 알람 삭제", id=alarm_id)
