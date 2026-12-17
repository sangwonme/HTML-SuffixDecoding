"""Shared places, simulated weather, sun and moon for the weather apps, so that all of them agree with each other."""
from __future__ import annotations

import math
from datetime import date as Date, datetime, timedelta
from typing import Literal, NamedTuple, Optional, Tuple, TypedDict

from ._core import NOW, TODAY, Place, Receipt, new_id, receipt, rng, state

Condition = Literal["맑음", "구름많음", "흐림", "비", "눈"]
Repeat = Literal["everyday", "weekdays", "weekends"]


class SunMoon(TypedDict):
    place: str
    date: str
    sunrise: str
    sunset: str
    moonrise: Optional[str]  # None: the moon does not rise on this date
    moonset: Optional[str]
    moon_phase: str
    moon_illumination: int  # percent
    lunar_day: int


class Hour(NamedTuple):
    temp: int
    rain: int  # chance, percent
    mm: float
    humidity: int
    condition: str


# id, name, other names, weather region, address, lat, lng. The first 12 are the default choices.
_LOCATIONS = [
    ("seoul", "서울", "Seoul", "서울", "서울특별시", 37.5665, 126.9780),
    ("mapo", "마포구", "마포 신촌 홍대 Mapo Sinchon Hongdae", "서울", "서울 마포구", 37.5559, 126.9368),
    ("gangnam", "강남구", "강남 코엑스 Gangnam COEX", "서울", "서울 강남구", 37.4979, 127.0276),
    ("incheon", "인천", "Incheon", "인천", "인천광역시", 37.4563, 126.7052),
    ("suwon", "수원", "Suwon", "수원", "경기 수원시", 37.2636, 127.0286),
    ("chuncheon", "춘천", "Chuncheon", "춘천", "강원 춘천시", 37.8813, 127.7298),
    ("gangneung", "강릉", "Gangneung", "강릉", "강원 강릉시", 37.7519, 128.8761),
    ("daejeon", "대전", "Daejeon", "대전", "대전광역시", 36.3504, 127.3845),
    ("daegu", "대구", "Daegu", "대구", "대구광역시", 35.8714, 128.6014),
    ("gwangju", "광주", "Gwangju", "광주", "광주광역시", 35.1595, 126.8526),
    ("busan", "부산", "Busan", "부산", "부산광역시", 35.1796, 129.0756),
    ("jeju", "제주", "Jeju", "제주", "제주특별자치도 제주시", 33.4996, 126.5312),
    ("jongno", "종로구", "종로 광화문 Jongno Gwanghwamun", "서울", "서울 종로구", 37.5730, 126.9794),
    ("yeongdeungpo", "영등포구", "영등포 여의도 Yeongdeungpo Yeouido", "서울", "서울 영등포구", 37.5264, 126.8962),
    ("songpa", "송파구", "송파 잠실 Songpa Jamsil", "서울", "서울 송파구", 37.5145, 127.1059),
    ("sejong", "세종", "Sejong", "대전", "세종특별자치시", 36.4800, 127.2890),
    ("cheongju", "청주", "Cheongju", "청주", "충북 청주시", 36.6424, 127.4890),
    ("jeonju", "전주", "Jeonju", "전주", "전북 전주시", 35.8242, 127.1480),
    ("gunsan", "군산", "Gunsan", "군산", "전북 군산시", 35.9677, 126.7366),
    ("mokpo", "목포", "Mokpo", "목포", "전남 목포시", 34.8118, 126.3922),
    ("yeosu", "여수", "Yeosu", "여수", "전남 여수시", 34.7604, 127.6622),
    ("ulsan", "울산", "Ulsan", "울산", "울산광역시", 35.5384, 129.3114),
    ("pohang", "포항", "Pohang", "포항", "경북 포항시", 36.0190, 129.3435),
    ("sokcho", "속초", "Sokcho", "속초", "강원 속초시", 38.2070, 128.5918),
    ("seogwipo", "서귀포", "Seogwipo", "제주", "제주특별자치도 서귀포시", 33.2541, 126.5601),
]
_WARMER = {"춘천": -3, "강릉": 2, "속초": 1, "대구": 2, "광주": 2, "군산": 1, "전주": 1, "목포": 4, "여수": 4, "울산": 4,
           "포항": 3, "부산": 5, "제주": 7}  # degrees C relative to 서울 in winter; in summer the regions are equally hot
_SAME_AS = {"인천": "서울", "수원": "서울"}  # neighbors share 서울's weather and dust
_SEA = {"인천": 0.2, "태안": 0.2, "군산": 0.2, "목포": 0.2, "여수": 0.22, "부산": 0.22, "울산": 0.28, "포항": 0.28,
        "강릉": 0.3, "속초": 0.3, "제주": 0.3}  # coastal regions: wave height in m per m/s of wind
# low, high, rain chance, wettest hour. Other apps' scenarios rely on rain in 서울 on this Saturday.
_FIXED = {(r, d): v for r in ("서울", "인천", "수원")
          for d, v in (("2026-12-16", (-2, 6, 10, 14)), ("2026-12-19", (4, 9, 80, 14)))}
_NEW_MOON = datetime(2000, 1, 7, 3, 14)  # KST
MOON_TRANSIT = datetime(2000, 1, 7, 12, 51)  # the moon's highest point that day
LUNAR_DAY, _LUNAR_MONTH = 24.8412, 29.530589  # hours, days


def matches(query: str, *texts: str) -> bool:
    """True if every word of the query appears in the texts (Korean or English)."""
    text = " ".join(texts).lower()
    return all(w in text for w in query.lower().split())


def find_row(rows: list, item_id: str) -> dict:
    for row in rows:
        if row["id"] == item_id:
            return row
    raise ValueError(f"unknown id: {item_id}")


def check_time(time: str) -> str:
    return datetime.strptime(time, "%H:%M").strftime("%H:%M")


def dates(start_date: str, days: int, most: int) -> list[str]:
    if not 1 <= days <= most:
        raise ValueError(f"days must be 1-{most}")
    return [(Date.fromisoformat(start_date) + timedelta(days=i)).isoformat() for i in range(days)]


def weekday(date: str) -> str:
    return "월화수목금토일"[Date.fromisoformat(date).weekday()]


def hours(start_time: str, end_time: str) -> range:
    start, end = int(start_time.split(":")[0]), int(end_time.split(":")[0])
    if not 0 <= start <= end <= 24:
        raise ValueError(f"bad time range: {start_time}-{end_time}")
    return range(start, min(end, 23) + 1)


# --- locations, saved locations and notifications (nalssi and misemise) ---

def find_locations(query: str, limit: int = 12) -> list[Place]:
    return [{"id": i, "name": n, "category": "지역", "address": a, "lat": la, "lng": ln}
            for i, n, more, _, a, la, ln in _LOCATIONS if matches(query, n, more, a)][:limit]


def resolve(location: str) -> tuple:
    """_LOCATIONS row for an id, a Korean/English name or an address; the most specific match wins."""
    q = location.lower()
    hits = [r for r in _LOCATIONS if r[0] == q] or [
        r for r in _LOCATIONS if r[0] in q or r[1] in q or any(w in q for w in r[2].lower().split())]
    if not hits:
        raise ValueError(f"unknown location: {location}")
    return hits[-1]


def main_location(app: str) -> dict:
    return state(f"{app}.main", {"id": "seoul"})


def locate(app: str, location: Optional[str]) -> Tuple[str, str, str]:
    """(id, name, weather region) of a location, or of the app's main location if it is None."""
    row = resolve(main_location(app)["id"] if location is None else location)
    return row[0], row[1], row[3]


def saved_ids(app: str) -> list[str]:
    return state(f"{app}.saved", ["seoul", "gangnam", "busan"])


def save_place(app: str, location: str, saved: bool) -> Receipt:
    lid, name, _ = locate(app, location)
    ids = saved_ids(app)
    if saved and lid not in ids:
        ids.append(lid)
    if not saved:
        if lid not in ids or lid == main_location(app)["id"]:
            raise ValueError(f"{name} is not saved, or it is the main location")
        ids.remove(lid)
    return receipt("saved", f"{name} {'관심 지역에 추가' if saved else '관심 지역에서 삭제'}", id=lid)


def set_main(app: str, location: str) -> Receipt:
    receipt_ = save_place(app, location, True)
    main_location(app)["id"] = receipt_["id"]
    return receipt("main", f"대표 지역을 {resolve(receipt_['id'])[1]}(으)로 변경", id=receipt_["id"])


def add_notification(app: str, rows: list, kind: str, location: Optional[str], time: str, repeat: str) -> Receipt:
    lid, name, _ = locate(app, location)
    new = {"type": kind, "location_id": lid, "location": name, "time": check_time(time), "repeat": repeat}
    if any(new.items() <= r.items() for r in rows):
        raise ValueError("this notification already exists")
    nid = new_id("notification")
    rows.append({"id": nid, **new, "enabled": True})
    return receipt("notification", f"{name} {new['time']} 알림 추가", id=nid)


def change_notification(rows: list, item_id: str, time: Optional[str], repeat: Optional[str], enabled: Optional[bool]) -> Receipt:
    r = find_row(rows, item_id)
    r.update(time=check_time(time) if time else r["time"], repeat=repeat or r["repeat"],
             enabled=r["enabled"] if enabled is None else enabled)
    return receipt("notification", f"{r['location']} {r['time']} 알림 {'켜짐' if r['enabled'] else '꺼짐'}", id=item_id)


def drop_notification(rows: list, item_id: str) -> Receipt:
    r = find_row(rows, item_id)
    rows.remove(r)
    return receipt("notification", f"{r['location']} {r['time']} 알림 삭제", id=item_id)


# --- weather ---

def area(region: str) -> str:
    return _SAME_AS.get(region, region)


def day(region: str, date: str) -> Tuple[int, int, int, int]:
    """(low, high, rain chance %, wettest hour) of a day."""
    doy = Date.fromisoformat(date).timetuple().tm_yday
    if (region, date) in _FIXED:
        return _FIXED[region, date]
    r, half = rng("weather", area(region), date), _WARMER.get(region, 0) / 2
    mean = 12.5 + half - (14 - half) * math.cos((doy - 20) / 365 * 2 * math.pi) + r.uniform(-2, 2)
    rain = r.choice([0, 0, 10, 10, 20, 30, 40, 60, 70, 80])
    return round(mean - r.uniform(3, 5)), round(mean + r.uniform(3, 5)), rain, r.randint(9, 18)


def condition(rain_chance: int, temp: float) -> Condition:
    if rain_chance >= 60:
        return "비" if temp > 0 else "눈"
    return "흐림" if rain_chance >= 30 else "구름많음" if rain_chance >= 20 else "맑음"


def hour(region: str, date: str, h: int) -> Hour:
    """Weather at an hour; the day's extremes match day()."""
    low, high, most_rain, wettest = day(region, date)
    wave = math.cos((h - 15) / 12 * math.pi)  # 1 at 15:00, -1 at 03:00
    rain = round(most_rain * (1 - 0.04 * abs(h - wettest)) / 10) * 10
    mm = round((rain - 50) / 20 * rng("mm", area(region), date, h).uniform(0.5, 1.5), 1) if rain >= 60 else 0.0
    humidity = round(rng("humidity", area(region), date).randint(35, 55) + rain * 0.4 - 8 * wave)
    return Hour(round((low + high) / 2 + (high - low) / 2 * wave), rain, mm, min(humidity, 98), condition(rain, (low + high) / 2))


def day_mm(region: str, date: str) -> float:
    return round(sum(hour(region, date, h).mm for h in range(24)), 1)


def wind(region: str, date: str, h: int, exposure: float = 1.0) -> Tuple[float, int]:
    """(speed in m/s, direction 0-7 clockwise from north); open places have a higher exposure."""
    r = rng("wind", area(region), date)
    base, direction = r.uniform(1.5, 5), r.randrange(8)
    storm = 6 if rng("storm", area(region), date).random() < 0.12 else 0
    return (base * exposure + storm) * (1 + 0.4 * math.cos((h - 15) / 12 * math.pi)), direction


def feels_like(temp: float, wind_ms: float) -> int:
    """Wind chill (the Korean weather agency's winter formula) up to 10 degrees C, else the temperature."""
    v = (wind_ms * 3.6) ** 0.16
    return round(min(temp, 13.12 + 0.6215 * temp - 11.37 * v + 0.3965 * v * temp)) if temp <= 10 and wind_ms >= 1.3 else round(temp)


def wave_height(region: str, date: str, h: int = 15) -> float:
    """Wave height in m at a coastal region; 15:00 is the day's highest."""
    return round(0.2 + _SEA[region] * wind(region, date, h)[0], 1)


def water_temp(region: str, date: str) -> float:
    season = math.cos((Date.fromisoformat(date).timetuple().tm_yday - 50) / 365 * 2 * math.pi)  # coldest in late February
    return round(14 - 9 * season + 0.6 * _WARMER.get(region, 0) + rng("sea", region, date).uniform(-0.5, 0.5), 1)


def alerts(regions: list[str], sea_only: bool = False) -> list[dict]:
    """Official alerts for today and the next two days, derived from the simulated weather."""
    out = []
    for date in dates(TODAY, 3, 3):
        for region in regions:
            low, _, _, _ = day(region, date)
            snow = day_mm(region, date) if hour(region, date, 12).condition == "눈" else 0
            kinds = [("wind", wind(region, date, 15)[0] * 1.5, 20, 26), ("cold", -low, 12, 15), ("snow", snow, 5, 20),
                     ("dry", -min(hour(region, date, h).humidity for h in (14, 15, 16)), -28, -22)]
            if region in _SEA:
                kinds.append(("waves", wave_height(region, date), 3, 5))
            for kind, value, advisory, warning in kinds:
                if value >= advisory and (kind == "waves" or not sea_only):
                    out.append({"id": f"{kind}-{region}-{date}", "kind": kind, "region": region, "severe": value >= warning,
                                "starts_at": f"{date}T06:00", "ends_at": f"{date}T21:00", "active": f"{date}T06:00" <= NOW})
    return out


# --- sun and moon ---

def _clock(h: float) -> str:
    m = round(h * 60) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def moon_age(date: str) -> float:
    """Days since the last new moon at the end of the date; int() + 1 is the day of the lunar month."""
    return ((datetime.fromisoformat(date) - _NEW_MOON) / timedelta(days=1) + 1) % _LUNAR_MONTH


def sun_moon(place: str, lat: float, lng: float, date: str) -> SunMoon:
    """Sun times within a few minutes; moon times are rougher.

    ponytail: the moon is treated as if it were above the equator, so moonrise can be an hour off; use an ephemeris if that matters.
    """
    doy, start = Date.fromisoformat(date).timetuple().tm_yday, datetime.fromisoformat(date)
    b = 2 * math.pi * (doy - 81) / 364
    noon = 12 + (135 - lng) / 15 - (9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)) / 60
    decl, la = math.radians(-23.44 * math.cos(2 * math.pi * (doy + 10) / 365)), math.radians(lat)
    half = math.degrees(math.acos((math.sin(math.radians(-0.833)) - math.sin(la) * math.sin(decl)) / (math.cos(la) * math.cos(decl)))) / 15
    transit = ((MOON_TRANSIT - start) / timedelta(hours=1)) % LUNAR_DAY
    rise, set_ = ((transit + d * LUNAR_DAY / 4) % LUNAR_DAY for d in (-1, 1))
    age = moon_age(date)
    names = [(1, "삭"), (6.5, "초승달"), (9, "상현달"), (13.5, "차오르는 달"), (16.5, "보름달"), (21, "기우는 달"), (23.5, "하현달"), (28.5, "그믐달"), (30, "삭")]
    return {"place": place, "date": date, "sunrise": _clock(noon - half), "sunset": _clock(noon + half),
            "moonrise": _clock(rise) if rise < 24 else None, "moonset": _clock(set_) if set_ < 24 else None,
            "moon_phase": next(n for top, n in names if age < top),
            "moon_illumination": round(50 - 50 * math.cos(2 * math.pi * age / _LUNAR_MONTH)), "lunar_day": int(age) + 1}


def uv_index(lat: float, region: str, date: str) -> int:
    """The day's highest UV index, from the sun's noon height and the clouds."""
    decl = -23.44 * math.cos(2 * math.pi * (Date.fromisoformat(date).timetuple().tm_yday + 10) / 365)
    return round(12 * math.sin(math.radians(90 - lat + decl)) ** 2.4 * (1 - 0.007 * day(region, date)[2]))
