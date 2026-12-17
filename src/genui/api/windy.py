"""Windy.com: wind, weather and wave forecasts for outdoor spots, model comparison, webcams, saved spots and wind alerts."""
from __future__ import annotations

import math
from typing import Literal, Optional, TypedDict

from . import _weather as _w
from ._core import NOW, TODAY, Place, Receipt, new_id, receipt, rng, state, write

Model = Literal["ecmwf", "gfs", "icon"]
Sky = Literal["Sunny", "Partly cloudy", "Cloudy", "Rain", "Snow"]


class WindForecast(TypedDict):
    spot_id: str
    spot: str
    date: str
    time: str
    wind_ms: float  # m/s
    gust_ms: float  # m/s
    direction: str  # where the wind comes from
    beaufort: int   # 0 calm ... 12 hurricane
    description: str
    temp_c: int
    rain_chance: int  # percent


class CurrentConditions(WindForecast):
    condition: Sky
    feels_like_c: int
    humidity: int  # percent
    pressure_hpa: int


class DailyForecast(TypedDict):
    spot_id: str
    spot: str
    date: str
    weekday: str
    condition: Sky
    high_c: int
    low_c: int
    max_wind_ms: float  # 06:00-21:00
    max_gust_ms: float
    direction: str
    rain_chance: int  # percent
    precipitation_mm: float


class ModelForecast(TypedDict):
    model: Model
    resolution_km: int
    date: str
    average_wind_ms: float  # 06:00-21:00
    max_wind_ms: float
    max_gust_ms: float
    precipitation_mm: float


class WaveForecast(TypedDict):
    spot_id: str
    spot: str
    date: str
    time: str
    wave_height_m: float
    wave_period_s: float
    direction: str
    water_temp_c: float


class Webcam(TypedDict):
    id: str
    title: str
    distance_km: float
    updated_at: str
    image_url: str


class WeatherMap(TypedDict):
    layer: str
    spot: str
    date: str
    time: str
    value_at_spot: str
    image_url: str
    legend: str


class WeatherWarning(TypedDict):
    id: str
    title: str
    level: Literal["Advisory", "Warning"]
    starts_at: str
    ends_at: str
    is_active: bool


class SavedSpot(TypedDict):
    id: str
    name: str
    address: str
    wind_ms: float  # now
    direction: str
    temp_c: int


class WindAlert(TypedDict):
    id: str
    spot_id: str
    spot: str
    condition: Literal["above", "below"]
    wind_ms: float
    enabled: bool
    next_match: Optional[str]  # first matching hour (06:00-21:00) within 7 days


# id, name, English name, category, address, lat, lng, weather region, how windy the spot is
_SPOTS = [
    ("wd1", "망원한강공원", "Mangwon Han River Hangang Park Seoul", "한강공원", "서울 마포구 마포나루길 467", 37.5553, 126.8946, "서울", 1.0),
    ("wd2", "여의도한강공원", "Yeouido Han River Hangang Park Seoul", "한강공원", "서울 영등포구 여의동로 330", 37.5284, 126.9326, "서울", 1.1),
    ("wd3", "반포한강공원", "Banpo Han River Hangang Park Seoul", "한강공원", "서울 서초구 신반포로11길 40", 37.5098, 126.9947, "서울", 0.9),
    ("wd4", "뚝섬한강공원", "Ttukseom Han River Hangang Park Seoul", "한강공원", "서울 광진구 강변북로 139", 37.5294, 127.0700, "서울", 1.0),
    ("wd5", "북한산", "Bukhansan Mountain Seoul", "산", "서울 은평구 대서문길 375", 37.6584, 126.9779, "서울", 1.6),
    ("wd6", "을왕리해수욕장", "Eurwangni Beach Incheon", "해변", "인천 중구 용유서로302번길 16", 37.4477, 126.3725, "인천", 1.7),
    ("wd7", "경포해변", "Gyeongpo Beach Gangneung", "해변", "강원 강릉시 창해로 514", 37.8055, 128.9080, "강릉", 1.6),
    ("wd8", "엑스포시민광장", "Expo Plaza Daejeon", "공원", "대전 서구 둔산대로 169", 36.3674, 127.3880, "대전", 0.9),
    ("wd9", "광안리해수욕장", "Gwangalli Beach Busan", "해변", "부산 수영구 광안해변로 219", 35.1532, 129.1187, "부산", 1.5),
    ("wd10", "협재해수욕장", "Hyeopjae Beach Jeju", "해변", "제주 제주시 한림읍 한림로 329-10", 33.3940, 126.2397, "제주", 2.0),
    ("wd11", "잠실한강공원", "Jamsil Han River Hangang Park Seoul", "한강공원", "서울 송파구 한가람로 65", 37.5178, 127.0820, "서울", 1.0),
    ("wd12", "속초해수욕장", "Sokcho Beach surfing", "해변", "강원 속초시 해오름로 186", 38.1907, 128.6035, "속초", 1.6),
    ("wd13", "송정해수욕장", "Songjeong Beach Busan surfing", "해변", "부산 해운대구 송정해변로 62", 35.1786, 129.1997, "부산", 1.5),
    ("wd14", "중문색달해수욕장", "Jungmun Saekdal Beach Jeju Seogwipo surfing", "해변", "제주 서귀포시 중문관광로 72번길 29-51", 33.2450, 126.4115, "제주", 1.7),
]
# Beaufort scale: upper limit in m/s of each force
_BEAUFORT = [(0.3, "Calm"), (1.6, "Light air"), (3.4, "Light breeze"), (5.5, "Gentle breeze"), (8.0, "Moderate breeze"),
             (10.8, "Fresh breeze"), (13.9, "Strong breeze"), (17.2, "Near gale"), (20.8, "Gale"), (24.5, "Strong gale"),
             (28.5, "Storm"), (32.7, "Violent storm"), (math.inf, "Hurricane")]
_COMPASS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
_SKY = {"맑음": "Sunny", "구름많음": "Partly cloudy", "흐림": "Cloudy", "비": "Rain", "눈": "Snow"}
_MODELS = {"ecmwf": 9, "gfs": 22, "icon": 13}  # resolution in km
_WARNINGS = {"wind": "Strong wind", "cold": "Extreme cold", "snow": "Heavy snow", "dry": "Dry air and fire risk", "waves": "High seas"}
_LEGENDS = {"wind": "Blue 0-5, green 5-10, yellow 10-15, red over 15 m/s", "rain": "Light blue under 1, blue 1-5, yellow 5-20, red over 20 mm/h",
            "temperature": "Purple below -10, blue -10-0, green 0-15, orange 15-30, red over 30 °C", "clouds": "White is fully cloudy",
            "waves": "Blue under 1, green 1-2, yellow 2-4, red over 4 m"}


def _spot(spot_id: str) -> tuple:
    for s in _SPOTS:
        if s[0] == spot_id:
            return s
    raise ValueError(f"unknown spot_id: {spot_id}")


def _model_factor(model: str, region: str, date: str, what: str) -> float:
    return 1.0 if model == "ecmwf" else rng(model, what, region, date).uniform(0.8, 1.2)


def _wave(region: str, date: str, h: int) -> float:
    if region not in _w._SEA:
        raise ValueError("waves are available only for beaches")
    return _w.wave_height(region, date, h)


def _alerts() -> list[WindAlert]:
    return state("windy.alerts", [{"id": "wa1", "spot_id": "wd2", "condition": "above", "wind_ms": 8.0, "enabled": True}])


def _alert(a: dict) -> WindAlert:
    hits = (f"{f['date']}T{f['time']}" for d in _w.dates(TODAY, 7, 7) for f in list_wind_forecast(a["spot_id"], d)
            if f"{d}T{f['time']}" >= NOW and (f["wind_ms"] > a["wind_ms"] if a["condition"] == "above" else f["wind_ms"] < a["wind_ms"]))
    return {**a, "spot": _spot(a["spot_id"])[1], "next_match": next(hits, None) if a["enabled"] else None}


def search_spots(query: str = "", limit: int = 12) -> list[Place]:
    """Search outdoor spots (river parks, beaches, mountains) by Korean or English name or city (empty query: the main ones)."""
    return [{"id": i, "name": n, "category": c, "address": a, "lat": la, "lng": ln}
            for i, n, en, c, a, la, ln, _, _ in _SPOTS if _w.matches(query, n, en, c, a)][:limit]


def get_current_conditions(spot_id: str) -> CurrentConditions:
    """Get wind, sky, temperature, humidity and air pressure at a spot right now."""
    wind = list_wind_forecast(spot_id, TODAY, NOW[11:], NOW[11:])[0]
    w = _w.hour(_spot(spot_id)[7], TODAY, int(NOW[11:13]))
    return {**wind, "condition": _SKY[w.condition], "feels_like_c": _w.feels_like(w.temp, wind["wind_ms"]), "humidity": w.humidity,
            "pressure_hpa": 1027 - w.rain // 5}


def list_wind_forecast(spot_id: str, date: str = TODAY, start_time: str = "06:00",
                       end_time: str = "21:00", model: Model = "ecmwf") -> list[WindForecast]:
    """List hourly wind speed, gusts and direction at a spot between two times of a day."""
    _, name, _, _, _, _, _, region, windy = _spot(spot_id)
    factor, out = _model_factor(model, region, date, "wind"), []
    for h in _w.hours(start_time, end_time):
        hr = rng("wind", spot_id, date, h)
        speed, direction = _w.wind(region, date, h, windy)
        wind = round(speed * factor * hr.uniform(0.9, 1.1), 1)
        force = next(i for i, (top, _) in enumerate(_BEAUFORT) if wind < top)
        w = _w.hour(region, date, h)
        out.append({"spot_id": spot_id, "spot": name, "date": date, "time": f"{h:02d}:00", "wind_ms": wind,
                    "gust_ms": round(wind * hr.uniform(1.3, 1.7), 1), "direction": _COMPASS[(direction + hr.randrange(2)) % 8],
                    "beaufort": force, "description": _BEAUFORT[force][1], "temp_c": w.temp, "rain_chance": w.rain})
    return out


def list_daily_forecast(spot_id: str, start_date: str = TODAY, days: int = 7) -> list[DailyForecast]:
    """List the daily weather and strongest wind at a spot for 1-10 days from start_date."""
    _, name, _, _, _, _, _, region, _ = _spot(spot_id)
    out = []
    for d in _w.dates(start_date, days, 10):
        low, high, rain, _ = _w.day(region, d)
        hourly = list_wind_forecast(spot_id, d)
        top = max(hourly, key=lambda f: f["wind_ms"])
        out.append({"spot_id": spot_id, "spot": name, "date": d, "weekday": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")["월화수목금토일".index(_w.weekday(d))],
                    "condition": _SKY[_w.condition(rain, (low + high) / 2)], "high_c": high, "low_c": low, "max_wind_ms": top["wind_ms"],
                    "max_gust_ms": max(f["gust_ms"] for f in hourly), "direction": top["direction"], "rain_chance": rain,
                    "precipitation_mm": _w.day_mm(region, d)})
    return out


def compare_models(spot_id: str, date: str = TODAY) -> list[ModelForecast]:
    """Compare what the ECMWF, GFS and ICON forecast models predict for a spot on a date."""
    region, out = _spot(spot_id)[7], []
    for model, km in _MODELS.items():
        hourly = list_wind_forecast(spot_id, date, model=model)
        winds = [f["wind_ms"] for f in hourly]
        out.append({"model": model, "resolution_km": km, "date": date, "average_wind_ms": round(sum(winds) / len(winds), 1),
                    "max_wind_ms": max(winds), "max_gust_ms": max(f["gust_ms"] for f in hourly),
                    "precipitation_mm": round(_w.day_mm(region, date) * _model_factor(model, region, date, "rain"), 1)})
    return out


def list_wave_forecast(spot_id: str, date: str = TODAY) -> list[WaveForecast]:
    """List wave height, period, direction and water temperature at a beach every 3 hours of a day."""
    _, name, _, _, _, _, _, region, _ = _spot(spot_id)
    out = []
    for h in range(6, 22, 3):
        height = _wave(region, date, h)
        out.append({"spot_id": spot_id, "spot": name, "date": date, "time": f"{h:02d}:00", "wave_height_m": height,
                    "wave_period_s": round(3 + 2.2 * height ** 0.7, 1), "direction": _COMPASS[_w.wind(region, date, h)[1]],
                    "water_temp_c": _w.water_temp(region, date)})
    return out


def list_webcams(spot_id: str) -> list[Webcam]:
    """List live webcams near a spot, nearest first."""
    _, name, _, kind, *_ = _spot(spot_id)
    r = rng("webcam", spot_id)
    views = {"해변": ("beach view", "pier", "coastal road"), "산": ("summit", "trail entrance")}.get(kind, ("riverside", "bridge view", "bike path"))
    return [{"id": f"{spot_id}-cam{n}", "title": f"{name} - {view}", "distance_km": round(n * r.uniform(0.2, 0.6), 1),
             "updated_at": f"{TODAY}T09:{60 - 5 * n}", "image_url": f"/img/windy/{spot_id}-cam{n}.jpg"} for n, view in enumerate(views, 1)]


def get_weather_map(spot_id: str, layer: Literal["wind", "rain", "temperature", "clouds", "waves"] = "wind", date: str = TODAY,
                    time: str = NOW[11:]) -> WeatherMap:
    """Get the map image of a weather layer around a spot at a date and time, with the value at the spot."""
    _, name, _, _, _, _, _, region, _ = _spot(spot_id)
    t = _w.check_time(time)
    h = int(t[:2])
    w = _w.hour(region, date, h)
    if layer == "wind":
        f = list_wind_forecast(spot_id, date, t, t)[0]
        value = f"{f['wind_ms']} m/s {f['direction']}"
    else:
        value = (f"{_wave(region, date, h)} m" if layer == "waves" else f"{w.mm} mm/h" if layer == "rain" else f"{w.temp} °C" if layer == "temperature"
                 else f"{ {'맑음': 10, '구름많음': 50, '흐림': 85}.get(w.condition, 100)}%")
    return {"layer": layer, "spot": name, "date": date, "time": t, "value_at_spot": value,
            "image_url": f"/img/windy/{layer}-{spot_id}-{date}-{t.replace(':', '')}.jpg", "legend": _LEGENDS[layer]}


def list_weather_warnings(spot_id: str) -> list[WeatherWarning]:
    """List official weather warnings for a spot's region from today to the day after tomorrow."""
    return [{"id": a["id"], "title": _WARNINGS[a["kind"]], "level": "Warning" if a["severe"] else "Advisory", "starts_at": a["starts_at"],
             "ends_at": a["ends_at"], "is_active": a["active"]} for a in _w.alerts([_spot(spot_id)[7]])]


def list_saved_spots() -> list[SavedSpot]:
    """List the user's favorite spots with the wind right now."""
    out = []
    for i in state("windy.saved", ["wd2", "wd7"]):
        now, s = get_current_conditions(i), _spot(i)
        out.append({"id": i, "name": s[1], "address": s[4], "wind_ms": now["wind_ms"], "direction": now["direction"], "temp_c": now["temp_c"]})
    return out


@write
def save_spot(spot_id: str, saved: bool = True) -> Receipt:
    """Add a spot to favorites, or remove it with saved=False."""
    name, ids = _spot(spot_id)[1], state("windy.saved", ["wd2", "wd7"])
    if saved and spot_id not in ids:
        ids.append(spot_id)
    if not saved:
        if spot_id not in ids:
            raise ValueError(f"{name} is not in favorites")
        ids.remove(spot_id)
    return receipt("saved", f"{name} {'added to' if saved else 'removed from'} favorites", id=spot_id)


def list_wind_alerts() -> list[WindAlert]:
    """List the user's wind alerts and when the forecast will next trigger each one."""
    return [_alert(a) for a in _alerts()]


@write
def create_wind_alert(spot_id: str, wind_ms: float, condition: Literal["above", "below"] = "above") -> Receipt:
    """Notify the user when the wind at a spot is forecast above or below a speed in m/s."""
    name = _spot(spot_id)[1]
    if not 0 < wind_ms <= 60:
        raise ValueError("wind_ms must be 0-60")
    aid = new_id("alert")
    _alerts().append({"id": aid, "spot_id": spot_id, "condition": condition, "wind_ms": wind_ms, "enabled": True})
    return receipt("alert", f"Alert when wind at {name} is {condition} {wind_ms} m/s", id=aid)


@write
def update_wind_alert(alert_id: str, wind_ms: Optional[float] = None, condition: Optional[Literal["above", "below"]] = None,
                      enabled: Optional[bool] = None) -> Receipt:
    """Change a wind alert's speed or condition, or turn it on or off."""
    a = _w.find_row(_alerts(), alert_id)
    if wind_ms is not None and not 0 < wind_ms <= 60:
        raise ValueError("wind_ms must be 0-60")
    a.update(wind_ms=a["wind_ms"] if wind_ms is None else wind_ms, condition=condition or a["condition"],
             enabled=a["enabled"] if enabled is None else enabled)
    return receipt("alert", f"{_spot(a['spot_id'])[1]}: {a['condition']} {a['wind_ms']} m/s, {'on' if a['enabled'] else 'off'}", id=alert_id)


@write
def delete_wind_alert(alert_id: str) -> Receipt:
    """Delete a wind alert."""
    a = _w.find_row(_alerts(), alert_id)
    _alerts().remove(a)
    return receipt("alert", f"Deleted the wind alert for {_spot(a['spot_id'])[1]}", id=alert_id)
