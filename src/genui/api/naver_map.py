"""네이버 지도: place search, reviews, saved places, bookings and routes by subway, bus, car, bike or on foot."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from . import _map as m
from . import catchtable, starbucks
from ._core import NOW, TODAY, USER, Place, Receipt, new_id, receipt, rng, state, write

_MODES = ("transit", "subway", "bus", "car", "walk", "bike")


class PlaceSummary(Place):
    distance_m: int
    walk_minutes: int
    rating: float
    review_count: int
    open_now: bool


class PlaceDetail(PlaceSummary):
    open_time: str
    close_time: str
    closed_on: str
    phone: str
    nearest_station: str
    station_walk_minutes: int
    parking: bool
    bookable: bool  # takes 네이버 예약
    saved: bool
    description: str
    image_url: str


class MenuItem(TypedDict):
    name: str
    price: int


class Review(TypedDict):
    id: str
    place_name: str
    author: str
    rating: int
    text: str
    date: str


class SavedPlace(Place):
    folder: str
    memo: str


class BookingSlot(TypedDict):
    place_id: str
    date: str
    time: str


class Booking(TypedDict):
    id: str
    place_id: str
    place_name: str
    date: str
    time: str
    people: int
    request: str
    status: Literal["confirmed", "completed", "canceled"]


class Route(TypedDict):
    id: str
    origin: str
    destination: str
    departure_time: str
    arrival_time: str
    duration_minutes: int
    distance_km: float
    fare: int
    transfers: int
    transfer_stations: list[str]
    legs: list[m.Leg]


class RecentDirections(TypedDict):
    id: str
    destination: str
    mode: str
    started_at: str


_BOOKABLE = ("미용실", "병원", "치과", "음식점", "스터디카페", "노래방")
_MENUS = {"카페": [("아메리카노", 4000), ("카페라떼", 4800), ("레몬차", 5500), ("치즈케이크", 6500)],
          "음식점": [("오늘의 정식", 10000), ("비빔밥", 9500), ("잔치국수", 7500), ("해물파전", 15000)],
          "빵집": [("소금빵", 3200), ("단팥빵", 2500), ("우유식빵", 5500), ("크림 크루아상", 4800)],
          "미용실": [("커트", 22000), ("펌", 85000), ("염색", 75000), ("두피 관리", 40000)]}
_REVIEWS = [("동네탐험가", 5, "깨끗하고 직원분들이 친절해요."), ("산책중", 4, "위치가 좋아요. 주말에는 사람이 많아요."), ("느긋한오후", 5, "또 가고 싶은 곳이에요."),
            ("지도보는곰", 3, "무난해요. 찾아가는 길이 조금 헷갈려요."), ("꼼꼼이", 4, "설명과 같아요. 가격도 적당해요.")]
_SAVED = [("온기식당", "맛집", "친구들이랑 가기"), ("연남화로", "맛집", ""), ("경의선숲길 산책", "가볼 곳", "날씨 좋은 날"), ("조용한책상 신촌점", "공부", "콘센트 많음")]
_BOOKINGS = [("봄날헤어 신촌점", "2026-12-20", "14:00", 1, "앞머리만 조금 다듬기", "confirmed"), ("바른미소 치과 신촌점", "2026-11-27", "16:00", 1, "", "completed")]
_RECENT = [("강남역", "subway", "2026-12-13T13:10"), ("경복궁", "transit", "2026-12-05T11:20")]


def _spot(place_id: str) -> m.Spot:
    if not place_id.startswith("nv-"):
        raise ValueError(f"unknown place_id: {place_id}")
    return m.spot(place_id[3:])


def _place(s: m.Spot) -> Place:
    return {"id": f"nv-{s.name}", "name": s.name, "category": s.category, "address": s.address, "lat": s.lat, "lng": s.lng}


def _summary(s: m.Spot, dist: int) -> PlaceSummary:
    r, mine = rng("nv", s.name), len(_my_reviews(s.name))
    return {**_place(s), "distance_m": dist, "walk_minutes": m.walk_minutes(dist), "rating": round(r.uniform(3.8, 4.9), 1), "review_count": r.randint(20, 900) + mine,
            "open_now": m.is_open(s)}


def _my_reviews(name: str) -> list[Review]:
    return [v for v in state("naver_map.my_reviews", []) if v["place_name"] == name]


def _saved() -> list[dict]:
    return state("naver_map.saved", [{"place_id": f"nv-{n}", "folder": f, "memo": memo} for n, f, memo in _SAVED])


def _bookings() -> list[Booking]:
    return state("naver_map.bookings", [
        {"id": f"nb{i}", "place_id": f"nv-{n}", "place_name": n, "date": d, "time": t, "people": p, "request": q, "status": s}
        for i, (n, d, t, p, q, s) in enumerate(_BOOKINGS, 1)])


def search_places(query: str, near: str = "현재 위치", sort: Literal["distance", "rating", "reviews"] = "distance",
                  open_now: bool = False) -> list[PlaceSummary]:
    """Search places by name, brand or type (카페, 맛집, 약국, 미용실), near the user or any place; "강남역 맛집" also works."""
    rows = [_summary(s, dist) for s, dist in m.search_spots(query, near)]
    key = {"distance": lambda p: p["distance_m"], "rating": lambda p: -p["rating"], "reviews": lambda p: -p["review_count"]}[sort]
    return sorted((p for p in rows if p["open_now"] or not open_now), key=key)


def get_place(place_id: str) -> PlaceDetail:
    """Get a place's opening hours, closing day, phone, parking and whether it takes bookings; distance is from the user."""
    s = _spot(place_id)
    o, c, closed, phone = m.hours(s)
    station, _, _, minutes = m.nearest_station(s.lat, s.lng)
    return {**_summary(s, m.walk((USER["lat"], USER["lng"]), (s.lat, s.lng))[0]), "open_time": o, "close_time": c, "closed_on": closed, "phone": phone, "nearest_station": station,
            "station_walk_minutes": minutes, "parking": rng("nv-parking", s.name).random() < 0.4, "bookable": s.category in _BOOKABLE,
            "saved": any(x["place_id"] == place_id for x in _saved()), "description": f"{station}에서 걸어서 {minutes}분 거리 · {s.category}",
            "image_url": f"/img/naver_map/{s.name.replace(' ', '-')}.jpg"}


def list_menu_items(place_id: str) -> list[MenuItem]:
    """List the menu or service prices of a restaurant, cafe, bakery or hair salon; empty for other places."""
    s = _spot(place_id)
    for r in catchtable.search_restaurants():
        if r["name"] == s.name:
            return [{"name": x["name"], "price": x["price"]} for x in catchtable.list_menu_items(r["id"])]
    if s.name.startswith("스타벅스"):
        return [{"name": d["name"], "price": d["sizes"][0]["price"]} for d in starbucks.search_drinks()]
    shift = rng("nv-menu", s.name).randrange(-500, 1000, 500)
    return [{"name": n, "price": p + shift} for n, p in _MENUS.get(s.category, [])]


def list_reviews(place_id: str, sort: Literal["newest", "rating"] = "newest") -> list[Review]:
    """List visitor reviews of a place."""
    name, g = _spot(place_id).name, rng("nv-review", place_id)
    seed = [{"id": f"nvr{n}-{name}", "place_name": name, "author": a, "rating": s, "text": t, "date": f"2026-{12 - n:02d}-{g.randint(1, 28):02d}"}
            for n, (a, s, t) in enumerate(g.sample(_REVIEWS, 4), 1)]
    rows = _my_reviews(name)[::-1] + seed
    return rows if sort == "newest" else sorted(rows, key=lambda v: -v["rating"])


@write
def post_review(place_id: str, rating: int, text: str) -> Receipt:
    """Post a visitor review of a place (rating 1-5)."""
    name = _spot(place_id).name
    m.stars(rating, text)
    vid = new_id("review")
    state("naver_map.my_reviews", []).append({"id": vid, "place_name": name, "author": USER["name"], "rating": rating, "text": text, "date": TODAY})
    return receipt("review", f"{name} 리뷰 {rating}점: {text}", id=vid)


def list_saved_places(folder: Optional[str] = None) -> list[SavedPlace]:
    """List saved places, newest first, or those in one folder (맛집, 가볼 곳, 공부)."""
    return [{**_place(_spot(x["place_id"])), "folder": x["folder"], "memo": x["memo"]} for x in _saved() if folder in (None, x["folder"])]


@write
def save_place(place_id: str, folder: str = "가볼 곳", memo: str = "") -> Receipt:
    """Save a place in a folder with a memo; a new folder name creates it, and a saved place moves or gets the new memo."""
    s, rows = _spot(place_id), _saved()
    rows[:] = [{"place_id": place_id, "folder": folder, "memo": memo}] + [x for x in rows if x["place_id"] != place_id]
    return receipt("saved", f"{s.name} 저장 ({folder})", id=place_id)


@write
def unsave_place(place_id: str) -> Receipt:
    """Remove a place from the saved places."""
    rows = _saved()
    hit = next((x for x in rows if x["place_id"] == place_id), None)
    if not hit:
        raise ValueError(f"not a saved place: {place_id}")
    rows.remove(hit)
    return receipt("saved", f"{place_id[3:]} 저장 해제", id=place_id)


def list_booking_slots(place_id: str, date: str = TODAY) -> list[BookingSlot]:
    """List free 네이버 예약 times of a bookable place on a date; empty on its closing day."""
    s = _spot(place_id)
    if s.category not in _BOOKABLE:
        raise ValueError(f"{s.name} does not take bookings")
    o, c, closed, _ = m.hours(s)
    if closed == m.weekday(date):
        return []
    taken = {b["time"] for b in _bookings() if (b["place_id"], b["date"], b["status"]) == (place_id, date, "confirmed")}
    times = [f"{h:02d}:00" for h in range(max(9, int(o[:2])), min(22, int(c[:2])))]
    return [{"place_id": place_id, "date": date, "time": t} for t in times
            if f"{date}T{t}" > NOW and t not in taken and rng("nv-slot", place_id, date, t).random() < 0.6]


@write
def reserve_place(place_id: str, date: str, time: str, people: int = 1, request: str = "") -> Receipt:
    """Book a free time slot with 네이버 예약; payment is at the place."""
    name = _spot(place_id).name
    if people < 1 or time not in {x["time"] for x in list_booking_slots(place_id, date)}:
        raise ValueError(f"{name} has no free slot at {date} {time}")
    bid = new_id("booking")
    _bookings().append({"id": bid, "place_id": place_id, "place_name": name, "date": date, "time": time, "people": people, "request": request, "status": "confirmed"})
    return receipt("booking", f"{name} {date} {time}, {people}명 예약", id=bid)


def list_bookings(status: Optional[Literal["confirmed", "completed", "canceled"]] = None) -> list[Booking]:
    """List the user's 네이버 예약 bookings, latest date first."""
    return sorted((b for b in _bookings() if status in (None, b["status"])), key=lambda b: b["date"] + b["time"], reverse=True)


@write
def cancel_booking(booking_id: str) -> Receipt:
    """Cancel a confirmed booking."""
    b = m.find(_bookings(), booking_id)
    if b["status"] != "confirmed":
        raise ValueError(f"booking is {b['status']}")
    b["status"] = "canceled"
    return receipt("booking", f"{b['place_name']} {b['date']} {b['time']} 예약 취소", id=booking_id)


def list_routes(destination: str, origin: str = "현재 위치", mode: Literal["transit", "subway", "bus", "car", "walk", "bike"] = "transit",
                departure_time: str = m.NOW_TIME, lat: Optional[float] = None, lng: Optional[float] = None, arrive_by: Optional[str] = None) -> list[Route]:
    """List routes to any place name or address, fastest first; pass lat and lng of the destination when a search result gave them, and arrive_by ("HH:MM") instead of departure_time to get there on time."""
    a, b = m.locate(origin), m.locate(destination, lat, lng)
    km = round(m.meters(a[2:], b[2:]) * 1.3 / 1000, 1)
    long_trip = km > 78
    if mode == "transit":
        options = m.transit_routes(a, b)
    elif mode == "subway":
        options = m.subway_routes(a, b)
    elif mode == "bus":
        options = [] if long_trip else m.bus_routes(a, b)
    elif mode == "car":
        options = [[m.leg("car", a[0], b[0], m.drive(a[2:], b[2:], arrive_by or departure_time)[1])]]
    else:
        minutes = m.walk(a[2:], b[2:])[1]
        options = [] if long_trip else [[m.leg(mode, a[0], b[0], minutes if mode == "walk" else max(1, minutes // 4))]]
    out = []
    for n, legs in enumerate(options, 1):
        minutes, kinds = sum(x["minutes"] for x in legs), {x["mode"] for x in legs}
        fare = (round(km * 160, -2) if "train" in kinds else 80000 if "flight" in kinds else
                m.subway_fare(legs) if "subway" in kinds else 1500 if "bus" in kinds else 0)
        start = m.later(arrive_by, -minutes) if arrive_by else departure_time
        out.append({"id": f"{mode}-{n}", "origin": a[0], "destination": b[0], "departure_time": start,
                    "arrival_time": m.later(start, minutes), "duration_minutes": minutes, "distance_km": km, "fare": int(fare),
                    "transfers": sum(x["mode"] == "transfer" for x in legs),
                    "transfer_stations": [x["start"] for x in legs if x["mode"] == "transfer"], "legs": legs})
    return sorted(out, key=lambda r: r["duration_minutes"])


def _recent() -> list[RecentDirections]:
    return state("naver_map.recent", [{"id": f"nd{n}", "destination": d, "mode": k, "started_at": t} for n, (d, k, t) in enumerate(_RECENT, 1)])


@write
def start_directions(destination: str, route_id: str) -> Receipt:
    """Start turn-by-turn directions on a route from list_routes."""
    mode, _, n = route_id.partition("-")
    if mode not in _MODES or not n.isdigit():
        raise ValueError(f"unknown route_id: {route_id}")
    name, did = m.locate(destination)[0], new_id("directions")
    _recent().insert(0, {"id": did, "destination": name, "mode": mode, "started_at": NOW})
    return receipt("directions", f"{name} 길안내 시작 (경로 {route_id})", id=did)


def list_recent_directions() -> list[RecentDirections]:
    """List recent destinations that the user started directions to, newest first."""
    return list(_recent()[:10])
