"""캐치테이블: restaurant search, reservations, waiting list, saved restaurants and reviews."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from ._core import TODAY, USER, Place, Receipt, new_id, receipt, rng, state, write


class Restaurant(Place):
    rating: float
    price_per_person: int


class RestaurantDetail(Restaurant):
    phone: str
    open_time: str
    close_time: str
    closed_on: str
    parking: bool
    description: str
    image_url: str


class MenuItem(TypedDict):
    name: str
    price: int
    is_signature: bool


class Review(TypedDict):
    id: str
    restaurant_name: str
    author: str
    rating: int
    text: str
    date: str


class TimeSlot(TypedDict):
    restaurant_id: str
    date: str
    time: str
    seats_left: int


class Reservation(TypedDict):
    id: str
    restaurant_id: str
    restaurant_name: str
    date: str
    time: str
    people: int
    status: Literal["confirmed", "visited", "canceled"]


class Waiting(TypedDict):
    id: str
    restaurant_id: str
    restaurant_name: str
    people: int
    teams_ahead: int
    estimated_minutes: int


_RESTAURANTS = [  # id, name, category, area, address, lat, lng, rating, price per person
    ("ct1", "온기식당", "한식", "강남", "서울 강남구 테헤란로 12", 37.4985, 127.0290, 4.6, 18000),
    ("ct2", "파스타공방", "양식", "강남", "서울 강남구 강남대로 94길 8", 37.5002, 127.0271, 4.4, 24000),
    ("ct3", "스시마루", "일식", "강남", "서울 강남구 역삼로 30", 37.4969, 127.0334, 4.8, 65000),
    ("ct6", "우동한그릇", "일식", "강남", "서울 강남구 강남대로 98길 14", 37.5011, 127.0279, 4.3, 12000),
    ("ct7", "타코정류장", "멕시칸", "강남", "서울 강남구 봉은사로 6길 21", 37.5036, 127.0262, 4.5, 15000),
    ("ct4", "초록부엌", "채식", "홍대", "서울 마포구 와우산로 77", 37.5526, 126.9238, 4.5, 16000),
    ("ct5", "연남화로", "고기구이", "홍대", "서울 마포구 동교로 201", 37.5610, 126.9250, 4.7, 29000),
]
_MENUS = {  # category -> (dish, share of the price per person)
    "한식": [("제철 반상", 1.0), ("된장찌개 정식", 0.7), ("보쌈 한 접시", 1.6)],
    "양식": [("트러플 크림 파스타", 1.0), ("토마토 바질 파스타", 0.8), ("시저 샐러드", 0.6)],
    "일식": [("오늘의 추천 세트", 1.0), ("튀김 모둠", 0.7), ("계절 전채", 0.4)],
    "멕시칸": [("타코 3종 세트", 1.0), ("부리토 볼", 0.8), ("나초와 과카몰레", 0.6)],
    "채식": [("구운 채소 덮밥", 0.9), ("두부 스테이크", 1.0), ("병아리콩 수프", 0.5)],
    "고기구이": [("숙성 삼겹살", 0.7), ("화로 모둠구이", 1.0), ("냉면", 0.35)],
}
_REVIEWS = [("민트초코", 5, "음식이 정갈하고 직원분들이 친절해요."), ("주말미식가", 4, "맛은 좋은데 주말에는 조금 붐벼요."),
            ("한입만", 5, "친구들과 가기 좋아요. 다시 갈 거예요."), ("조용한자리", 3, "무난해요. 자리 간격이 좁은 편이에요.")]
_RESERVATIONS = [("ct5", "2026-12-23", "18:00", 4, "confirmed"), ("ct4", "2026-12-06", "13:00", 2, "visited"),
                 ("ct2", "2026-11-21", "19:00", 3, "visited")]


def _all() -> list[Restaurant]:
    return [{"id": i, "name": n, "category": c, "address": a, "lat": la, "lng": ln, "rating": r, "price_per_person": p}
            for i, n, c, _, a, la, ln, r, p in _RESTAURANTS]


def _get(restaurant_id: str) -> Restaurant:
    return _find(_all(), restaurant_id)


def _find(rows: list, item_id: str) -> dict:
    for row in rows:
        if row["id"] == item_id:
            return row
    raise ValueError(f"unknown id: {item_id}")


def _reservations() -> list[Reservation]:
    return state("catchtable.reservations", [
        {"id": f"cr{n}", "restaurant_id": i, "restaurant_name": _get(i)["name"], "date": d, "time": t, "people": p, "status": s}
        for n, (i, d, t, p, s) in enumerate(_RESERVATIONS, 1)])


def _check_slot(restaurant_id: str, date: str, time: str, people: int) -> None:
    if people < 1 or time not in {s["time"] for s in list_time_slots(restaurant_id, people, date)}:
        raise ValueError(f"no table for {people} at {date} {time}")


def search_restaurants(query: str = "", area: Optional[str] = None, max_price: Optional[int] = None,
                       sort: Literal["recommended", "rating", "price"] = "recommended") -> list[Restaurant]:
    """Search bookable restaurants by name or cuisine, area (강남, 홍대) and price per person."""
    areas = {r[0]: r[3] for r in _RESTAURANTS}
    rows = [r for r in _all()
            if query in r["name"] + r["category"]
            and (area is None or area == areas[r["id"]])
            and (max_price is None or r["price_per_person"] <= max_price)]
    if sort == "recommended":
        return rows
    return sorted(rows, key=lambda r: -r["rating"] if sort == "rating" else r["price_per_person"])


def get_restaurant(restaurant_id: str) -> RestaurantDetail:
    """Get a restaurant's phone, opening hours, closing day, parking and description."""
    r, g = _get(restaurant_id), rng("ct-detail", restaurant_id)
    return {**r, "phone": f"0507-0000-{g.randint(1000, 9999)}", "open_time": "11:30", "close_time": "21:30",
            "closed_on": g.choice(["월요일", "일요일", "연중무휴"]), "parking": g.random() < 0.5,
            "description": f"{r['category']} 전문점 {r['name']}. 단체석이 있고 예약 손님을 먼저 안내합니다.",
            "image_url": f"/img/catchtable/{restaurant_id}.jpg"}


def list_menu_items(restaurant_id: str) -> list[MenuItem]:
    """List a restaurant's menu with prices."""
    r = _get(restaurant_id)
    return [{"name": n, "price": round(r["price_per_person"] * k / 500) * 500, "is_signature": k == 1.0}
            for n, k in _MENUS[r["category"]]]


def list_reviews(restaurant_id: str, min_rating: int = 1) -> list[Review]:
    """List visitor reviews of a restaurant, newest first."""
    name, g = _get(restaurant_id)["name"], rng("ct-review", restaurant_id)
    seed = [{"id": f"{restaurant_id}-v{n}", "restaurant_name": name, "author": a, "rating": s, "text": t, "date": f"2026-{12 - n:02d}-{g.randint(1, 28):02d}"}
            for n, (a, s, t) in enumerate(g.sample(_REVIEWS, 3), 1)]
    mine = [v for v in state("catchtable.my_reviews", []) if v["restaurant_name"] == name]
    return [v for v in mine[::-1] + seed if v["rating"] >= min_rating]


def list_time_slots(restaurant_id: str, people: int, date: str = TODAY) -> list[TimeSlot]:
    """List time slots with enough free seats for the party on a date."""
    _get(restaurant_id)
    slots = [{"restaurant_id": restaurant_id, "date": date, "time": t,
              "seats_left": rng(restaurant_id, date, t).randint(0, 8)}
             for t in ("12:00", "13:00", "18:00", "19:00", "20:00")]
    return [s for s in slots if s["seats_left"] >= people]


@write
def reserve_table(restaurant_id: str, date: str, time: str, people: int) -> Receipt:
    """Reserve a table at a free time slot."""
    name = _get(restaurant_id)["name"]
    _check_slot(restaurant_id, date, time, people)
    rid = new_id("reservation")
    _reservations().append({"id": rid, "restaurant_id": restaurant_id, "restaurant_name": name, "date": date, "time": time,
                            "people": people, "status": "confirmed"})
    return receipt("reservation", f"{name} {date} {time}, {people}명 예약", id=rid)


def list_reservations(status: Optional[Literal["confirmed", "visited", "canceled"]] = None) -> list[Reservation]:
    """List the user's reservations, latest date first."""
    return sorted((r for r in _reservations() if status in (None, r["status"])), key=lambda r: r["date"], reverse=True)


@write
def update_reservation(reservation_id: str, date: Optional[str] = None, time: Optional[str] = None,
                       people: Optional[int] = None) -> Receipt:
    """Change the date, time or party size of a confirmed reservation."""
    r = _find(_reservations(), reservation_id)
    if r["status"] != "confirmed":
        raise ValueError(f"reservation is {r['status']}")
    new = {"date": date or r["date"], "time": time or r["time"], "people": people or r["people"]}
    _check_slot(r["restaurant_id"], new["date"], new["time"], new["people"])
    r.update(new)
    return receipt("reservation", f"{r['restaurant_name']} 예약 변경: {r['date']} {r['time']}, {r['people']}명", id=reservation_id)


@write
def cancel_reservation(reservation_id: str) -> Receipt:
    """Cancel a confirmed reservation."""
    r = _find(_reservations(), reservation_id)
    if r["status"] != "confirmed":
        raise ValueError(f"reservation is {r['status']}")
    r["status"] = "canceled"
    return receipt("reservation", f"{r['restaurant_name']} {r['date']} {r['time']} 예약 취소", id=reservation_id)


@write
def join_waiting(restaurant_id: str, people: int) -> Receipt:
    """Join a restaurant's same-day waiting list."""
    name, ahead, wid = _get(restaurant_id)["name"], rng("wait", restaurant_id).randint(1, 12), new_id("waiting")
    state("catchtable.waiting", []).append({"id": wid, "restaurant_id": restaurant_id, "restaurant_name": name,
                                            "people": people, "teams_ahead": ahead, "estimated_minutes": ahead * 6})
    return receipt("waiting", f"{name} 웨이팅 등록, {people}명, 앞에 {ahead}팀", id=wid)


def list_waiting() -> list[Waiting]:
    """List the waiting lists the user is on, with teams ahead and estimated minutes."""
    return list(state("catchtable.waiting", []))


@write
def leave_waiting(waiting_id: str) -> Receipt:
    """Leave a waiting list."""
    rows = state("catchtable.waiting", [])
    w = _find(rows, waiting_id)
    rows.remove(w)
    return receipt("waiting", f"{w['restaurant_name']} 웨이팅 취소", id=waiting_id)


def list_saved_restaurants() -> list[Restaurant]:
    """List restaurants the user saved."""
    return [_get(i) for i in state("catchtable.saved", ["ct4", "ct3"])]


@write
def save_restaurant(restaurant_id: str, saved: bool = True) -> Receipt:
    """Save a restaurant, or remove it from the saved list with saved=False."""
    name, ids = _get(restaurant_id)["name"], state("catchtable.saved", ["ct4", "ct3"])
    if restaurant_id in ids:
        ids.remove(restaurant_id)
    if saved:
        ids.insert(0, restaurant_id)
    return receipt("saved", f"{name} {'저장' if saved else '저장 해제'}", id=restaurant_id)


@write
def post_review(reservation_id: str, rating: int, text: str) -> Receipt:
    """Review a restaurant the user has visited (rating 1-5)."""
    r = _find(_reservations(), reservation_id)
    if r["status"] != "visited" or not 1 <= rating <= 5 or not text.strip():
        raise ValueError("a review needs a visited reservation, a rating of 1-5 and text")
    vid = new_id("review")
    state("catchtable.my_reviews", []).append({"id": vid, "restaurant_name": r["restaurant_name"], "author": USER["name"],
                                               "rating": rating, "text": text, "date": TODAY})
    return receipt("review", f"{r['restaurant_name']} 리뷰 {rating}점: {text}", id=vid)
