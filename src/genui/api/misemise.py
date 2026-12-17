"""미세미세: fine dust and air quality, stations, city rankings, saved locations and notifications."""
from __future__ import annotations

import math
from datetime import date as Date, timedelta
from typing import Literal, Optional, TypedDict

from . import _weather as _w
from ._core import NOW, TODAY, Place, Receipt, receipt, rng, state, write
from ._weather import Repeat

Grade = Literal["좋음", "보통", "나쁨", "매우나쁨"]
Color = Literal["blue", "green", "orange", "red"]
_GRADES = ("좋음", "보통", "나쁨", "매우나쁨")
_COLORS = ("blue", "green", "orange", "red")


class AirQuality(TypedDict):
    location_id: str
    location: str
    date: str
    updated_at: str
    pm10: int   # µg/m³
    pm25: int   # µg/m³
    pm10_grade: Grade
    pm25_grade: Grade
    grade: Grade  # the worse of the two
    color: Color
    mask_recommended: bool
    standard: Literal["korea", "who"]  # grading standard in use


class Pollutant(TypedDict):
    name: str
    value: float
    unit: str
    grade: Grade
    color: Color


class HourlyAirQuality(TypedDict):
    time: str
    pm10: int
    pm25: int
    grade: Grade
    color: Color


class DailyAirQuality(TypedDict):
    date: str
    weekday: str
    pm10: int
    pm25: int
    grade: Grade
    color: Color
    morning_grade: Grade
    afternoon_grade: Grade
    mask_recommended: bool


class Station(TypedDict):
    id: str
    name: str
    address: str
    network: Literal["도시대기", "도로변대기"]
    distance_km: float  # from the chosen location
    pm10: int
    pm25: int
    grade: Grade
    color: Color


class CityRank(TypedDict):
    rank: int
    location_id: str
    location: str
    value: int
    grade: Grade
    color: Color


class DustAlert(TypedDict):
    id: str
    region: str
    title: str
    date: str
    issued_at: str
    lifted_at: Optional[str]
    status: Literal["발령중", "해제"]
    peak_pm25: int


class SavedLocation(TypedDict):
    id: str
    name: str
    is_main: bool
    pm10: int
    pm25: int
    grade: Grade
    color: Color


class Notification(TypedDict):
    id: str
    type: Literal["daily", "bad_air"]
    location_id: str
    location: str
    time: str
    repeat: Repeat
    enabled: bool


_LIMITS = {  # upper limits of 좋음, 보통, 나쁨
    "korea": {"pm10": (30, 80, 150), "pm25": (15, 35, 75)},
    "who": {"pm10": (30, 50, 100), "pm25": (15, 25, 50)}}
_GASES = [("오존", 0.004, 0.045, 3, (0.030, 0.090, 0.150)), ("이산화질소", 0.008, 0.055, 3, (0.030, 0.060, 0.200)),
          ("일산화탄소", 0.3, 1.2, 1, (2, 9, 15)), ("아황산가스", 0.002, 0.006, 3, (0.020, 0.050, 0.150))]  # ppm: low, high, decimals, limits
_STATIONS = [("제1측정소", "도시대기", 0.004, 0.006), ("제2측정소", "도시대기", -0.011, 0.009), ("도로변 측정소", "도로변대기", 0.016, -0.012),
             ("공원 측정소", "도시대기", -0.024, -0.021)]  # name, network, lat and lng offset from the location
_HOUR = int(NOW[11:13])


def _notifications() -> list[Notification]:
    return state("misemise.notifications", [
        {"id": "mn1", "type": "bad_air", "location_id": "seoul", "location": "서울", "time": "07:30", "repeat": "weekdays", "enabled": True}])


def _standard() -> dict:
    return state("misemise.standard", {"name": "korea"})


def _grade(pm10: float, pm25: float) -> tuple:
    """(pm10 level, pm25 level, worse level), each 0-3."""
    limits = _LIMITS[_standard()["name"]]
    a, b = sum(pm10 > x for x in limits["pm10"]), sum(pm25 > x for x in limits["pm25"])
    return a, b, max(a, b)


def _dust(location_id: str, region: str, date: str, h: int = _HOUR) -> tuple:
    """(pm10, pm25) at an hour; it changes slowly from day to day, peaks in rush hours and rain washes it out."""
    yesterday = (Date.fromisoformat(date) - timedelta(days=1)).isoformat()
    base = sum(rng("dust", _w.area(region), d).triangular(6, 130, 25) for d in (yesterday, date)) / 2
    rush = lambda x: 1 + 0.15 * math.cos((x - 9) / 6 * math.pi)  # highest at 09:00 and 21:00, lowest at 03:00 and 15:00
    washed = 0.4 if _w.day(region, date)[2] >= 60 else 1
    pm25 = round(base * washed * rush(h) / rush(_HOUR) * rng("dust", location_id, date).uniform(0.9, 1.1))
    return round(pm25 * rng("dust10", location_id, date).uniform(1.6, 2.1)), pm25


def _level(pm10: float, pm25: float) -> dict:
    g = _grade(pm10, pm25)[2]
    return {"grade": _GRADES[g], "color": _COLORS[g]}


def search_locations(query: str = "", limit: int = 12) -> list[Place]:
    """Search cities and districts with a dust reading by Korean or English name (empty query: the main ones)."""
    return _w.find_locations(query, limit)


def get_air_quality(location: Optional[str] = None, date: str = TODAY) -> AirQuality:
    """Get dust levels, grade and mask advice (today: now, later: forecast); location is a name or an id (default: the main location)."""
    lid, name, region = _w.locate("misemise", location)
    pm10, pm25 = _dust(lid, region, date)
    g10, g25, g = _grade(pm10, pm25)
    return {"location_id": lid, "location": name, "date": date, "updated_at": NOW, "pm10": pm10, "pm25": pm25,
            "pm10_grade": _GRADES[g10], "pm25_grade": _GRADES[g25], "grade": _GRADES[g],
            "color": _COLORS[g], "mask_recommended": g >= 2, "standard": _standard()["name"]}


def list_pollutants(location: Optional[str] = None) -> list[Pollutant]:
    """List all six pollutants now: PM10, PM2.5, ozone, nitrogen dioxide, carbon monoxide and sulfur dioxide."""
    lid, _, region = _w.locate("misemise", location)
    pm10, pm25 = _dust(lid, region, TODAY)
    g10, g25, _ = _grade(pm10, pm25)
    out = [{"name": "미세먼지", "value": pm10, "unit": "µg/m³", "grade": _GRADES[g10], "color": _COLORS[g10]},
           {"name": "초미세먼지", "value": pm25, "unit": "µg/m³", "grade": _GRADES[g25], "color": _COLORS[g25]}]
    for name, low, high, digits, limits in _GASES:
        value = round(rng(name, lid, TODAY).uniform(low, high), digits)
        g = sum(value > x for x in limits)
        out.append({"name": name, "value": value, "unit": "ppm", "grade": _GRADES[g], "color": _COLORS[g]})
    return out


def list_hourly_air_quality(location: Optional[str] = None, date: str = TODAY, start_time: str = "06:00",
                            end_time: str = "21:00") -> list[HourlyAirQuality]:
    """List hourly dust levels of one day between two times (after now: forecast)."""
    lid, _, region = _w.locate("misemise", location)
    rows = [(h, *_dust(lid, region, date, h)) for h in _w.hours(start_time, end_time)]
    return [{"time": f"{h:02d}:00", "pm10": a, "pm25": b, **_level(a, b)} for h, a, b in rows]


def list_air_quality_forecast(location: Optional[str] = None, start_date: str = TODAY, days: int = 5) -> list[DailyAirQuality]:
    """List the daily dust forecast for 1-7 days from start_date, with morning and afternoon grades."""
    lid, _, region = _w.locate("misemise", location)
    out = []
    for d in _w.dates(start_date, days, 7):
        pm10, pm25 = _dust(lid, region, d)
        level = _level(pm10, pm25)
        out.append({"date": d, "weekday": _w.weekday(d), "pm10": pm10, "pm25": pm25, **level,
                    "morning_grade": _level(*_dust(lid, region, d, 9))["grade"],
                    "afternoon_grade": _level(*_dust(lid, region, d, 15))["grade"],
                    "mask_recommended": level["grade"] in ("나쁨", "매우나쁨")})
    return out


def list_stations(location: Optional[str] = None, network: Optional[Literal["도시대기", "도로변대기"]] = None) -> list[Station]:
    """List measuring stations near a location with their readings, nearest first."""
    lid, name, region = _w.locate("misemise", location)
    address, out = _w.resolve(lid)[4], []
    for n, (label, net, dlat, dlng) in enumerate(_STATIONS, 1):
        k = rng("station", lid, n).uniform(0.9, 1.1) + (0.15 if net == "도로변대기" else 0)
        pm10, pm25 = (round(v * k) for v in _dust(lid, region, TODAY))
        out.append({"id": f"{lid}-s{n}", "name": f"{name} {label}", "address": address, "network": net,
                    "distance_km": round(math.hypot(dlat * 111, dlng * 88), 1), "pm10": pm10, "pm25": pm25, **_level(pm10, pm25)})
    return sorted((s for s in out if network in (None, s["network"])), key=lambda s: s["distance_km"])


def list_city_rankings(pollutant: Literal["pm10", "pm25"] = "pm25", order: Literal["worst", "best"] = "worst",
                       limit: int = 10) -> list[CityRank]:
    """Rank Korean cities by dust level now, worst or cleanest first."""
    cities = [r for r in _w._LOCATIONS if not r[4].startswith("서울 ")]
    rows = sorted(((r, _dust(r[0], r[3], TODAY)[pollutant == "pm25"]) for r in cities), key=lambda x: x[1], reverse=order == "worst")
    out = []
    for n, (r, value) in enumerate(rows[:limit], 1):
        g = _grade(value, 0)[0] if pollutant == "pm10" else _grade(0, value)[1]
        out.append({"rank": n, "location_id": r[0], "location": r[1], "value": value, "grade": _GRADES[g], "color": _COLORS[g]})
    return out


def list_dust_alerts(location: Optional[str] = None, days: int = 7) -> list[DustAlert]:
    """List ultrafine dust alerts (PM2.5 of 75 or more) of the last 1-30 days, newest first, for one location or every city (default)."""
    places = [_w.resolve(location)] if location else [r for r in _w._LOCATIONS if not r[4].startswith("서울 ")]
    first = (Date.fromisoformat(TODAY) - timedelta(days=days - 1)).isoformat()
    out = []
    for d in _w.dates(first, days, 30)[::-1]:
        for r in places:
            levels = [(h, _dust(r[0], r[3], d, h)[1]) for h in range(24) if f"{d}T{h:02d}:00" <= NOW]
            high = [x for x in levels if x[1] >= 75]
            if high:
                over = high[-1][0] < levels[-1][0] or d < TODAY
                peak = max(v for _, v in high)
                out.append({"id": f"{r[0]}-{d}", "region": r[1], "title": f"초미세먼지 {'경보' if peak >= 150 else '주의보'}", "date": d,
                            "issued_at": f"{high[0][0]:02d}:00", "lifted_at": f"{high[-1][0] + 1:02d}:00" if over else None,
                            "status": "해제" if over else "발령중", "peak_pm25": peak})
    return out[:12]


def list_saved_locations() -> list[SavedLocation]:
    """List the user's saved locations with their air quality now; is_main marks the default one."""
    rows = [get_air_quality(i) for i in _w.saved_ids("misemise")]
    return [{"id": a["location_id"], "name": a["location"], "is_main": a["location_id"] == _w.main_location("misemise")["id"],
             "pm10": a["pm10"], "pm25": a["pm25"], "grade": a["grade"], "color": a["color"]} for a in rows]


@write
def save_location(location: str, saved: bool = True) -> Receipt:
    """Save a location, or remove it from the saved list with saved=False."""
    return _w.save_place("misemise", location, saved)


@write
def set_main_location(location: str) -> Receipt:
    """Make a location the main one, used whenever no location is given."""
    return _w.set_main("misemise", location)


@write
def set_standard(standard: Literal["korea", "who"]) -> Receipt:
    """Choose the grading standard: the Korean one or the stricter WHO one."""
    _standard()["name"] = standard
    return receipt("standard", f"등급 기준을 {'한국 환경부' if standard == 'korea' else 'WHO'} 기준으로 변경")


def list_notifications() -> list[Notification]:
    """List the user's air quality notifications."""
    return list(_notifications())


@write
def create_notification(type: Literal["daily", "bad_air"] = "bad_air", location: Optional[str] = None, time: str = "07:30",
                        repeat: Repeat = "everyday") -> Receipt:
    """Add a notification: every time (daily) or only when the air is 나쁨 or worse (bad_air)."""
    return _w.add_notification("misemise", _notifications(), type, location, time, repeat)


@write
def update_notification(notification_id: str, time: Optional[str] = None, repeat: Optional[Repeat] = None,
                        enabled: Optional[bool] = None) -> Receipt:
    """Change a notification's time or repeat days, or turn it on or off."""
    return _w.change_notification(_notifications(), notification_id, time, repeat, enabled)


@write
def delete_notification(notification_id: str) -> Receipt:
    """Delete a notification."""
    return _w.drop_notification(_notifications(), notification_id)
