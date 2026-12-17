"""이번정거장: live subway arrivals, routes, station facilities, favorites and boarding or get-off alerts."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from . import _map as m
from ._core import NOW, USER, Receipt, new_id, receipt, rng, state, write

AlertKind = Literal["board", "get_off", "last_train"]


class TrainArrival(TypedDict):
    station: str
    line: str
    direction: str  # next station, e.g. "이대 방면"
    terminal: str
    minutes_left: int
    arrival_time: str
    as_of: str


class ServiceHours(TypedDict):
    station: str
    line: str
    direction: str
    first_train: str
    last_train: str


class Station(TypedDict):
    name: str
    english_name: Optional[str]
    lines: list[str]
    distance_m: Optional[int]  # walking distance from the user, when the position is known


class StationDetail(Station):
    phone: str
    exit_count: int
    toilet: str
    elevators: int
    lockers: bool
    nursing_room: bool
    lost_and_found: str


class StationExit(TypedDict):
    station: str
    exit: int
    nearby: list[str]
    elevator: bool


class SubwayRoute(TypedDict):
    start: str
    end: str
    departure_time: str
    arrival_time: str
    duration_minutes: int
    stops: int
    transfers: int
    transfer_stations: list[str]
    fast_transfer_cars: list[str]  # best car-door for each transfer, e.g. "5-3"
    fare: int
    legs: list[m.Leg]


class Line(TypedDict):
    line: str
    first_station: str
    last_station: str
    station_count: int
    status: Literal["정상", "지연"]
    delay_minutes: int
    notice: str


class LineDetail(Line):
    stations: list[str]
    transfer_stations: list[str]


class CarCrowding(TypedDict):
    line: str
    direction: str
    arrival_time: str
    car: int
    percent: int
    level: Literal["여유", "보통", "혼잡"]


class Departure(TypedDict):
    station: str
    line: str
    direction: str
    terminal: str
    time: str


class FavoriteStation(TypedDict):
    id: str
    station: str
    line: str
    direction: str
    minutes_left: list[int]  # next two trains, live


class Alert(TypedDict):
    id: str
    kind: AlertKind
    station: str
    line: str
    direction: str
    minutes_before: int
    alert_at: Optional[str]  # None for get_off: it depends on the train the user is on


_CARS = {"8호선": 6, "9호선": 6, "공항철도": 6, "신분당선": 6, "수인분당선": 6, "경의중앙선": 8, "5호선": 8, "6호선": 8, "7호선": 8}  # others have 10
_DELAYS = {"1호선": (8, "신호 점검으로 일부 열차가 늦어지고 있습니다."), "경의중앙선": (5, "앞 열차 간격 조정으로 늦어지고 있습니다.")}
_LANDMARKS = ["주민센터", "우체국", "버스정류장", "전통시장", "도서관", "초등학교", "공원", "은행", "보건소"]
_FAVORITES = [("신촌", "2호선", "이대"), ("홍대입구", "공항철도", "디지털미디어시티")]


def _rows(station: str, line: Optional[str], direction: Optional[str]):
    """(label, line, "<next> 방면", terminals) per direction; direction may be the next, the last or any station ahead."""
    name = m.station(station)
    want = (direction or "").replace("방면", "").strip()
    rows = [(ln, nxt, ends) for (ln, nxt), ends in m.directions(name).items() if line is None or line == ln]
    if not rows:
        raise ValueError(f"{m.station_label(name)} is not on {line}")
    hits = [r for r in rows if want in r[1] or want in r[2]]
    if not hits:  # e.g. "강남" at 신촌: the direction whose train reaches it first
        goal = m.station(want)
        if goal == name:
            raise ValueError(f"direction is the station itself: {direction}")
        first = m.ride(name, goal)[1]
        hits = [r for r in rows if (r[0], r[1]) == (first[0][1], first[1][0])] or rows
    for ln, nxt, ends in hits:
        yield m.station_label(name), ln, f"{nxt} 방면", ends


def _service(name: str, ln: str, way: str) -> ServiceHours:
    r = rng("hours", name, ln, way)
    return {"station": name, "line": ln, "direction": way, "first_train": f"05:{r.randint(30, 50)}", "last_train": f"23:{r.randint(35, 59)}"}


def list_arrivals(station: str, line: Optional[str] = None, direction: Optional[str] = None, count: int = 2) -> list[TrainArrival]:
    """List the next trains in each direction, live; filter by line ("2호선") and direction (next, last or destination station)."""
    out = []
    for name, ln, way, ends in _rows(station, line, direction):
        r, wait = rng("train", name, ln, way), 0
        for n in range(min(count, 5)):
            wait += r.randint(1, 5) if n == 0 else r.randint(3, 7)
            out.append({"station": name, "line": ln, "direction": way, "terminal": ends[n % len(ends)], "minutes_left": wait,
                        "arrival_time": m.later(m.NOW_TIME, wait), "as_of": NOW})
    return out


def list_service_hours(station: str, line: Optional[str] = None) -> list[ServiceHours]:
    """List the first and last train of the day in each direction."""
    return [_service(name, ln, way) for name, ln, way, _ in _rows(station, line, None)]


def list_timetable(station: str, line: Optional[str] = None, direction: Optional[str] = None, after: str = m.NOW_TIME,
                   day_type: Literal["weekday", "weekend"] = "weekday", limit: int = 5) -> list[Departure]:
    """List scheduled trains after a time in each direction, for planning ahead; use list_arrivals for now."""
    after, out = m.later(after, 0), []
    for name, ln, way, ends in _rows(station, line, direction):
        hours, r, n = _service(name, ln, way), rng("plan", name, ln, way, day_type), 0
        t, shown = hours["first_train"], 0
        while t <= hours["last_train"] and shown < min(limit, 10):
            if t >= after:
                out.append({"station": name, "line": ln, "direction": way, "terminal": ends[n % len(ends)], "time": t})
                shown += 1
            busy = day_type == "weekday" and t[:2] in ("07", "08", "18", "19")
            step = r.randint(2, 4) if busy else r.randint(5, 9) if day_type == "weekday" else r.randint(7, 12)
            t, n = m.later(t, step), n + 1
            if t < hours["first_train"]:  # passed midnight
                break
    return out


def _station(name: str) -> Station:
    at = m.STATIONS.get(name)
    lines = [ln for ln, branches in m.LINES.items() if any(name in b for b in branches)]
    return {"name": m.station_label(name), "english_name": at[0] if at else f"{m.TRANSFERS_EN[name]} Station" if name in m.TRANSFERS_EN else None, "lines": lines,
            "distance_m": m.walk((USER["lat"], USER["lng"]), at[1:])[0] if at else None}


def search_stations(query: str = "", line: Optional[str] = None) -> list[Station]:
    """Search stations by Korean or English name and line; without a name, the nearest stations."""
    q = query.replace(" ", "").lower()
    q = q[:-1] if q.endswith("역") and q != "서울역" else q[:-7] if q.endswith("station") else q
    names = dict.fromkeys(s for bs in m.LINES.values() for b in bs for s in b)
    rows = [_station(n) for n in names]
    rows = [s for s in rows if (q in s["name"] or q in (s["english_name"] or "").replace(" ", "").lower()) and (line is None or line in s["lines"])]
    if not rows and m.known(query):
        rows = [_station(m.station(query))]
    return sorted((s for s in rows if q or s["distance_m"] is not None), key=lambda s: (s["distance_m"] is None, s["distance_m"]))[:8]


def get_station(station: str) -> StationDetail:
    """Get a station's lines, toilets, elevators, lockers, nursing room, phone and lost and found."""
    name = m.station(station)
    r = rng("station", name)
    return {**_station(name), "phone": f"02-0000-{r.randint(1000, 9999)}", "exit_count": len(list_exits(station)), "toilet": r.choice(["개찰구 안", "개찰구 밖"]),
            "elevators": r.randint(1, 4), "lockers": r.random() < 0.8, "nursing_room": r.random() < 0.5,
            "lost_and_found": r.choice(["시청역 유실물센터", "왕십리역 유실물센터", "충무로역 유실물센터"])}


def list_exits(station: str) -> list[StationExit]:
    """List a station's exits with the places near each one."""
    name = m.station(station)
    r, at = rng("exits", name), m.STATIONS.get(name)
    total = r.randint(4, 8)
    near = [[x] for x in r.choices(_LANDMARKS, k=total)]
    if at:
        for s in m.CATALOG.values():
            if s.category != "지하철역" and m.meters(at[1:], (s.lat, s.lng)) < 700:
                near[rng("exit", name, s.name).randrange(total)].insert(0, s.name)
    return [{"station": m.station_label(name), "exit": n, "nearby": x, "elevator": r.random() < 0.3 or n == 1} for n, x in enumerate(near, 1)]


def list_routes(start: str, end: str, departure_time: str = m.NOW_TIME, sort: Literal["fastest", "fewest_transfers"] = "fastest") -> list[SubwayRoute]:
    """List subway routes between two stations with transfers, the best car for each transfer and the fare."""
    a, b, out = m.station(start), m.station(end), []
    if a == b:
        raise ValueError("start and end are the same station")
    for legs in m.station_routes(a, b):
        minutes, changes = sum(x["minutes"] for x in legs), [x["start"] for x in legs if x["mode"] == "transfer"]
        cars = [f"{r.randint(1, 8)}-{r.randint(1, 4)}" for r in (rng("car", a, b, c) for c in changes)]
        out.append({"start": m.station_label(a), "end": m.station_label(b), "departure_time": departure_time, "arrival_time": m.later(departure_time, minutes),
                    "duration_minutes": minutes, "stops": sum(x["stops"] for x in legs), "transfers": len(changes), "transfer_stations": changes,
                    "fast_transfer_cars": cars, "fare": m.subway_fare(legs), "legs": legs})
    return sorted(out, key=lambda r: (r["transfers"] if sort == "fewest_transfers" else 0, r["duration_minutes"]))


def list_lines() -> list[Line]:
    """List all subway lines with their live status: normal or delayed, and why."""
    out = []
    for ln, branches in m.LINES.items():
        delay, notice = _DELAYS.get(ln, (0, "정상 운행 중입니다."))
        out.append({"line": ln, "first_station": m.station_label(branches[0][0]), "last_station": m.station_label(branches[0][-1]),
                    "station_count": len({s for b in branches for s in b}), "status": "지연" if delay else "정상", "delay_minutes": delay, "notice": notice})
    return out


def get_line(line: str) -> LineDetail:
    """Get a line's stations in order, its transfer stations and live status."""
    if line not in m.LINES:
        raise ValueError(f"unknown line: {line}; known: {', '.join(m.LINES)}")
    stations = list(dict.fromkeys(s for b in m.LINES[line] for s in b))
    return {**next(x for x in list_lines() if x["line"] == line), "stations": stations, "transfer_stations": [s for s in stations if len(_station(s)["lines"]) > 1]}


def list_car_crowding(station: str, line: Optional[str] = None, direction: Optional[str] = None) -> list[CarCrowding]:
    """List how crowded each car of the next train is; the direction may be any station ahead."""
    t = list_arrivals(station, line, direction, 1)[0]
    r, out = rng("crowd", t["station"], t["line"], t["direction"]), []
    for car in range(1, _CARS.get(t["line"], 10) + 1):
        percent = r.randint(20, 130)
        out.append({"line": t["line"], "direction": t["direction"], "arrival_time": t["arrival_time"], "car": car, "percent": percent,
                    "level": "여유" if percent < 60 else "보통" if percent < 100 else "혼잡"})
    return out


def _favorites() -> list[dict]:
    return state("subway.favorites", [{"id": f"sf{n}", "station": s, "line": ln, "direction": d} for n, (s, ln, d) in enumerate(_FAVORITES, 1)])


def list_favorite_stations() -> list[FavoriteStation]:
    """List favorite stations and directions with the minutes until their next two trains."""
    out = []
    for f in _favorites():
        rows = list_arrivals(f["station"], f["line"], f["direction"])
        out.append({"id": f["id"], "station": rows[0]["station"], "line": f["line"], "direction": rows[0]["direction"], "minutes_left": [x["minutes_left"] for x in rows[:2]]})
    return out


@write
def add_favorite_station(station: str, line: Optional[str] = None, direction: Optional[str] = None) -> Receipt:
    """Add a station and direction to favorites; without a line or direction, its first one."""
    name, ln, way, _ = next(_rows(station, line, direction))
    new = {"station": m.station(station), "line": ln, "direction": way[:-3]}
    if any({k: f[k] for k in new} == new for f in _favorites()):
        raise ValueError(f"already a favorite: {name} {ln} {way}")
    fid = new_id("favorite")
    _favorites().append({"id": fid, **new})
    return receipt("favorite", f"즐겨찾기 추가: {name} {ln} {way}", id=fid)


@write
def remove_favorite_station(favorite_id: str) -> Receipt:
    """Remove a favorite station."""
    f = m.find(_favorites(), favorite_id)
    _favorites().remove(f)
    return receipt("favorite", f"즐겨찾기 삭제: {m.station_label(f['station'])} {f['line']}", id=favorite_id)


@write
def create_alert(kind: AlertKind, station: str, line: Optional[str] = None, direction: Optional[str] = None, minutes_before: int = 3) -> Receipt:
    """Set an alert: before the next train comes (board), before the user's stop (get_off) or before the last train."""
    if not 1 <= minutes_before <= 60:
        raise ValueError("minutes_before must be 1-60")
    name, ln, way, _ = next(_rows(station, line, direction))
    if kind == "board":
        times = [x["arrival_time"] for x in list_arrivals(station, ln, way, 5) if x["minutes_left"] >= minutes_before]
        if not times:
            raise ValueError(f"no train in more than {minutes_before} minutes yet")
        at = m.later(times[0], -minutes_before)
    else:
        at = m.later(_service(name, ln, way)["last_train"], -minutes_before) if kind == "last_train" else None
    aid = new_id("alert")
    state("subway.alerts", []).append({"id": aid, "kind": kind, "station": name, "line": ln, "direction": way, "minutes_before": minutes_before, "alert_at": at})
    label = {"board": "승차", "get_off": "하차", "last_train": "막차"}[kind]
    return receipt("alert", f"{name} {ln} {label} 알림, {minutes_before}분 전" + (f" ({at})" if at else ""), id=aid)


def list_alerts() -> list[Alert]:
    """List the alerts that are set."""
    return list(state("subway.alerts", []))


@write
def delete_alert(alert_id: str) -> Receipt:
    """Delete an alert."""
    rows = state("subway.alerts", [])
    a = m.find(rows, alert_id)
    rows.remove(a)
    return receipt("alert", f"{a['station']} 알림 삭제", id=alert_id)
