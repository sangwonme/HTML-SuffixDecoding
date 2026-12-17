"""티맵: driving routes with traffic, navigation, gas stations, EV chargers, favorites and the driving score."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from . import _map as m
from ._core import NOW, TODAY, USER, Place, Receipt, new_id, receipt, rng, state, write

FuelType = Literal["휘발유", "경유", "LPG", "전기"]
CarType = Literal["경차", "승용", "SUV"]
EventType = Literal["사고", "공사", "통제", "고장차", "낙하물"]
Traffic = Literal["원활", "서행", "정체"]


class DrivingRoute(TypedDict):
    id: str
    name: str
    origin: str
    via: Optional[str]
    destination: str
    roads: list[str]
    distance_km: float
    departure_time: str
    arrival_time: str
    duration_minutes: int
    traffic: Traffic
    toll: int
    fuel_cost: int


class DepartureOption(TypedDict):
    departure_time: str
    arrival_time: str
    duration_minutes: int
    traffic: Traffic


class NavigationStatus(TypedDict):
    active: bool
    destination: Optional[str]
    route_name: Optional[str]
    started_at: Optional[str]
    arrival_time: Optional[str]
    remaining_minutes: int
    remaining_km: float
    shared_with: list[str]


class GasStation(Place):
    distance_km: float
    fuel_type: FuelType
    price_per_liter: int
    self_service: bool
    car_wash: bool


class EvCharger(Place):
    distance_km: float
    speed: Literal["급속", "완속"]
    power_kw: int
    price_per_kwh: int
    chargers_free: int
    chargers_total: int


class RoadTraffic(TypedDict):
    road: str
    direction: str
    speed_kmh: int
    traffic: Traffic
    as_of: str


class TrafficEvent(TypedDict):
    id: str
    type: EventType
    road: str
    description: str
    started_at: str
    source: str  # 경찰청, 도로공사 or 사용자 제보


class DrivingScore(TypedDict):
    score: int
    top_percent: int
    distance_km: int  # last 6 months
    speeding_count: int
    hard_acceleration_count: int
    hard_braking_count: int
    night_driving_percent: int
    insurance_discount_percent: int
    tip: str


class Drive(TypedDict):
    id: str
    date: str
    departure_time: str
    arrival_time: str
    origin: str
    destination: str
    distance_km: float
    duration_minutes: int
    score: int


class Favorite(TypedDict):
    id: str
    label: str
    address: str


class Vehicle(TypedDict):
    model: str
    plate: str  # masked
    car_type: CarType
    fuel_type: FuelType
    km_per_unit: float  # per liter, or per kWh for 전기


# id: name, time factor, distance factor, uses toll road
_OPTIONS = {"recommended": ("추천 경로", 1.0, 1.0, True), "fastest": ("최소 시간", 0.94, 1.06, True),
            "toll_free": ("무료 도로", 1.25, 1.03, False), "shortest": ("최단 거리", 1.15, 0.93, False)}
_ROADS = ["강변북로", "올림픽대로", "내부순환로", "서부간선도로", "마포대로", "양화로", "남부순환로", "통일로"]
_HIGHWAYS = ["경부고속도로", "서해안고속도로", "중부고속도로"]
_ENDS = {"강변북로": ("구리", "일산"), "올림픽대로": ("하남", "김포"), "내부순환로": ("성산", "성동"), "서부간선도로": ("성산", "안양"), "마포대로": ("마포", "광화문"),
         "양화로": ("합정", "신촌"), "남부순환로": ("수서", "김포공항"), "통일로": ("서울역", "구파발"), "경부고속도로": ("서울", "부산"), "서해안고속도로": ("서울", "목포"),
         "중부고속도로": ("하남", "대전"), "인천국제공항고속도로": ("서울", "인천공항")}
_PRICES = {"휘발유": (1680, 12.0), "경유": (1560, 13.0), "LPG": (1000, 9.0), "전기": (340, 5.5)}  # won and km per liter or kWh
_SIZES = {"경차": 1.25, "승용": 1.0, "SUV": 0.85}  # fuel economy factor
_VEHICLE = {"model": "패밀리 세단", "plate": "12가 34**", "car_type": "승용", "fuel_type": "휘발유"}
_EVENTS = [("공사", "강변북로", "일산 방향 1차로 도로 정비", "2026-12-16T09:00", "도로공사"), ("사고", "올림픽대로", "하남 방향 2차로 접촉 사고 처리 중", "2026-12-16T09:40", "경찰청"),
           ("고장차", "내부순환로", "성산 방향 갓길 고장 차량", "2026-12-16T09:52", "사용자 제보"), ("통제", "마포대로", "행사로 광화문 방향 일부 차로 통제", "2026-12-16T08:00", "경찰청")]
_DRIVES = [("2026-12-13", "14:10", "집", "코엑스", 91), ("2026-12-13", "18:20", "코엑스", "집", 84), ("2026-12-05", "13:40", "집", "홍대입구역", 95),
           ("2026-11-28", "09:30", "집", "인천국제공항", 88), ("2026-11-21", "18:20", "집", "파스타공방", 80), ("2026-11-08", "10:00", "집", "강릉", 90)]


def _favorites() -> list[Favorite]:
    return state("tmap.favorites", [{"id": "tf1", "label": "집", "address": USER["home"]}, {"id": "tf2", "label": "학교", "address": "서울 서대문구 연세로 50"},
                                    {"id": "tf3", "label": "할머니 댁", "address": "수원역"}])


def _address(text: str) -> str:
    return next((f["address"] for f in _favorites() if f["label"] == text.strip()), text)


def _locate(text: str, lat: Optional[float] = None, lng: Optional[float] = None):
    if lat is None and _address(text) != text:
        return (text.strip(),) + m.locate(_address(text))[1:]  # keep the label as the name
    return m.locate(text, lat, lng)


def _fuel_cost(km: float) -> int:
    v = get_vehicle()
    return round(km * _PRICES[v["fuel_type"]][0] / v["km_per_unit"] / 100) * 100


def _km(near, s: m.Spot) -> float:
    return round(m.meters(near, (s.lat, s.lng)) * 1.3 / 1000, 1)


def list_driving_routes(destination: str, origin: str = "현재 위치", departure_time: str = m.NOW_TIME, avoid_tolls: bool = False,
                        lat: Optional[float] = None, lng: Optional[float] = None, via: Optional[str] = None) -> list[DrivingRoute]:
    """List driving routes to any place name, address or favorite (집, 학교), optionally via one stop; pass lat and lng of the destination when a search result gave them."""
    a, b, v = _locate(origin), _locate(destination, lat, lng), _locate(via) if via else None
    parts = [m.drive(x[2:], y[2:], departure_time) for x, y in ([(a, v), (v, b)] if v else [(a, b)])]
    km, minutes, traffic = round(sum(p[0] for p in parts), 1), sum(p[1] for p in parts), parts[0][2]
    out = []
    for i, (name, tf, df, highway) in _OPTIONS.items():
        dist, mins = round(km * df, 1), max(1, round(minutes * tf))
        toll = 0 if not highway or km < 20 else 3200 if "공항" in b[0] else round(km * 48 / 100) * 100
        if avoid_tolls and toll:
            continue
        roads = rng("roads", a[0], b[0], i).sample(_ROADS, 1 if km < 8 else 2)
        if toll:
            roads.append("인천국제공항고속도로" if "공항" in b[0] else rng("highway", b[0]).choice(_HIGHWAYS))
        if get_vehicle()["car_type"] == "경차":
            toll //= 2
        out.append({"id": i, "name": name, "origin": a[0], "via": v[0] if v else None, "destination": b[0], "roads": roads, "distance_km": dist,
                    "departure_time": departure_time, "arrival_time": m.later(departure_time, mins), "duration_minutes": mins,
                    "traffic": traffic, "toll": toll, "fuel_cost": _fuel_cost(dist)})
    return out


def compare_departure_times(destination: str, origin: str = "현재 위치", start_time: str = m.NOW_TIME, hours: int = 6) -> list[DepartureOption]:
    """Compare driving time for each departure hour from start_time (언제갈까), to find the best time to leave."""
    a, b, out = _locate(origin), _locate(destination), []
    for h in range(max(1, min(hours, 12))):
        t = m.later(start_time, 60 * h)
        _, minutes, traffic = m.drive(a[2:], b[2:], t)
        out.append({"departure_time": t, "arrival_time": m.later(t, minutes), "duration_minutes": minutes, "traffic": traffic})
    return out


@write
def start_navigation(destination: str, route_id: str = "recommended") -> Receipt:
    """Start navigation on a route from list_driving_routes; it replaces a running one."""
    if route_id not in _OPTIONS:
        raise ValueError(f"unknown route_id: {route_id}")
    r = m.find(list_driving_routes(destination), route_id)
    nav = state("tmap.navigation", {})
    nav.clear()
    nav.update(active=True, destination=r["destination"], route_name=r["name"], started_at=NOW, arrival_time=r["arrival_time"],
               remaining_minutes=r["duration_minutes"], remaining_km=r["distance_km"], shared_with=[])
    return receipt("navigation", f"{r['destination']} 안내 시작 ({r['name']})")


def get_navigation_status() -> NavigationStatus:
    """Get the running navigation: destination, arrival time, what is left and who sees it."""
    nav = state("tmap.navigation", {})
    return dict(nav) if nav else {"active": False, "destination": None, "route_name": None, "started_at": None, "arrival_time": None,
                                  "remaining_minutes": 0, "remaining_km": 0.0, "shared_with": []}


def _active() -> dict:
    nav = state("tmap.navigation", {})
    if not nav:
        raise ValueError("navigation is not running")
    return nav


@write
def share_arrival(contact: str) -> Receipt:
    """Share the running navigation's live location and arrival time with a friend."""
    nav, name = _active(), m.friend(contact)
    if name in nav["shared_with"]:
        raise ValueError(f"already shared with {name}")
    nav["shared_with"].append(name)
    return receipt("share", f"{name}에게 {nav['destination']} 도착 예정 {nav['arrival_time']} 공유")


@write
def stop_navigation() -> Receipt:
    """Stop the running navigation."""
    nav = _active()
    name = nav["destination"]
    nav.clear()
    return receipt("navigation", f"{name} 안내 종료")


def search_gas_stations(near: str = "현재 위치", fuel_type: Optional[Literal["휘발유", "경유", "LPG"]] = None,
                        sort: Literal["distance", "price"] = "distance", self_service_only: bool = False) -> list[GasStation]:
    """Search gas stations near a place with today's price; the fuel defaults to that of the user's car."""
    fuel = fuel_type or get_vehicle()["fuel_type"]
    if fuel == "전기":
        raise ValueError("the car is electric: use search_ev_chargers")
    here, out = _locate(near), []
    for s, _ in m.search_spots("주유소", _address(near)):
        r = rng("gas", s.name)
        own = r.random() < 0.5 or s.name.startswith("셀프")
        out.append({"id": f"tg-{s.name}", "name": s.name, "category": "주유소", "address": s.address, "lat": s.lat, "lng": s.lng, "distance_km": _km(here[2:], s),
                    "fuel_type": fuel, "price_per_liter": _PRICES[fuel][0] + r.randint(-60, 70) - 25 * own, "self_service": own, "car_wash": r.random() < 0.5})
    return sorted((g for g in out if g["self_service"] or not self_service_only), key=lambda g: g["distance_km" if sort == "distance" else "price_per_liter"])


def search_ev_chargers(near: str = "현재 위치", speed: Optional[Literal["급속", "완속"]] = None, free_only: bool = False) -> list[EvCharger]:
    """Search EV charging stations near a place with the chargers that are free now."""
    here, out = _locate(near), []
    area = (m.known(_address(near)) or m.nearest_station(*here[2:]))[0]
    for n, kind in enumerate(["공영주차장 충전소", "주민센터 충전소", "마트 충전소", "환승센터 충전소", "공원 충전소"]):
        name = f"{area} {kind}"
        _, _, la, ln = m.locate(name)
        r, fast = rng("ev", name), n % 2 == 0
        total = r.randint(2, 8)
        out.append({"id": f"te{n}-{area}", "name": name, "category": "전기차 충전소", "address": m.street(name, la, ln)[0], "lat": la, "lng": ln,
                    "distance_km": round(m.meters(here[2:], (la, ln)) * 1.3 / 1000, 1), "speed": "급속" if fast else "완속", "power_kw": 100 if fast else 7,
                    "price_per_kwh": 347 if fast else 295, "chargers_free": r.randint(0, total), "chargers_total": total})
    return sorted((c for c in out if speed in (None, c["speed"]) and (c["chargers_free"] or not free_only)), key=lambda c: c["distance_km"])


def list_road_traffic(road: str = "") -> list[RoadTraffic]:
    """List live speed on the main roads and expressways in both directions, or on one road (강변북로)."""
    names = [r for r in _ENDS if road.replace(" ", "") in r]
    if not names:
        raise ValueError(f"unknown road: {road}; known: {', '.join(_ENDS)}")
    out = []
    for r in names[:12]:
        for end in _ENDS[r] if road else _ENDS[r][:1]:
            fast = "고속" in r
            speed = rng("road", r, end).randint(35, 100) if fast else rng("road", r, end).randint(12, 75)
            ratio = speed / (100 if fast else 70)
            out.append({"road": r, "direction": f"{end} 방향", "speed_kmh": speed, "traffic": "원활" if ratio > 0.7 else "서행" if ratio > 0.4 else "정체", "as_of": NOW})
    return out


def _events() -> list[TrafficEvent]:
    return state("tmap.events", [{"id": f"tv{n}", "type": t, "road": r, "description": d, "started_at": at, "source": s}
                                 for n, (t, r, d, at, s) in enumerate(_EVENTS, 1)])


def list_traffic_events(road: str = "", type: Optional[EventType] = None) -> list[TrafficEvent]:
    """List accidents, road works and closures now, newest first, optionally on one road."""
    return sorted((e for e in _events() if road in e["road"] and type in (None, e["type"])), key=lambda e: e["started_at"], reverse=True)


@write
def report_traffic_event(type: EventType, road: str, description: str) -> Receipt:
    """Report an accident, obstacle or closure to other drivers."""
    if not road.strip() or not description.strip():
        raise ValueError("road and description are required")
    eid = new_id("report")
    _events().append({"id": eid, "type": type, "road": road, "description": description, "started_at": NOW, "source": "사용자 제보"})
    return receipt("report", f"{road} {type} 제보: {description}", id=eid)


def get_driving_score() -> DrivingScore:
    """Get the safe-driving score of the last 6 months, what lowered it and the insurance discount it earns."""
    return {"score": 88, "top_percent": 24, "distance_km": 1240, "speeding_count": 3, "hard_acceleration_count": 5, "hard_braking_count": 7,
            "night_driving_percent": 9, "insurance_discount_percent": 11, "tip": "급감속을 줄이면 점수가 가장 빨리 올라갑니다."}


def list_drives(days: int = 60) -> list[Drive]:
    """List past drives of the last days, newest first, with distance, time and score."""
    since = (m.datetime.strptime(TODAY, "%Y-%m-%d") - m.timedelta(days=days)).strftime("%Y-%m-%d")
    out = []
    for n, (date, t, a, b, score) in enumerate(_DRIVES, 1):
        km, minutes, _ = m.drive(m.locate(a)[2:], m.locate(b)[2:], t)
        out.append({"id": f"td{n}", "date": date, "departure_time": t, "arrival_time": m.later(t, minutes), "origin": a, "destination": b,
                    "distance_km": km, "duration_minutes": minutes, "score": score})
    return sorted((d for d in out if d["date"] >= since), key=lambda d: d["date"] + d["departure_time"], reverse=True)


def list_favorites() -> list[Favorite]:
    """List favorite destinations (집, 학교); their labels work as origin, destination and stop."""
    return list(_favorites())


@write
def save_favorite(label: str, address: str) -> Receipt:
    """Save a place name or address under a label; an existing label gets the new address."""
    if not label.strip() or not address.strip():
        raise ValueError("label and address are required")
    rows = _favorites()
    hit = next((f for f in rows if f["label"] == label.strip()), None)
    if hit:
        hit["address"] = address
    else:
        hit = {"id": new_id("favorite"), "label": label.strip(), "address": address}
        rows.append(hit)
    return receipt("favorite", f"즐겨찾기 {hit['label']}: {address}", id=hit["id"])


@write
def remove_favorite(favorite_id: str) -> Receipt:
    """Remove a favorite destination."""
    rows = _favorites()
    hit = m.find(rows, favorite_id)
    rows.remove(hit)
    return receipt("favorite", f"즐겨찾기 {hit['label']} 삭제", id=favorite_id)


def get_vehicle() -> Vehicle:
    """Get the user's car; its type and fuel decide tolls and fuel costs."""
    v = state("tmap.vehicle", _VEHICLE)
    return {**v, "km_per_unit": round(_PRICES[v["fuel_type"]][1] * _SIZES[v["car_type"]], 1)}


@write
def update_vehicle(model: Optional[str] = None, car_type: Optional[CarType] = None, fuel_type: Optional[FuelType] = None) -> Receipt:
    """Change the car's model name, type or fuel."""
    new = {k: v for k, v in {"model": model, "car_type": car_type, "fuel_type": fuel_type}.items() if v}
    if not new:
        raise ValueError("nothing to change")
    if car_type not in (None, *_SIZES) or fuel_type not in (None, *_PRICES):
        raise ValueError(f"unknown car_type or fuel_type: {car_type}, {fuel_type}")
    v = state("tmap.vehicle", _VEHICLE)
    v.update(new)
    return receipt("vehicle", f"내 차 변경: {v['model']}, {v['car_type']}, {v['fuel_type']}")
