"""전국 스마트 버스: bus stops, live arrivals and positions, routes, favorites and alerts in several cities."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from . import _map as m
from ._core import NOW, TODAY, USER, Receipt, new_id, receipt, rng, state, write

Crowding = Literal["여유", "보통", "혼잡"]


class BusStop(TypedDict):
    id: str
    name: str
    city: str
    toward: str  # next stops; the opposite side of the street has its own id ("14015-2")
    lat: float
    lng: float
    distance_m: int
    buses: list[str]


class BusArrival(TypedDict):
    stop_id: str
    stop_name: str
    bus_number: str
    direction: str
    minutes_left: int
    arrival_time: str
    stops_left: int
    crowding: Crowding
    low_floor: bool
    as_of: str


class Bus(TypedDict):
    bus_number: str
    type: str
    city: str
    start: str
    end: str
    interval_minutes: int


class BusRoute(Bus):
    first_bus: str
    last_bus: str
    fare: int
    stops: list[str]


class RouteStop(TypedDict):
    order: int
    stop_id: str
    stop_name: str
    minutes_from_start: int
    next_bus_minutes: int


class BusPosition(TypedDict):
    bus_number: str
    plate: str  # masked
    direction: str
    last_stop: str
    next_stop: str
    minutes_to_next_stop: int
    crowding: Crowding
    low_floor: bool
    as_of: str


class DirectBus(TypedDict):
    bus_number: str
    board_stop_id: str
    board_stop: str
    get_off_stop_id: str
    get_off_stop: str
    ride_minutes: int
    minutes_left: int  # until the next bus
    arrival_time: str  # at the get-off stop, with that bus
    fare: int


class LastBus(TypedDict):
    stop_id: str
    stop_name: str
    bus_number: str
    direction: str
    first_bus: str
    last_bus: str


class City(TypedDict):
    city: str
    stop_count: int
    bus_numbers: list[str]


class Notice(TypedDict):
    id: str
    city: str
    bus_numbers: list[str]
    title: str
    text: str
    start_date: str
    end_date: str


class Favorite(TypedDict):
    id: str
    stop_id: str
    stop_name: str
    bus_number: Optional[str]
    next_buses: list[str]  # live, e.g. "7016 3분"


class Alert(TypedDict):
    id: str
    kind: Literal["board", "get_off"]
    stop_id: str
    stop_name: str
    bus_number: str
    minutes_before: int
    alert_at: Optional[str]  # None for get_off: it depends on the bus the user is on


_STOPS = {
    "14015": ("신촌역", "서울", 37.5556, 126.9375), "13020": ("연세대앞", "서울", 37.5597, 126.9365),
    "14018": ("이대역", "서울", 37.5570, 126.9455), "14016": ("홍대입구역", "서울", 37.5568, 126.9240),
    "14030": ("합정역", "서울", 37.5499, 126.9145), "14010": ("공덕역", "서울", 37.5440, 126.9512),
    "02005": ("서울역버스환승센터", "서울", 37.5556, 126.9724), "01012": ("광화문", "서울", 37.5703, 126.9768),
    "01014": ("종로2가", "서울", 37.5701, 126.9870), "22012": ("강남역", "서울", 37.4984, 127.0279),
    "23191": ("코엑스", "서울", 37.5115, 127.0597), "24132": ("잠실역", "서울", 37.5135, 127.1003),
    "B0113": ("부산역", "부산", 35.1150, 129.0402), "B0625": ("서면역", "부산", 35.1577, 129.0590),
    "B0921": ("해운대해수욕장", "부산", 35.1592, 129.1600),
    "J0101": ("제주국제공항", "제주", 33.5059, 126.4956), "J0203": ("제주시청", "제주", 33.4996, 126.5312),
    "D0101": ("동대구역", "대구", 35.8794, 128.6285), "D0202": ("반월당역", "대구", 35.8652, 128.5934),
    "E0101": ("대전역", "대전", 36.3323, 127.4342), "E0202": ("대전시청", "대전", 36.3504, 127.3845),
}
_ROUTES = {  # stops in order, first bus, last bus, interval, type
    "7016": ("14030 14016 14015 14010 02005 01012", "04:20", "23:10", 9, "지선"),
    "273": ("14030 14016 14015 14018 01012 01014", "04:00", "23:00", 7, "간선"),
    "153": ("13020 14015 14010", "04:00", "22:50", 8, "간선"),
    "470": ("13020 14018 02005 22012", "04:10", "23:20", 10, "간선"),
    "602": ("14030 14016 14015 02005 01012", "04:10", "23:00", 11, "간선"),
    "146": ("22012 23191 24132", "04:10", "23:30", 8, "간선"),
    "360": ("22012 23191", "04:00", "23:10", 9, "간선"),
    "1001": ("B0113 B0625 B0921", "05:00", "22:40", 12, "급행"),
    "40": ("B0113 B0625", "05:10", "22:50", 14, "일반"),
    "365": ("J0101 J0203", "06:00", "22:10", 13, "일반"),
    "401": ("D0101 D0202", "05:30", "22:40", 12, "일반"),
    "102": ("E0101 E0202", "05:40", "22:30", 13, "일반"),
}
_FARES = {"간선": 1500, "지선": 1500, "급행": 2100, "일반": 1550}
_NOTICES = [("서울", ["7016", "273", "602"], "광화문 일대 우회 운행 안내", "토요일 행사로 12:00부터 18:00까지 광화문 정류장에 서지 않습니다.", "2026-12-19", "2026-12-19"),
            ("서울", ["146", "360"], "강남역 정류장 위치 변경", "보도 공사로 강남역 정류장이 30m 앞으로 옮겨졌습니다.", "2026-12-10", "2027-01-15"),
            ("서울", ["153", "470"], "겨울 방학 배차 간격 조정", "방학 동안 낮 시간 배차 간격이 2분 늘어납니다.", "2026-12-28", "2027-02-26"),
            ("부산", ["1001"], "해돋이 행사 연장 운행", "1월 1일 새벽에 해운대 방면 버스를 더 운행합니다.", "2027-01-01", "2027-01-01")]
_FAVORITES = [("14015", "7016"), ("14015-2", None)]


def _number(number: str) -> str:
    key = number.strip().replace("번", "").replace("버스", "").strip()
    if key not in _ROUTES:
        raise ValueError(f"unknown bus_number: {number}; known: {', '.join(_ROUTES)}")
    return key


def _at(stop_id: str):
    """(name, city, lat, lng); "-2" is the opposite side of the street, for the return trip."""
    base, back = stop_id[:-2] if stop_id.endswith("-2") else stop_id, stop_id.endswith("-2")
    if base not in _STOPS:
        raise ValueError(f"unknown stop_id: {stop_id}")
    n, c, la, ln = _STOPS[base]
    return n, c, round(la - 0.0003 * back, 4), ln


def _line(number: str, back: bool = False) -> list[str]:
    """Stop ids in driving order."""
    ids = _ROUTES[number][0].split()
    return [f"{i}-2" for i in reversed(ids)] if back else ids


def _offsets(number: str, back: bool) -> list[int]:
    """Minutes from the first stop to each stop."""
    ids, out = _line(number, back), [0]
    for a, b in zip(ids, ids[1:]):
        out.append(out[-1] + max(2, round(m.meters(_at(a)[2:], _at(b)[2:]) * 1.3 / 1000 * 3.5)))
    return out


def _phase(number: str, back: bool) -> int:
    """Minutes since the last departure; all arrivals and positions follow from it."""
    return rng("bus-phase", number, back).randrange(_ROUTES[number][3])


def _vehicle(number: str, back: bool, departed: int):
    """(plate, crowding, low floor) of the bus that left the first stop `departed` minutes ago."""
    r = rng("vehicle", number, back, departed)
    return f"{_at(_line(number)[0])[1]}{r.randint(70, 79)}사{r.randint(10, 99)}**", r.choice(["여유", "보통", "혼잡"]), r.random() < 0.7


def _direction(number: str, back: bool) -> str:
    return f"{_at(_line(number, back)[-1])[0]} 방면"


def _runs(stop_id: str):
    """(number, is return trip, index of the stop) of each bus at a stop."""
    _at(stop_id)
    back = stop_id.endswith("-2")
    return [(n, back, _line(n, back).index(stop_id)) for n in _ROUTES if stop_id in _line(n, back)]


def _stop(stop_id: str) -> BusStop:
    n, c, la, ln = _at(stop_id)
    runs = _runs(stop_id)
    nexts = dict.fromkeys(_at(_line(b, back)[i + 1])[0] for b, back, i in runs if i + 1 < len(_line(b, back)))
    return {"id": stop_id, "name": n, "city": c, "toward": "·".join(list(nexts)[:2]) + " 방면" if nexts else "종점", "lat": la, "lng": ln,
            "distance_m": m.walk((USER["lat"], USER["lng"]), (la, ln))[0], "buses": [b for b, _, _ in runs]}


def search_bus_stops(query: str = "", bus_number: Optional[str] = None, city: Optional[str] = None) -> list[BusStop]:
    """Search bus stops by name, bus number and city (서울, 부산, 제주, 대구, 대전), nearest to the user first; each side of the street is a stop."""
    number = _number(bus_number) if bus_number else None
    hit = m.known(query) if query else None
    names = {query.strip()} | ({hit[0].rstrip("역")} if hit else set())
    rows = [_stop(i + side) for i, (n, c, _, _) in _STOPS.items() for side in ("", "-2") if any(q in n for q in names) and city in (None, c)]
    return sorted((s for s in rows if number is None or number in s["buses"]), key=lambda s: (s["id"].endswith("-2"), s["distance_m"]))[:12]


def list_bus_arrivals(stop_id: str, bus_number: Optional[str] = None) -> list[BusArrival]:
    """List the next 2 live arrivals of each bus at a stop, or of one bus; empty if that bus does not stop there."""
    only, out = _number(bus_number) if bus_number else None, []
    for number, back, i in _runs(stop_id):
        if only in (None, number):
            gap, offset = _ROUTES[number][3], _offsets(number, back)[i]
            wait = (offset - _phase(number, back) - 1) % gap + 1
            for w in (wait, wait + gap):
                _, crowding, low = _vehicle(number, back, offset - w)
                out.append({"stop_id": stop_id, "stop_name": _at(stop_id)[0], "bus_number": number, "direction": _direction(number, back), "minutes_left": w,
                            "arrival_time": m.later(m.NOW_TIME, w), "stops_left": max(1, round(w / 1.8)), "crowding": crowding, "low_floor": low, "as_of": NOW})
    return sorted(out, key=lambda x: x["minutes_left"])


def _bus(number: str) -> Bus:
    ids = _line(number)
    return {"bus_number": number, "type": _ROUTES[number][4], "city": _at(ids[0])[1], "start": _at(ids[0])[0], "end": _at(ids[-1])[0], "interval_minutes": _ROUTES[number][3]}


def search_buses(query: str = "", city: Optional[str] = None) -> list[Bus]:
    """Search bus routes by number or by a stop they serve, and by city."""
    q = query.replace("번", "").strip()
    return [_bus(n) for n in _ROUTES if (q in n or any(q in _at(i)[0] for i in _line(n))) and city in (None, _bus(n)["city"])]


def get_bus_route(bus_number: str) -> BusRoute:
    """Get a bus route: main stops in order, first and last bus, interval and fare."""
    number = _number(bus_number)
    _, first, last, _, kind = _ROUTES[number]
    return {**_bus(number), "first_bus": first, "last_bus": last, "fare": _FARES[kind], "stops": [_at(s)[0] for s in _line(number)]}


def list_route_stops(bus_number: str, return_trip: bool = False) -> list[RouteStop]:
    """List a bus route's stops in driving order with their ids, travel time and the next bus; return_trip for the way back."""
    number = _number(bus_number)
    return [{"order": n, "stop_id": i, "stop_name": _at(i)[0], "minutes_from_start": o, "next_bus_minutes": list_bus_arrivals(i, number)[0]["minutes_left"]}
            for n, (i, o) in enumerate(zip(_line(number, return_trip), _offsets(number, return_trip)), 1)]


def list_bus_positions(bus_number: str) -> list[BusPosition]:
    """List where each running bus of a route is now, in both directions."""
    number, out = _number(bus_number), []
    for back in (False, True):
        ids, offsets = _line(number, back), _offsets(number, back)
        for gone in range(_phase(number, back), offsets[-1], _ROUTES[number][3]):
            i = next(n for n, o in enumerate(offsets) if o > gone)
            plate, crowding, low = _vehicle(number, back, gone)
            out.append({"bus_number": number, "plate": plate, "direction": _direction(number, back), "last_stop": _at(ids[i - 1])[0], "next_stop": _at(ids[i])[0],
                        "minutes_to_next_stop": offsets[i] - gone, "crowding": crowding, "low_floor": low, "as_of": NOW})
    return out[:12]


def search_direct_buses(start: str, end: str) -> list[DirectBus]:
    """Search buses that go from one stop to another without a transfer, by stop name, earliest arrival first."""
    boards, offs, out = search_bus_stops(start), {s["id"] for s in search_bus_stops(end)}, []
    for s in boards:
        for number, back, i in _runs(s["id"]):
            ids, offsets = _line(number, back), _offsets(number, back)
            for j in range(i + 1, len(ids)):
                if ids[j] in offs:
                    wait, ride = list_bus_arrivals(s["id"], number)[0]["minutes_left"], offsets[j] - offsets[i]
                    out.append({"bus_number": number, "board_stop_id": s["id"], "board_stop": s["name"], "get_off_stop_id": ids[j], "get_off_stop": _at(ids[j])[0],
                                "ride_minutes": ride, "minutes_left": wait, "arrival_time": m.later(m.NOW_TIME, wait + ride), "fare": _FARES[_ROUTES[number][4]]})
    return sorted(out, key=lambda x: x["arrival_time"])


def list_last_buses(stop_id: str) -> list[LastBus]:
    """List when the first and last bus of each route pass a stop."""
    return [{"stop_id": stop_id, "stop_name": _at(stop_id)[0], "bus_number": n, "direction": _direction(n, back),
             "first_bus": m.later(_ROUTES[n][1], _offsets(n, back)[i]), "last_bus": m.later(_ROUTES[n][2], _offsets(n, back)[i])} for n, back, i in _runs(stop_id)]


def list_cities() -> list[City]:
    """List the supported cities with their buses."""
    return [{"city": c, "stop_count": sum(s[1] == c for s in _STOPS.values()) * 2, "bus_numbers": [b["bus_number"] for b in search_buses(city=c)]}
            for c in dict.fromkeys(s[1] for s in _STOPS.values())]


def list_notices(city: Optional[str] = None, bus_number: Optional[str] = None) -> list[Notice]:
    """List detour, stop change and schedule notices that are current or coming, by city or bus."""
    number = _number(bus_number) if bus_number else None
    return [{"id": f"bn{n}", "city": c, "bus_numbers": b, "title": t, "text": x, "start_date": s, "end_date": e}
            for n, (c, b, t, x, s, e) in enumerate(_NOTICES, 1) if city in (None, c) and (number is None or number in b) and e >= TODAY]


def _favorites() -> list[dict]:
    return state("smart_bus.favorites", [{"id": f"bf{n}", "stop_id": s, "bus_number": b} for n, (s, b) in enumerate(_FAVORITES, 1)])


def list_favorites() -> list[Favorite]:
    """List favorite stops and buses with their next arrivals."""
    return [{**f, "stop_name": _at(f["stop_id"])[0], "next_buses": [f"{a['bus_number']} {a['minutes_left']}분" for a in list_bus_arrivals(f["stop_id"], f["bus_number"])[:3]]}
            for f in _favorites()]


@write
def add_favorite(stop_id: str, bus_number: Optional[str] = None) -> Receipt:
    """Add a stop, or one bus at a stop, to favorites."""
    number, rows = _number(bus_number) if bus_number else None, _favorites()
    if not list_bus_arrivals(stop_id, number):
        raise ValueError(f"bus {number} does not stop at {stop_id}")
    if any((f["stop_id"], f["bus_number"]) == (stop_id, number) for f in rows):
        raise ValueError("already a favorite")
    fid = new_id("favorite")
    rows.append({"id": fid, "stop_id": stop_id, "bus_number": number})
    return receipt("favorite", f"즐겨찾기 추가: {_at(stop_id)[0]}" + (f" {number}번" if number else ""), id=fid)


@write
def remove_favorite(favorite_id: str) -> Receipt:
    """Remove a favorite."""
    f = m.find(_favorites(), favorite_id)
    _favorites().remove(f)
    return receipt("favorite", f"즐겨찾기 삭제: {_at(f['stop_id'])[0]}", id=favorite_id)


@write
def create_alert(kind: Literal["board", "get_off"], stop_id: str, bus_number: str, minutes_before: int = 3) -> Receipt:
    """Set an alert before a bus reaches the stop: to board the next one, or to get off there."""
    if not 1 <= minutes_before <= 30:
        raise ValueError("minutes_before must be 1-30")
    number, name = _number(bus_number), _at(stop_id)[0]
    rows = list_bus_arrivals(stop_id, number)
    if not rows:
        raise ValueError(f"bus {number} does not stop at {name}")
    at = None
    if kind == "board":
        wait = rows[0]["minutes_left"]
        while wait < minutes_before:
            wait += _ROUTES[number][3]
        at = m.later(m.NOW_TIME, wait - minutes_before)
    aid = new_id("alert")
    state("smart_bus.alerts", []).append({"id": aid, "kind": kind, "stop_id": stop_id, "stop_name": name, "bus_number": number, "minutes_before": minutes_before, "alert_at": at})
    return receipt("alert", f"{name} {number}번 {'승차' if kind == 'board' else '하차'} 알림, {minutes_before}분 전" + (f" ({at})" if at else ""), id=aid)


def list_alerts() -> list[Alert]:
    """List the alerts that are set."""
    return list(state("smart_bus.alerts", []))


@write
def delete_alert(alert_id: str) -> Receipt:
    """Delete an alert."""
    rows = state("smart_bus.alerts", [])
    a = m.find(rows, alert_id)
    rows.remove(a)
    return receipt("alert", f"{a['stop_name']} {a['bus_number']}번 알림 삭제", id=alert_id)
