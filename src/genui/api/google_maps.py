"""Google Maps: places, reviews, popular times, saved lists, directions, timeline and location sharing, in English."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from . import _map as m
from . import catchtable
from ._core import NOW, TODAY, USER, Place, Receipt, new_id, receipt, rng, state, write

Mode = Literal["walking", "bicycling", "driving", "transit"]
Day = Literal["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


class NearbyPlace(Place):
    distance_m: int
    walk_minutes: int
    rating: float
    open_now: bool


class PlaceDetail(NearbyPlace):
    review_count: int
    open_time: str
    close_time: str
    closed_on: Optional[Day]
    phone: str
    price_level: Optional[int]  # 1-4, for food and hotels
    nearest_station: str
    station_walk_minutes: int
    wheelchair_accessible: bool
    saved_in: Optional[str]  # list name
    image_url: str


class HourLevel(TypedDict):
    time: str
    percent: int


class PopularTimes(TypedDict):
    place_name: str
    day: Day
    busiest_time: Optional[str]  # None when closed that day
    quietest_time: Optional[str]
    now_percent: Optional[int]   # live, only for today while open
    typical_visit_minutes: int
    hours: list[HourLevel]


class Review(TypedDict):
    id: str
    place_name: str
    author: str
    rating: int
    text: str
    date: str


class SavedPlace(Place):
    list_name: str
    note: str


class Directions(TypedDict):
    origin: str
    destination: str
    mode: Mode
    distance_m: int
    duration_minutes: int
    departure_time: str
    arrival_time: str
    steps: list[str]


class ModeTime(TypedDict):
    mode: Mode
    duration_minutes: int
    arrival_time: str
    distance_m: int
    summary: str


class CurrentLocation(TypedDict):
    address: str
    lat: float
    lng: float
    nearest_station: str
    station_walk_minutes: int
    as_of: str


class Visit(TypedDict):
    date: str
    place: str
    arrived_at: str
    left_at: Optional[str]  # None: stayed there
    travel_mode: Optional[Mode]
    travel_minutes: int


class LocationShare(TypedDict):
    id: str
    contact: str
    started_at: str
    ends_at: str


_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
_ROADLESS = "no road between Jeju and the mainland"
_REVIEWS = [("Map Wanderer", 5, "Clean, friendly and easy to find."), ("Sunday Stroller", 4, "Nice place, but it gets busy on weekends."), ("Quiet Corner", 5, "I would come back any time."),
            ("Lost Again", 3, "Fine overall. The entrance is a little hard to spot."), ("Local Guide J", 4, "Good value and a helpful staff.")]
_SAVED = [("Gyeongbokgung Palace", "Want to go", "Go with Caitlin"), ("Chorok Kitchen", "Favorites", "Great vegetable rice bowl"), ("N Seoul Tower", "Want to go", "Night view"),
          ("Focus Study Cafe Sinchon", "Study spots", "")]
_PRICE_LEVELS = {"카페": 1, "빵집": 1, "음식점": 2, "한식": 2, "양식": 2, "일식": 3, "멕시칸": 2, "채식": 2, "고기구이": 3, "호텔": 2}


def _id(s: m.Spot) -> str:
    """A short id for a known place; made-up branches carry their name."""
    key = s.name if s.name in m.OTHER else s.en
    return f"gm-{rng('gm', key).randrange(10**6):06d}" if s.name in m.CATALOG else f"gm-{s.name}"


_BY_ID = {_id(s): s for s in m.CATALOG.values()}


def _spot(place_id: str) -> m.Spot:
    if place_id in _BY_ID:
        return _BY_ID[place_id]
    if not place_id.startswith("gm-"):
        raise ValueError(f"unknown place_id: {place_id}")
    return m.spot(place_id[3:])


def _english(name: str) -> str:
    if name.endswith("호선") or name in m.LINES_EN:
        return m.LINES_EN.get(name) or f"Line {name[:-2]}"
    if name[:-1] in m.TRANSFERS_EN:
        return f"{m.TRANSFERS_EN[name[:-1]]} Station"
    return "current location" if name == "현재 위치" else (m.known(name) or (name, name))[1]


def _place(s: m.Spot) -> Place:
    return {"id": _id(s), "name": s.en, "category": m.category_en(s), "address": m.address_en(s), "lat": s.lat, "lng": s.lng}


def _nearby(s: m.Spot, dist: int) -> NearbyPlace:
    r = rng("gm", s.name if s.name in m.OTHER else s.en)
    r.randrange(10**6)  # already used for the id
    return {**_place(s), "distance_m": dist, "walk_minutes": m.walk_minutes(dist), "rating": round(r.uniform(3.6, 4.9), 1), "open_now": m.is_open(s)}


def search_places(query: str, near: str = "current location", sort: Literal["distance", "rating"] = "distance",
                  open_now: bool = False) -> list[NearbyPlace]:
    """Search places near a location by type ("subway station", "cafe", "pharmacy"), brand or name."""
    rows = [_nearby(s, dist) for s, dist in m.search_spots(query, near, english=True)]
    return sorted((p for p in rows if p["open_now"] or not open_now), key=lambda p: p["distance_m"] if sort == "distance" else -p["rating"])


def get_place(place_id: str) -> PlaceDetail:
    """Get a place's hours, phone, price level, accessibility and saved list; distance is from the user."""
    s = _spot(place_id)
    o, c, closed, phone = m.hours(s)
    _, station, _, minutes = m.nearest_station(s.lat, s.lng)
    r = rng("gm-detail", s.en)
    return {**_nearby(s, m.walk((USER["lat"], USER["lng"]), (s.lat, s.lng))[0]), "review_count": r.randint(30, 2500) + sum(v["place_name"] == s.en for v in _mine()), "open_time": o, "close_time": c,
            "closed_on": None if closed == "연중무휴" else _DAYS[m.DAYS.index(closed)], "phone": phone, "price_level": _PRICE_LEVELS.get(s.category),
            "nearest_station": station, "station_walk_minutes": minutes, "wheelchair_accessible": r.random() < 0.7,
            "saved_in": next((x["list_name"] for x in _saved() if x["place_id"] == place_id), None), "image_url": f"/img/google_maps/{s.en.replace(' ', '-')}.jpg"}


def get_popular_times(place_id: str, day: Optional[Day] = None) -> PopularTimes:
    """Get how busy a place is hour by hour on a weekday (today by default), and live now."""
    s, today = _spot(place_id), _DAYS[m.DAYS.index(m.weekday(TODAY))]
    day = day or today
    if day not in _DAYS:
        raise ValueError(f"unknown day: {day}")
    o, c, closed, _ = m.hours(s)
    r, hours = rng("gm-busy", s.en, day), []
    if closed == "연중무휴" or _DAYS[m.DAYS.index(closed)] != day:
        for h in range(max(6, int(o[:2])), min(24, int(c[:2]))):
            peak = max(0, 40 - 12 * abs(h - 12)) + max(0, 45 - 10 * abs(h - 18)) + (12 if day in _DAYS[5:] else 0)
            hours.append({"time": f"{h:02d}:00", "percent": min(100, peak + r.randint(8, 25))})
    by = sorted(hours, key=lambda x: x["percent"])
    live = next((x["percent"] for x in hours if x["time"] == NOW[11:13] + ":00"), None) if day == today and m.is_open(s) else None
    return {"place_name": s.en, "day": day, "busiest_time": by[-1]["time"] if by else None, "quietest_time": by[0]["time"] if by else None,
            "now_percent": live, "typical_visit_minutes": rng("gm-stay", s.en).choice([20, 30, 45, 60, 90]), "hours": hours}


def _mine() -> list[Review]:
    return state("google_maps.my_reviews", [])


def list_reviews(place_id: str, sort: Literal["newest", "highest", "lowest"] = "newest") -> list[Review]:
    """List reviews of a place; the user's own come with author Minseo."""
    name, g = _spot(place_id).en, rng("gm-review", place_id)
    seed = [{"id": f"gmr{n}-{place_id[3:]}", "place_name": name, "author": a, "rating": s, "text": t, "date": f"2026-{12 - n:02d}-{g.randint(1, 28):02d}"}
            for n, (a, s, t) in enumerate(g.sample(_REVIEWS, 4), 1)]
    rows = [v for v in _mine() if v["place_name"] == name][::-1] + seed
    return rows if sort == "newest" else sorted(rows, key=lambda v: v["rating"], reverse=sort == "highest")


@write
def post_review(place_id: str, rating: int, text: str) -> Receipt:
    """Post a public review of a place (rating 1-5)."""
    name = _spot(place_id).en
    m.stars(rating, text)
    vid = new_id("review")
    _mine().append({"id": vid, "place_name": name, "author": USER["name"], "rating": rating, "text": text, "date": TODAY})
    return receipt("review", f"{rating}-star review of {name}: {text}", id=vid)


@write
def delete_review(review_id: str) -> Receipt:
    """Delete one of the user's own reviews."""
    v = m.find(_mine(), review_id)
    _mine().remove(v)
    return receipt("review", f"Review of {v['place_name']} deleted", id=review_id)


def _saved() -> list[dict]:
    return state("google_maps.saved", [{"place_id": _id(m.spot(n)), "list_name": ls, "note": note} for n, ls, note in _SAVED])


def list_saved_places(list_name: Optional[str] = None) -> list[SavedPlace]:
    """List saved places, newest first, or those in one list (Favorites, Want to go, Study spots)."""
    return [{**_place(_spot(x["place_id"])), "list_name": x["list_name"], "note": x["note"]} for x in _saved() if (list_name or x["list_name"]).lower() == x["list_name"].lower()]


@write
def save_place(place_id: str, list_name: str = "Favorites", note: str = "") -> Receipt:
    """Save a place to a list with a note; a new list name creates the list, and a saved place moves to it."""
    s, rows = _spot(place_id), _saved()
    rows[:] = [{"place_id": place_id, "list_name": list_name, "note": note}] + [x for x in rows if x["place_id"] != place_id]
    return receipt("saved", f"{s.en} saved to {list_name}", id=place_id)


@write
def unsave_place(place_id: str) -> Receipt:
    """Remove a place from the saved lists."""
    hit = next((x for x in _saved() if x["place_id"] == place_id), None)
    if not hit:
        raise ValueError(f"not a saved place: {place_id}")
    _saved().remove(hit)
    return receipt("saved", f"{_spot(place_id).en} removed from {hit['list_name']}", id=place_id)


def get_directions(destination: str, origin: str = "current location", mode: Mode = "walking", departure_time: str = m.NOW_TIME,
                   lat: Optional[float] = None, lng: Optional[float] = None) -> Directions:
    """Get directions to any place name or address; pass lat and lng of the destination when a search result gave them."""
    a, b = m.locate(origin), m.locate(destination, lat, lng)
    dist, minutes = m.walk(a[2:], b[2:])
    if mode == "driving":
        km, minutes, _ = m.drive(a[2:], b[2:], departure_time)
        dist = round(km * 1000)
    elif mode == "bicycling":
        minutes = max(1, minutes // 4)
    if mode != "transit" and m.over_sea(a[2:], b[2:]):
        raise ValueError(_ROADLESS)
    north, east = b[2] - a[2], b[3] - a[3]
    way = ("north" if north > 0 else "south") if abs(north) > abs(east) else ("east" if east > 0 else "west")
    side = "right" if rng("turn", a[1], b[1]).random() < 0.5 else "left"
    steps = [f"Head {way} for {dist // 2} m", f"Turn {side} and continue for {dist - dist // 2} m", f"Arrive at {b[1]}"]
    if mode == "transit":
        legs = m.transit_routes(a, b)[0]
        minutes = sum(x["minutes"] for x in legs)
        steps = [f"{x['mode'].capitalize()} {_english(x['line']) + ' ' if x['line'] else ''}from {_english(x['start'])} to {_english(x['end'])} ({x['minutes']} min)"
                 if x["mode"] != "transfer" else f"Transfer at {_english(x['start'])} ({x['minutes']} min)" for x in legs]
    return {"origin": a[1], "destination": b[1], "mode": mode, "distance_m": dist, "duration_minutes": minutes,
            "departure_time": departure_time, "arrival_time": m.later(departure_time, minutes), "steps": steps}


def compare_travel_modes(destination: str, origin: str = "current location", departure_time: str = m.NOW_TIME) -> list[ModeTime]:
    """Compare walking, cycling, driving and transit to a place, fastest first."""
    out = []
    for mode in ("walking", "bicycling", "driving", "transit"):
        if mode != "transit" and m.over_sea(m.locate(origin)[2:], m.locate(destination)[2:]):
            continue
        d = get_directions(destination, origin, mode, departure_time)
        out.append({"mode": mode, "duration_minutes": d["duration_minutes"], "arrival_time": d["arrival_time"], "distance_m": d["distance_m"],
                    "summary": " > ".join(d["steps"]) if mode == "transit" else f"{d['distance_m'] / 1000:.1f} km"})
    return sorted(out, key=lambda x: x["duration_minutes"])


@write
def start_navigation(destination: str, mode: Mode = "walking") -> Receipt:
    """Start turn-by-turn navigation."""
    return receipt("navigation", f"Navigation to {m.locate(destination)[1]} started ({mode})")


def get_current_location() -> CurrentLocation:
    """Get where the user is now: address, coordinates and the nearest station."""
    _, station, _, minutes = m.nearest_station(USER["lat"], USER["lng"])
    return {"address": "100 Sinchon-ro, Mapo-gu, Seoul", "lat": USER["lat"], "lng": USER["lng"], "nearest_station": station, "station_walk_minutes": minutes, "as_of": NOW}


def _trip(a: str, b: str):
    """(mode, minutes): on foot when near, else by transit."""
    walk = get_directions(b, a)["duration_minutes"]
    return ("walking", walk) if walk <= 25 else ("transit", get_directions(b, a, "transit")["duration_minutes"])


def list_timeline(date: str = TODAY) -> list[Visit]:
    """List the places the user visited on a day (today or earlier), with arrival, stay and travel."""
    if date > TODAY:
        raise ValueError(f"{date} is in the future")
    day, r = m.weekday(date), rng("timeline", date)
    pool = [s.en for s in m.CATALOG.values() if s.category in ("카페", "명소", "공원", "영화관") and m.meters((USER["lat"], USER["lng"]), (s.lat, s.lng)) < 4000]
    ate = [(x["time"], m.spot(x["restaurant_name"]).en) for x in catchtable.list_reservations(status="visited") if x["date"] == date]
    if date == TODAY:
        plan = []
    elif day in m.DAYS[5:]:
        plan = [(t, p, 80) for t, p in ate] or [("13:30", r.choice(pool), r.randrange(60, 150, 10))]
    else:
        plan = [("08:40", "School", 415 if day not in ("월요일", "수요일") else 625)] + [(t, p, 80) for t, p in ate]  # practice until 19:00 on Monday and Wednesday
    out = [{"date": date, "place": "Home", "arrived_at": "00:00", "left_at": None, "travel_mode": None, "travel_minutes": 0}]
    for arrive, place, stay in plan:
        mode, minutes = _trip(out[-1]["place"], place)
        out[-1]["left_at"] = m.later(arrive, -minutes)
        out.append({"date": date, "place": place, "arrived_at": arrive, "left_at": m.later(arrive, stay), "travel_mode": mode, "travel_minutes": minutes})
    if plan:
        mode, minutes = _trip(out[-1]["place"], "Home")
        out.append({"date": date, "place": "Home", "arrived_at": m.later(out[-1]["left_at"], minutes), "left_at": None, "travel_mode": mode, "travel_minutes": minutes})
    return out


def _shares() -> list[LocationShare]:
    return state("google_maps.shares", [])


@write
def share_location(contact: str, minutes: int = 60) -> Receipt:
    """Share the user's live location with a friend for some minutes (up to 24 hours)."""
    name = m.friend(contact)
    if not 5 <= minutes <= 1440:
        raise ValueError("minutes must be 5-1440")
    if any(s["contact"] == name for s in _shares()):
        raise ValueError(f"already sharing with {name}")
    sid, ends = new_id("share"), (m.datetime.strptime(NOW, "%Y-%m-%dT%H:%M") + m.timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M")
    _shares().append({"id": sid, "contact": name, "started_at": NOW, "ends_at": ends})
    return receipt("share", f"Live location shared with {name} until {ends[11:]}", id=sid)


def list_location_shares() -> list[LocationShare]:
    """List who can see the user's live location now, and until when."""
    return list(_shares())


@write
def stop_location_share(share_id: str) -> Receipt:
    """Stop sharing the live location with a friend."""
    s = m.find(_shares(), share_id)
    _shares().remove(s)
    return receipt("share", f"Stopped sharing location with {s['contact']}", id=share_id)
