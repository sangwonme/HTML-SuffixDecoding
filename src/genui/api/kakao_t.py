"""카카오 택시: fare estimates, taxi calls and reservations, ride status and history, ratings, saved places and payment."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from . import _map as m
from ._core import NOW, TODAY, USER, Receipt, new_id, receipt, rng, state, write

TaxiType = Literal["일반", "블루", "벤티", "블랙"]
RideStatus = Literal["reserved", "on_the_way", "completed", "canceled"]


class TaxiOption(TypedDict):
    taxi_type: TaxiType
    seats: int
    origin: str
    destination: str
    distance_km: float
    estimated_fare: int
    pickup_minutes: int
    ride_minutes: int
    pickup_time: str
    arrival_time: str


class Ride(TypedDict):
    id: str
    status: RideStatus
    taxi_type: TaxiType
    origin: str
    destination: str
    date: str
    pickup_time: str
    arrival_time: str
    fare: int  # estimated until the ride is completed
    my_rating: Optional[int]


class RideDetail(Ride):
    distance_km: float
    ride_minutes: int
    pickup_minutes: Optional[int]  # until the taxi comes, for a taxi on the way
    driver: Optional[str]          # driver and car are None until a taxi is assigned
    driver_rating: Optional[float]
    car_model: Optional[str]
    plate: Optional[str]
    passenger: str
    message: str
    payment_method: str
    shared_with: list[str]
    lost_item_report: Optional[str]


class RideStatistics(TypedDict):
    month: str
    ride_count: int
    total_fare: int
    total_distance_km: float
    average_fare: int
    most_used_type: Optional[TaxiType]
    most_visited: Optional[str]


class SavedPlace(TypedDict):
    id: str
    label: str
    address: str


class PaymentMethod(TypedDict):
    id: str
    name: str
    is_default: bool


_TYPES = {"일반": (4, 1.0, 0), "블루": (4, 1.0, 3000), "벤티": (6, 1.4, 1000), "블랙": (4, 2.2, 2000)}  # seats, fare factor, call fee
_CARS = {"일반": ["중형 세단 (은색)", "중형 세단 (흰색)"], "블루": ["중형 세단 (파란색)"], "벤티": ["대형 승합차 (흰색)"], "블랙": ["고급 세단 (검은색)"]}
_HISTORY = [("일반", "홍대입구역", "집", "2026-12-12", "21:40", 5), ("블루", "집", "강남역", "2026-12-05", "17:10", None), ("일반", "코엑스", "집", "2026-12-02", "22:15", 4),
            ("벤티", "집", "김포공항", "2026-11-20", "06:30", 5), ("일반", "서울역", "집", "2026-11-14", "23:05", None), ("블랙", "집", "롯데월드타워", "2026-10-31", "18:00", 5)]
_PAYMENTS = [{"id": "kp1", "name": "카카오페이", "is_default": True}, {"id": "kp2", "name": "신한카드 (•••• 7715)", "is_default": False}, {"id": "kp3", "name": "직접 결제 (현금·카드)", "is_default": False}]


def _saved() -> list[SavedPlace]:
    return state("kakao_t.saved", [{"id": "ks1", "label": "집", "address": USER["home"]}, {"id": "ks2", "label": "학교", "address": "서울 서대문구 연세로 50"}])


def _locate(text: str, lat: Optional[float] = None, lng: Optional[float] = None):
    hit = next((p for p in _saved() if p["label"] == text.strip()), None)
    if hit and lat is None:
        return (hit["label"],) + m.locate(hit["address"])[1:]  # keep the label as the name
    return m.locate(text, lat, lng)


def _quote(a, b, kind: str, time: str):
    """(km, minutes, fare) for two located places."""
    if kind not in _TYPES:
        raise ValueError(f"unknown taxi_type: {kind}")
    km, minutes, _ = m.drive(a[2:], b[2:], time)
    _, factor, fee = _TYPES[kind]
    return km, minutes, round(((4800 + max(0, km - 1.6) * 763 + minutes * 60) * factor + fee) / 100) * 100


def estimate_taxis(destination: str, origin: str = "현재 위치", people: int = 1,
                   lat: Optional[float] = None, lng: Optional[float] = None) -> list[TaxiOption]:
    """Estimate fare, pickup and arrival time of each taxi type that seats the party, to any place name, address or saved place; lat and lng are the destination's."""
    a, b, out = _locate(origin), _locate(destination, lat, lng), []
    for kind, (seats, _, _) in _TYPES.items():
        if seats < people:
            continue
        wait = rng("taxi", a[0], kind).randint(2, 9)
        km, minutes, fare = _quote(a, b, kind, m.NOW_TIME)
        out.append({"taxi_type": kind, "seats": seats, "origin": a[0], "destination": b[0], "distance_km": km,
                    "estimated_fare": fare, "pickup_minutes": wait, "ride_minutes": minutes,
                    "pickup_time": m.later(m.NOW_TIME, wait), "arrival_time": m.later(m.NOW_TIME, wait + minutes)})
    return out


def _ride(rid: str, status: str, kind: str, a, b, date: str, time: str, rating: Optional[int] = None, passenger: str = USER["name"], message: str = "") -> RideDetail:
    km, minutes, fare = _quote(a, b, kind, time)
    r = rng("driver", rid, kind, date, time)
    ride = {"id": rid, "status": status, "taxi_type": kind, "origin": a[0], "destination": b[0], "date": date, "pickup_time": time, "arrival_time": m.later(time, minutes),
            "fare": fare, "my_rating": rating, "distance_km": km, "ride_minutes": minutes, "pickup_minutes": None, "driver": None, "driver_rating": None, "car_model": None,
            "plate": None, "passenger": passenger, "message": message, "payment_method": next(p["name"] for p in _payments() if p["is_default"]),
            "shared_with": [], "lost_item_report": None}
    if status != "reserved":
        ride.update(driver=r.choice("김이박최정") + "** 기사님", driver_rating=round(r.uniform(4.5, 5.0), 1), car_model=r.choice(_CARS[kind]),
                    plate=f"서울 {r.randint(30, 39)}{r.choice('바사아자')} {r.randint(10, 99)}**")
    return ride


def _rides() -> list[RideDetail]:
    home = ("집",) + m.locate("집")[1:]
    at = lambda text: home if text == "집" else m.locate(text)
    return state("kakao_t.rides", [_ride(f"kr{n}", "completed", k, at(a), at(b), d, t, s) for n, (k, a, b, d, t, s) in enumerate(_HISTORY, 1)])


@write
def call_taxi(destination: str, taxi_type: TaxiType = "일반", origin: str = "현재 위치", lat: Optional[float] = None, lng: Optional[float] = None,
              passenger: Optional[str] = None, message: str = "") -> Receipt:
    """Call a taxi now, for the user or another passenger, with a message to the driver; the fare is paid after the ride."""
    if any(r["status"] == "on_the_way" for r in _rides()):
        raise ValueError("a taxi is already on the way: cancel it first")
    a, b = _locate(origin), _locate(destination, lat, lng)
    wait, rid = rng("taxi", a[0], taxi_type).randint(2, 9), new_id("taxi")
    ride = _ride(rid, "on_the_way", taxi_type, a, b, TODAY, m.later(m.NOW_TIME, wait), None, passenger or USER["name"], message)
    _rides().append({**ride, "pickup_minutes": wait})
    return receipt("taxi", f"{a[0]} → {b[0]}, {taxi_type} 택시 호출", id=rid)


@write
def reserve_taxi(destination: str, date: str, time: str, taxi_type: TaxiType = "블루", origin: str = "현재 위치") -> Receipt:
    """Reserve a taxi for later; a driver is assigned before the pickup time."""
    time, a, b = m.future(date, time)[11:], _locate(origin), _locate(destination)
    ride = _ride(new_id("taxi"), "reserved", taxi_type, a, b, date, time)
    _rides().append(ride)
    return receipt("taxi", f"{date} {time} {a[0]} → {b[0]}, {taxi_type} 택시 예약, 예상 {ride['fare']:,}원", id=ride["id"])


def get_ride(ride_id: Optional[str] = None) -> RideDetail:
    """Get a ride with its driver, car and payment; without an id, the taxi on the way, else the latest ride."""
    if ride_id:
        return dict(m.find(_rides(), ride_id))
    rows = sorted(_rides(), key=lambda r: (r["status"] == "on_the_way", r["status"] == "reserved", r["date"] + r["pickup_time"]))
    return dict(rows[-1])


def list_rides(status: Optional[RideStatus] = None, month: Optional[str] = None) -> list[Ride]:
    """List rides, newest first, by status or month ("2026-12")."""
    rows = [{k: r[k] for k in ("id", "status", "taxi_type", "origin", "destination", "date", "pickup_time", "arrival_time", "fare", "my_rating")}
            for r in _rides() if status in (None, r["status"]) and r["date"].startswith(month or "")]
    return sorted(rows, key=lambda r: r["date"] + r["pickup_time"], reverse=True)[:12]


@write
def cancel_ride(ride_id: str) -> Receipt:
    """Cancel a taxi that is on the way or reserved."""
    r = m.find(_rides(), ride_id)
    if r["status"] not in ("on_the_way", "reserved"):
        raise ValueError(f"ride is {r['status']}")
    r.update(status="canceled", pickup_minutes=None)
    return receipt("taxi", f"{r['origin']} → {r['destination']} 택시 취소", id=ride_id)


@write
def share_ride(ride_id: str, contact: str) -> Receipt:
    """Send a safety message (안심메시지) with the car and arrival time of a taxi on the way to a friend."""
    r, name = m.find(_rides(), ride_id), m.friend(contact)
    if r["status"] != "on_the_way" or name in r["shared_with"]:
        raise ValueError(f"ride is {r['status']}" if r["status"] != "on_the_way" else f"already shared with {name}")
    r["shared_with"].append(name)
    return receipt("share", f"{name}에게 안심메시지: {r['plate']}, {r['destination']} {r['arrival_time']} 도착 예정", id=ride_id)


@write
def rate_ride(ride_id: str, rating: int) -> Receipt:
    """Rate a completed ride (1-5); it can be changed later."""
    r = m.find(_rides(), ride_id)
    if r["status"] != "completed" or not 1 <= rating <= 5:
        raise ValueError("only a completed ride can be rated, with 1-5")
    r["my_rating"] = rating
    return receipt("rating", f"{r['date']} {r['destination']} 별점 {rating}점", id=ride_id)


@write
def report_lost_item(ride_id: str, item: str) -> Receipt:
    """Report something left in the taxi of a completed ride; the driver is asked to call back."""
    r = m.find(_rides(), ride_id)
    if r["status"] != "completed" or not item.strip():
        raise ValueError("a report needs a completed ride and an item")
    r["lost_item_report"] = f"{item} (기사님 확인 중)"
    return receipt("lost", f"{r['date']} {r['origin']} → {r['destination']} 분실물 접수: {item}", id=ride_id)


def get_ride_statistics(month: str = TODAY[:7]) -> RideStatistics:
    """Get the number of completed rides, total fare and distance in a month ("2026-12")."""
    rows = [r for r in _rides() if r["status"] == "completed" and r["date"].startswith(month)]
    top = lambda key: max([r[key] for r in rows], key=[r[key] for r in rows].count) if rows else None
    total = sum(r["fare"] for r in rows)
    return {"month": month, "ride_count": len(rows), "total_fare": total, "total_distance_km": round(sum(r["distance_km"] for r in rows), 1),
            "average_fare": round(total / len(rows)) if rows else 0, "most_used_type": top("taxi_type"), "most_visited": top("destination")}


def list_saved_places() -> list[SavedPlace]:
    """List saved places (집, 학교); their labels work as origin and destination."""
    return list(_saved())


@write
def save_place(label: str, address: str) -> Receipt:
    """Save a place name or address under a label; an existing label gets the new address."""
    if not label.strip() or not address.strip():
        raise ValueError("label and address are required")
    hit = next((p for p in _saved() if p["label"] == label.strip()), None)
    if hit:
        hit["address"] = address
    else:
        hit = {"id": new_id("place"), "label": label.strip(), "address": address}
        _saved().append(hit)
    return receipt("place", f"{hit['label']} 저장: {address}", id=hit["id"])


@write
def remove_place(place_id: str) -> Receipt:
    """Remove a saved place."""
    p = m.find(_saved(), place_id)
    _saved().remove(p)
    return receipt("place", f"{p['label']} 삭제", id=place_id)


def _payments() -> list[PaymentMethod]:
    return state("kakao_t.payments", _PAYMENTS)


def list_payment_methods() -> list[PaymentMethod]:
    """List payment methods; new rides use the default one."""
    return list(_payments())


@write
def set_payment_method(payment_id: str) -> Receipt:
    """Set the default payment method for the next rides."""
    chosen = m.find(_payments(), payment_id)
    for p in _payments():
        p["is_default"] = p is chosen
    return receipt("payment", f"기본 결제 수단: {chosen['name']}", id=payment_id)
