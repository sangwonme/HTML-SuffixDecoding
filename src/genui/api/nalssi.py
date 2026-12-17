"""날씨날씨: forecasts, weather alerts, living indices, saved locations and notifications."""
from __future__ import annotations

from datetime import date as Date, timedelta
from typing import Literal, Optional, TypedDict

from . import _weather as _w
from ._core import NOW, TODAY, Place, Receipt, state, write
from ._weather import Condition, Repeat, SunMoon


class CurrentWeather(TypedDict):
    location: str
    observed_at: str
    condition: Condition
    temp_c: int
    feels_like_c: int
    warmer_than_yesterday_c: int  # negative: colder than yesterday at this hour
    high_c: int
    low_c: int
    humidity: int     # percent
    wind_ms: float    # m/s
    wind_direction: str
    rain_chance: int  # percent


class DailyForecast(TypedDict):
    location: str
    date: str
    weekday: str
    condition: Condition
    high_c: int
    low_c: int
    rain_chance: int  # percent
    precipitation_mm: float


class HourlyForecast(TypedDict):
    location: str
    date: str
    time: str
    condition: Condition
    temp_c: int
    rain_chance: int  # percent
    precipitation_mm: float


class WeatherAlert(TypedDict):
    id: str
    title: str  # e.g. 강풍주의보
    region: str
    starts_at: str
    ends_at: str
    status: Literal["발효중", "예정"]
    advice: str


class LivingIndex(TypedDict):
    name: str
    level: Literal["좋음", "보통", "주의"]
    value: str
    advice: str


class WeatherMap(TypedDict):
    layer: str
    time: str
    image_url: str
    legend: str


class SavedLocation(TypedDict):
    id: str
    name: str
    is_main: bool
    condition: Condition
    temp_c: int
    high_c: int
    low_c: int
    rain_chance: int  # percent


class Notification(TypedDict):
    id: str
    type: Literal["daily", "rain", "cold", "alert"]
    location_id: str
    location: str
    time: str
    repeat: Repeat
    enabled: bool


_HOUR = int(NOW[11:13])
_WINDS = ("북풍", "북동풍", "동풍", "남동풍", "남풍", "남서풍", "서풍", "북서풍")
_ALERTS = {"wind": ("강풍", "간판과 화분을 고정하고 공사장 주변을 피하세요."), "cold": ("한파", "수도관 동파에 주의하고 보온에 신경 쓰세요."),
           "snow": ("대설", "대중교통을 이용하고 빙판길을 조심하세요."), "dry": ("건조", "산불과 화재에 주의하세요."),
           "waves": ("풍랑", "해안가와 방파제 출입을 삼가세요.")}
_CLOTHES = [(4, "패딩, 두꺼운 코트, 목도리"), (8, "코트, 가죽 재킷, 기모 옷"), (11, "트렌치코트, 점퍼, 니트"), (16, "재킷, 카디건, 청바지"),
            (19, "얇은 니트, 맨투맨"), (22, "얇은 카디건, 긴팔 티"), (27, "반팔, 얇은 셔츠"), (99, "민소매, 반바지, 린넨 옷")]


def _notifications() -> list[Notification]:
    return state("nalssi.notifications", [
        {"id": "nn1", "type": "daily", "location_id": "seoul", "location": "서울", "time": "07:00", "repeat": "everyday", "enabled": True},
        {"id": "nn2", "type": "alert", "location_id": "seoul", "location": "서울", "time": "08:00", "repeat": "everyday", "enabled": False}])


def search_locations(query: str = "", limit: int = 12) -> list[Place]:
    """Search cities and districts with a forecast by Korean or English name (empty query: the main ones)."""
    return _w.find_locations(query, limit)


def get_current_weather(location: Optional[str] = None) -> CurrentWeather:
    """Get the weather right now; location is a name or an id (default: the main location)."""
    _, name, region = _w.locate("nalssi", location)
    now, (low, high, _, _), (wind, direction) = _w.hour(region, TODAY, _HOUR), _w.day(region, TODAY), _w.wind(region, TODAY, _HOUR)
    yesterday = (Date.fromisoformat(TODAY) - timedelta(days=1)).isoformat()
    return {"location": name, "observed_at": NOW, "condition": now.condition, "temp_c": now.temp,
            "feels_like_c": _w.feels_like(now.temp, wind), "warmer_than_yesterday_c": now.temp - _w.hour(region, yesterday, _HOUR).temp,
            "high_c": high, "low_c": low, "humidity": now.humidity, "wind_ms": round(wind, 1), "wind_direction": _WINDS[direction],
            "rain_chance": now.rain}


def list_daily_forecast(location: Optional[str] = None, start_date: str = TODAY, days: int = 7) -> list[DailyForecast]:
    """List the daily forecast for 1-10 days from start_date; location is a name or an id (default: the main location)."""
    _, name, region = _w.locate("nalssi", location)
    out = []
    for d in _w.dates(start_date, days, 10):
        low, high, rain, _ = _w.day(region, d)
        out.append({"location": name, "date": d, "weekday": _w.weekday(d), "condition": _w.condition(rain, (low + high) / 2),
                    "high_c": high, "low_c": low, "rain_chance": rain, "precipitation_mm": _w.day_mm(region, d)})
    return out


def list_hourly_forecast(location: Optional[str] = None, date: str = TODAY, start_time: str = "06:00",
                         end_time: str = "21:00") -> list[HourlyForecast]:
    """List the hourly forecast of one day between two times; location is a name or an id (default: the main location)."""
    _, name, region = _w.locate("nalssi", location)
    rows = [(h, _w.hour(region, date, h)) for h in _w.hours(start_time, end_time)]
    return [{"location": name, "date": date, "time": f"{h:02d}:00", "condition": w.condition, "temp_c": w.temp,
             "rain_chance": w.rain, "precipitation_mm": w.mm} for h, w in rows]


def list_weather_alerts(location: Optional[str] = None) -> list[WeatherAlert]:
    """List official weather alerts from today to the day after tomorrow, for one location or the whole country (default)."""
    regions = [_w.resolve(location)[3]] if location else list(dict.fromkeys(r[3] for r in _w._LOCATIONS))
    return [{"id": a["id"], "title": _ALERTS[a["kind"]][0] + ("경보" if a["severe"] else "주의보"), "region": a["region"],
             "starts_at": a["starts_at"], "ends_at": a["ends_at"], "status": "발효중" if a["active"] else "예정",
             "advice": _ALERTS[a["kind"]][1]} for a in _w.alerts(regions)][:12]


def list_living_indices(location: Optional[str] = None, date: str = TODAY) -> list[LivingIndex]:
    """List the day's living indices: clothes, umbrella, laundry, car wash, outdoor exercise, cold risk and UV."""
    lid, _, region = _w.locate("nalssi", location)
    low, high, rain, _ = _w.day(region, date)
    noon, uv = _w.hour(region, date, 14), _w.uv_index(_w.resolve(lid)[5], region, date)
    feels = _w.feels_like(noon.temp, _w.wind(region, date, 14)[0])
    soon = max(_w.day(region, d)[2] for d in _w.dates(date, 3, 3))

    def row(name: str, value: str, risk: int, advice: tuple) -> LivingIndex:  # risk 0-2
        return {"name": name, "level": ("좋음", "보통", "주의")[risk], "value": value, "advice": advice[risk]}

    return [
        {"name": "옷차림", "level": "좋음" if low >= 10 else "보통" if low >= 0 else "주의", "value": f"최저 {low}°C, 최고 {high}°C",
         "advice": next(c for top, c in _CLOTHES if (low + high) / 2 <= top)},
        row("우산", f"강수확률 {rain}%", (rain >= 30) + (rain >= 60), ("우산이 필요 없어요.", "작은 우산을 챙기면 좋아요.", "우산을 꼭 챙기세요.")),
        row("빨래", f"습도 {noon.humidity}%", 2 if rain >= 60 else int(noon.humidity > 55 or high < 5), ("야외에서도 잘 말라요.", "마르는 데 오래 걸려요.", "실내 건조가 좋아요.")),
        row("세차", f"3일 내 최고 강수확률 {soon}%", (soon >= 30) + (soon >= 60), ("세차하기 좋은 날이에요.", "하루 이틀 더 지켜보세요.", "곧 비나 눈이 와요. 미루세요.")),
        row("야외 운동", f"오후 체감 {feels}°C", 2 if rain >= 60 or not -5 <= feels <= 32 else int(not 5 <= feels <= 27), ("운동하기 좋아요.", "준비 운동을 충분히 하세요.", "실내 운동을 추천해요.")),
        row("감기", f"일교차 {high - low}°C", (high - low >= 8) + (low < 0), ("위험이 낮아요.", "겉옷을 챙기세요.", "보온과 수분 섭취에 신경 쓰세요.")),
        row("자외선", f"최고 {uv}", (uv >= 3) + (uv >= 6), ("차단제 없이도 괜찮아요.", "차단제를 바르세요.", "한낮 외출을 줄이세요."))]


def get_sun_moon_times(location: Optional[str] = None, date: str = TODAY) -> SunMoon:
    """Get sunrise, sunset, moonrise, moonset and the moon phase of a date."""
    _, name, _, _, _, lat, lng = _w.resolve(_w.locate("nalssi", location)[0])
    return _w.sun_moon(name, lat, lng, date)


def get_weather_map(layer: Literal["radar", "satellite"] = "radar", time: str = NOW[11:]) -> WeatherMap:
    """Get today's rain radar or cloud satellite image of Korea at a time."""
    t = _w.check_time(time)
    return {"layer": layer, "time": t, "image_url": f"/img/nalssi/{layer}-{t.replace(':', '')}.jpg",
            "legend": "시간당 강수량: 하늘 1mm 미만, 파랑 1-5mm, 노랑 5-20mm, 빨강 20mm 이상" if layer == "radar" else "흰색이 짙을수록 두꺼운 구름"}


def list_saved_locations() -> list[SavedLocation]:
    """List the user's saved locations with their weather now; is_main marks the default one."""
    out = []
    for i in _w.saved_ids("nalssi"):
        w = get_current_weather(i)
        out.append({"id": i, "name": w["location"], "is_main": i == _w.main_location("nalssi")["id"], "condition": w["condition"],
                    "temp_c": w["temp_c"], "high_c": w["high_c"], "low_c": w["low_c"], "rain_chance": w["rain_chance"]})
    return out


@write
def save_location(location: str, saved: bool = True) -> Receipt:
    """Save a location, or remove it from the saved list with saved=False."""
    return _w.save_place("nalssi", location, saved)


@write
def set_main_location(location: str) -> Receipt:
    """Make a location the main one, used whenever no location is given."""
    return _w.set_main("nalssi", location)


def list_notifications() -> list[Notification]:
    """List the user's weather notifications."""
    return list(_notifications())


@write
def create_notification(type: Literal["daily", "rain", "cold", "alert"], location: Optional[str] = None, time: str = "07:00",
                        repeat: Repeat = "everyday") -> Receipt:
    """Add a notification: daily forecast, or only when rain/snow, a sudden temperature drop or an official alert is expected."""
    return _w.add_notification("nalssi", _notifications(), type, location, time, repeat)


@write
def update_notification(notification_id: str, time: Optional[str] = None, repeat: Optional[Repeat] = None,
                        enabled: Optional[bool] = None) -> Receipt:
    """Change a notification's time or repeat days, or turn it on or off."""
    return _w.change_notification(_notifications(), notification_id, time, repeat, enabled)


@write
def delete_notification(notification_id: str) -> Receipt:
    """Delete a notification."""
    return _w.drop_notification(_notifications(), notification_id)
