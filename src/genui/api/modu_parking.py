"""모두의주차장: parking search, prepaid reservations, extension, reviews, saved lots and registered cars."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from . import _map as m
from ._core import NOW, TODAY, USER, Place, Receipt, new_id, receipt, rng, state, write

Status = Literal["upcoming", "in_use", "completed", "canceled"]


class ParkingLot(Place):
    distance_m: int
    walk_minutes: int
    price_per_hour: int
    total_price: int  # for the requested hours
    spaces_left: int
    spaces_total: int
    open_hours: str


class ParkingLotDetail(Place):
    open_hours: str
    price_per_hour: int
    day_max_price: int
    spaces_left: int  # now
    spaces_total: int
    height_limit_m: float
    ev_charger: bool
    covered: bool
    rating: float
    phone: str
    saved: bool
    image_url: str


class Reservation(TypedDict):
    id: str
    parking_lot_id: str
    parking_lot_name: str
    date: str
    start_time: str
    end_time: str
    hours: int
    price: int
    plate: str
    status: Status


class Review(TypedDict):
    id: str
    parking_lot_name: str
    author: str
    rating: int
    text: str
    date: str


class Vehicle(TypedDict):
    id: str
    plate: str  # middle digits masked
    model: str
    is_default: bool


class MonthlyPass(TypedDict):
    id: str
    parking_lot_id: str
    parking_lot_name: str
    use_time: str
    price_per_month: int
    passes_left: int


class OwnedPass(TypedDict):
    id: str
    parking_lot_name: str
    use_time: str
    start_date: str
    end_date: str
    price: int
    plate: str


_KINDS = ["공영주차장", "타워주차장", "지하주차장", "빌딩주차장", "노외주차장", "24시주차장"]
_REVIEWS = [("주차왕", 5, "입구가 넓고 찾기 쉬워요."), ("초보운전", 4, "자리가 넉넉해요. 통로가 조금 좁아요."), ("주말나들이", 4, "예약하고 바로 들어갔어요."),
            ("빨간모자", 3, "주말 오후에는 나가는 줄이 길어요."), ("느린거북이", 5, "관리하는 분이 친절해요.")]
_VEHICLES = [{"id": "mv1", "plate": "12가 34**", "model": "패밀리 세단", "is_default": True}]
_RESERVATIONS = [("pk0-신촌역", "2026-12-16", "09:00", 3), ("pk5-코엑스", "2026-12-20", "13:00", 3),
                 ("pk1-홍대입구역", "2026-12-05", "14:00", 2), ("pk3-강남역", "2026-11-21", "19:00", 2)]


def _lot(lot_id: str):
    """(name, price per hour, total spaces) of "pk<n>-<place>"."""
    head, _, near = lot_id.partition("-")
    if not near or head not in {f"pk{n}" for n in range(len(_KINDS))}:
        raise ValueError(f"unknown parking_lot_id: {lot_id}")
    r, kind = rng("lot", lot_id), _KINDS[int(head[2:])]
    return f"{near} {kind}", r.randrange(1200, 2500, 300) if kind == "공영주차장" else r.randrange(3000, 7000, 500), r.randrange(20, 240, 10)


def _price(lot_id: str, hours: int) -> int:
    return _lot(lot_id)[1] * min(hours, 8)  # the day maximum is 8 hours


def _open_hours(lot_id: str) -> str:
    return "00:00-24:00" if int(lot_id[2]) % 2 else "06:00-23:00"


def _is_open(lot_id: str, time: str, hours: int) -> bool:
    o, c = _open_hours(lot_id).split("-")
    start = int(time[:2]) * 60 + int(time[3:])
    return c == "24:00" or (o <= time and start + hours * 60 <= 23 * 60)


def _check(date: str, time: str, hours: int) -> str:
    time = m.future(date, time)[11:]
    if not 1 <= hours <= 24:
        raise ValueError("hours must be 1-24")
    return time


def _span(date: str, time: str, hours: int):
    start = m.datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M")
    return start, start + m.timedelta(hours=hours)


def _spaces(lot_id: str, date: str, time: str, hours: int) -> int:
    start, end = _span(date, time, hours)
    mine = sum(r["status"] == "reserved" and a < end and start < b for r in _rows() if r["parking_lot_id"] == lot_id
               for a, b in [_span(r["date"], r["start_time"], r["hours"])])
    return max(0, rng("free", lot_id, date, time).randint(0, _lot(lot_id)[2] // 3) - mine)


def _place(lot_id: str, at=None) -> Place:
    """The lot as a Place; `at` is the located place it belongs to."""
    name, near = _lot(lot_id)[0], lot_id.partition("-")[2]
    at, r = at or m.locate(near), rng("at", lot_id)
    la, ln = (round(c + r.choice((-1, 1)) * r.uniform(0.0006, 0.0035), 4) for c in at[2:])
    return {"id": lot_id, "name": name, "category": _KINDS[int(lot_id[2])], "address": f"{m.area(la, ln)} {near} 인근 {r.randint(1, 90)}", "lat": la, "lng": ln}


def search_parking_lots(near: str, date: str = TODAY, start_time: str = m.NOW_TIME, hours: int = 2,
                        sort: Literal["distance", "price", "spaces"] = "distance", max_price: Optional[int] = None,
                        lat: Optional[float] = None, lng: Optional[float] = None) -> list[ParkingLot]:
    """Search parking lots near any place name or address with free spaces at a time; max_price is the total for the hours."""
    start_time, place, out = _check(date, start_time, hours), m.locate(near, lat, lng), []
    for n in range(len(_KINDS)):
        i = f"pk{n}-{place[0]}"
        if not _is_open(i, start_time, hours):
            continue
        p = _place(i, place)
        dist, mins = m.walk(place[2:], (p["lat"], p["lng"]))
        out.append({**p, "distance_m": dist, "walk_minutes": mins, "price_per_hour": _lot(i)[1], "total_price": _price(i, hours),
                    "spaces_left": _spaces(i, date, start_time, hours), "spaces_total": _lot(i)[2], "open_hours": _open_hours(i)})
    key = {"distance": lambda p: p["distance_m"], "price": lambda p: p["total_price"], "spaces": lambda p: -p["spaces_left"]}[sort]
    return sorted((p for p in out if p["spaces_left"] and (max_price is None or p["total_price"] <= max_price)), key=key)


def get_parking_lot(parking_lot_id: str) -> ParkingLotDetail:
    """Get a parking lot's hours, day maximum price, height limit, EV charger, phone and free spaces now."""
    _, price, total = _lot(parking_lot_id)
    r, kind = rng("lot-detail", parking_lot_id), _KINDS[int(parking_lot_id[2])]
    return {**_place(parking_lot_id), "open_hours": _open_hours(parking_lot_id), "price_per_hour": price, "day_max_price": _price(parking_lot_id, 24),
            "spaces_left": _spaces(parking_lot_id, TODAY, m.NOW_TIME, 1), "spaces_total": total, "height_limit_m": r.choice([2.1, 2.3]) if kind in ("지하주차장", "타워주차장", "빌딩주차장") else 3.5,
            "ev_charger": r.random() < 0.5, "covered": kind in ("지하주차장", "타워주차장", "빌딩주차장"), "rating": round(r.uniform(3.7, 4.8), 1),
            "phone": f"02-0000-{r.randint(1000, 9999)}", "saved": parking_lot_id in _saved(), "image_url": f"/img/modu_parking/{parking_lot_id.replace(' ', '-')}.jpg"}


def _rows() -> list[dict]:
    """Stored status is reserved or canceled; the rest follows from the clock."""
    return state("modu_parking.reservations", [
        {"id": f"mr{n}", "parking_lot_id": i, "date": d, "start_time": t, "hours": h, "plate": _VEHICLES[0]["plate"], "status": "reserved"}
        for n, (i, d, t, h) in enumerate(_RESERVATIONS, 1)])


def _status(r: dict) -> Status:
    if r["status"] == "canceled":
        return "canceled"
    now = m.datetime.strptime(NOW, "%Y-%m-%dT%H:%M")
    start, end = _span(r["date"], r["start_time"], r["hours"])
    return "completed" if end <= now else "in_use" if start < now else "upcoming"


def _vehicles() -> list[Vehicle]:
    return state("modu_parking.vehicles", _VEHICLES)


@write
def reserve_parking(parking_lot_id: str, date: str, start_time: str, hours: int, vehicle_id: Optional[str] = None) -> Receipt:
    """Reserve a parking space for the default or another registered car; the user approves the prepayment in 모두의주차장."""
    start_time, name = _check(date, start_time, hours), _lot(parking_lot_id)[0]
    if not _is_open(parking_lot_id, start_time, hours) or not _spaces(parking_lot_id, date, start_time, hours):
        raise ValueError(f"{name} has no space for {hours} hours from {date} {start_time}")
    cars = _vehicles()
    car = m.find(cars, vehicle_id) if vehicle_id else next((v for v in cars if v["is_default"]), None)
    if not car:
        raise ValueError("register a vehicle first")
    rid = new_id("parking")
    _rows().append({"id": rid, "parking_lot_id": parking_lot_id, "date": date, "start_time": start_time, "hours": hours, "plate": car["plate"], "status": "reserved"})
    return receipt("parking", f"{name} {date} {start_time}부터 {hours}시간, {car['plate']}, {_price(parking_lot_id, hours):,}원", handoff="modu_parking", id=rid)


def list_reservations(status: Optional[Status] = None) -> list[Reservation]:
    """List parking reservations and past use, latest first."""
    out = [{"id": r["id"], "parking_lot_id": r["parking_lot_id"], "parking_lot_name": _lot(r["parking_lot_id"])[0], "date": r["date"], "start_time": r["start_time"],
            "end_time": m.later(r["start_time"], r["hours"] * 60), "hours": r["hours"], "price": _price(r["parking_lot_id"], r["hours"]), "plate": r["plate"], "status": _status(r)}
           for r in _rows()]
    return sorted((r for r in out if status in (None, r["status"])), key=lambda r: r["date"] + r["start_time"], reverse=True)


@write
def extend_parking(reservation_id: str, extra_hours: int) -> Receipt:
    """Extend a reservation that is upcoming or in use; the user approves the extra payment."""
    r = m.find(_rows(), reservation_id)
    total = r["hours"] + extra_hours
    if _status(r) not in ("upcoming", "in_use"):
        raise ValueError(f"reservation is {_status(r)}")
    if extra_hours < 1 or total > 24 or not _is_open(r["parking_lot_id"], r["start_time"], total):
        raise ValueError(f"cannot extend by {extra_hours} hours (open {_open_hours(r['parking_lot_id'])})")
    extra = _price(r["parking_lot_id"], total) - _price(r["parking_lot_id"], r["hours"])
    r["hours"] = total
    return receipt("parking", f"{_lot(r['parking_lot_id'])[0]} {extra_hours}시간 연장, {m.later(r['start_time'], total * 60)}까지, {extra:,}원", handoff="modu_parking", id=reservation_id)


@write
def cancel_reservation(reservation_id: str) -> Receipt:
    """Cancel an upcoming reservation with a full refund."""
    r = m.find(_rows(), reservation_id)
    if _status(r) != "upcoming":
        raise ValueError(f"reservation is {_status(r)}")
    r["status"] = "canceled"
    return receipt("parking", f"{_lot(r['parking_lot_id'])[0]} {r['date']} {r['start_time']} 예약 취소, {_price(r['parking_lot_id'], r['hours']):,}원 환불", id=reservation_id)


def list_reviews(parking_lot_id: str) -> list[Review]:
    """List user reviews of a parking lot, newest first."""
    name, g = _lot(parking_lot_id)[0], rng("mp-review", parking_lot_id)
    seed = [{"id": f"{parking_lot_id}-v{n}", "parking_lot_name": name, "author": a, "rating": s, "text": t, "date": f"2026-{12 - n:02d}-{g.randint(1, 28):02d}"}
            for n, (a, s, t) in enumerate(g.sample(_REVIEWS, 3), 1)]
    return [v for v in state("modu_parking.my_reviews", []) if v["parking_lot_name"] == name][::-1] + seed


@write
def post_review(reservation_id: str, rating: int, text: str) -> Receipt:
    """Review a parking lot after using it (rating 1-5)."""
    r = m.find(_rows(), reservation_id)
    m.stars(rating, text)
    if _status(r) != "completed":
        raise ValueError(f"reservation is {_status(r)}")
    name, vid = _lot(r["parking_lot_id"])[0], new_id("review")
    state("modu_parking.my_reviews", []).append({"id": vid, "parking_lot_name": name, "author": USER["name"], "rating": rating, "text": text, "date": TODAY})
    return receipt("review", f"{name} 리뷰 {rating}점: {text}", id=vid)


def _saved() -> list[str]:
    return state("modu_parking.saved", ["pk0-신촌역", "pk5-코엑스"])


def list_saved_lots() -> list[ParkingLotDetail]:
    """List saved parking lots with their free spaces now."""
    return [get_parking_lot(i) for i in _saved()]


@write
def save_parking_lot(parking_lot_id: str, saved: bool = True) -> Receipt:
    """Save a parking lot, or remove it from the saved list with saved=False."""
    name, ids = _lot(parking_lot_id)[0], _saved()
    if parking_lot_id in ids:
        ids.remove(parking_lot_id)
    elif not saved:
        raise ValueError(f"not saved: {name}")
    if saved:
        ids.insert(0, parking_lot_id)
    return receipt("saved", f"{name} {'저장' if saved else '저장 해제'}", id=parking_lot_id)


def list_vehicles() -> list[Vehicle]:
    """List the registered cars; reservations use the default one."""
    return list(_vehicles())


@write
def register_vehicle(plate: str, model: str = "", is_default: bool = False) -> Receipt:
    """Register a car by its number plate ("34나 5678")."""
    plate = plate.replace(" ", "")
    if not (plate[-4:].isdigit() and plate[:2].isdigit() and not plate[-5].isdigit() and 7 <= len(plate) <= 8):
        raise ValueError(f"not a number plate: {plate}")
    cars, vid = _vehicles(), new_id("vehicle")
    if is_default:
        for v in cars:
            v["is_default"] = False
    masked = f"{plate[:-4]} {plate[-4:-2]}**"
    cars.append({"id": vid, "plate": masked, "model": model, "is_default": is_default or not cars})
    return receipt("vehicle", f"차량 등록: {masked} {model}".strip(), id=vid)


@write
def remove_vehicle(vehicle_id: str) -> Receipt:
    """Remove a registered car; the next one becomes the default."""
    cars = _vehicles()
    v = m.find(cars, vehicle_id)
    cars.remove(v)
    if v["is_default"] and cars:
        cars[0]["is_default"] = True
    return receipt("vehicle", f"차량 삭제: {v['plate']}", id=vehicle_id)


def _pass(lot_id: str) -> MonthlyPass:
    name, price, _ = _lot(lot_id)
    night = int(lot_id[2]) % 3 == 1  # only lots that are open all night
    return {"id": f"mp-{lot_id}", "parking_lot_id": lot_id, "parking_lot_name": name, "use_time": "평일 18:00-09:00, 주말 종일" if night else f"매일 {_open_hours(lot_id)}",
            "price_per_month": round(price * (28 if night else 45) / 1000) * 1000, "passes_left": rng("pass", lot_id).randint(0, 6)}


def search_monthly_passes(near: str, max_price: Optional[int] = None) -> list[MonthlyPass]:
    """Search monthly parking passes (월주차) near a place, cheapest first."""
    out = [_pass(f"pk{n}-{m.locate(near)[0]}") for n in range(len(_KINDS))]
    return sorted((p for p in out if p["passes_left"] and (max_price is None or p["price_per_month"] <= max_price)), key=lambda p: p["price_per_month"])


@write
def order_monthly_pass(pass_id: str, start_date: str) -> Receipt:
    """Buy a monthly pass for the default car from a date; the user approves the payment in 모두의주차장."""
    p, car = _pass(pass_id[3:] if pass_id.startswith("mp-") else ""), next((v for v in _vehicles() if v["is_default"]), None)
    m.future(start_date, "23:59")
    if not p["passes_left"] or not car:
        raise ValueError("no pass left" if car else "register a vehicle first")
    end = (m.datetime.strptime(start_date, "%Y-%m-%d") + m.timedelta(days=29)).strftime("%Y-%m-%d")
    oid = new_id("pass")
    state("modu_parking.passes", []).append({"id": oid, "parking_lot_name": p["parking_lot_name"], "use_time": p["use_time"], "start_date": start_date,
                                             "end_date": end, "price": p["price_per_month"], "plate": car["plate"]})
    return receipt("pass", f"{p['parking_lot_name']} 월주차 {start_date}~{end}, {p['price_per_month']:,}원", handoff="modu_parking", id=oid)


def list_monthly_passes() -> list[OwnedPass]:
    """List the monthly passes the user bought."""
    return list(state("modu_parking.passes", []))
