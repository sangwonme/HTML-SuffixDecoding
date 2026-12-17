"""CGV: movies, showtimes, seat booking, snacks, coupons, membership and reviews."""
from __future__ import annotations

from datetime import date as _date
from typing import Literal, Optional, TypedDict

from . import _finance
from ._core import NOW, TODAY, USER, Place, Receipt, new_id, receipt, rng, state, write
from ._scenario import find


class Theater(Place):
    area: str


class TheaterDetail(Theater):
    phone: str
    screens: list[str]
    parking: str
    directions: str
    image_url: str


class Movie(TypedDict):
    id: str
    title: str
    genre: str
    runtime_minutes: int
    age_rating: str
    synopsis: str
    poster_url: str
    release_date: str
    booking_rate_percent: float
    audience_score_percent: Optional[int]  # share of viewers who liked it; None before release


class MovieDetail(Movie):
    director: str
    cast: list[str]
    formats: list[str]


class MovieReview(TypedDict):
    id: str
    movie_id: str
    author: str
    liked: bool
    text: str
    date: str


class Showtime(TypedDict):
    id: str
    theater_id: str
    movie_id: str
    movie_title: str
    date: str
    start_time: str
    end_time: str
    screen: str
    seats_left: int
    adult_price: int
    teen_price: int


class SeatRow(TypedDict):
    row: str
    available: list[str]
    taken: list[str]


class Booking(TypedDict):
    id: str
    movie_id: str
    movie_title: str
    theater_name: str
    showtime_id: str
    date: str
    start_time: str
    end_time: str
    screen: str
    seats: list[str]
    ticket_type: Literal["adult", "teen"]
    total_price: int  # paid, after coupon and points
    coupon_id: Optional[str]
    points_used: int
    status: Literal["booked", "watched", "canceled"]


class Snack(TypedDict):
    id: str
    name: str
    category: str
    price: int
    image_url: str


class SnackOrder(TypedDict):
    id: str
    theater_name: str
    items: list[str]
    total_price: int
    coupon_id: Optional[str]
    status: Literal["ready_for_pickup", "picked_up", "canceled"]


class Coupon(TypedDict):
    id: str
    name: str
    type: Literal["ticket", "snack"]
    discount: int
    expires_on: str
    status: Literal["available", "used"]


class Membership(TypedDict):
    name: str
    tier: str
    points: int
    movies_watched_this_year: int
    next_tier: str
    movies_to_next_tier: int


_THEATERS = [{"id": i, "name": n, "category": "영화관", "address": a, "lat": la, "lng": ln, "area": ar} for i, n, ar, a, la, ln in [
    ("gangnam", "CGV 강남", "강남", "서울 강남구 강남대로 438", 37.5016, 127.0263),
    ("hongdae", "CGV 홍대", "홍대", "서울 마포구 양화로 153", 37.5563, 126.9226),
    ("sinchon", "CGV 신촌아트레온", "신촌", "서울 서대문구 신촌로 129", 37.5566, 126.9404),
    ("yongsan", "CGV 용산아이파크몰", "용산", "서울 용산구 한강대로23길 55", 37.5299, 126.9648),
]]
_THEATER_INFO = {  # special screens, way from the station
    "gangnam": (["2D", "SCREENX"], "강남역 11번 출구에서 걸어서 3분"),
    "hongdae": (["2D"], "홍대입구역 8번 출구에서 걸어서 2분"),
    "sinchon": (["2D", "CINE & LIVING ROOM"], "신촌역 3번 출구에서 걸어서 5분"),
    "yongsan": (["2D", "IMAX", "4DX", "SCREENX"], "용산역과 연결된 건물 6층"),
}
_MOVIES = [{"id": i, "title": t, "genre": g, "runtime_minutes": m, "age_rating": a, "release_date": d, "booking_rate_percent": b,
            "audience_score_percent": e, "synopsis": s, "poster_url": f"/img/cgv/{i}.jpg"} for i, t, g, m, a, d, b, e, s in [
    ("m1", "별빛 우체국", "드라마", 112, "전체 관람가", "2026-12-02", 14.2, 96, "작은 마을 우체국에 수십 년 전 편지가 도착한다."),
    ("m2", "마지막 탐사선", "SF", 128, "12세 이상", "2026-12-09", 31.5, 94, "통신이 끊긴 탐사선의 승무원들이 집으로 돌아갈 길을 찾는다."),
    ("m3", "고양이 탐정단", "애니메이션", 96, "전체 관람가", "2026-11-25", 18.7, 97, "골목 고양이들이 사라진 방울을 찾아 나선다."),
    ("m4", "수상한 하숙집", "코미디", 105, "12세 이상", "2026-11-18", 8.4, 88, "비밀이 하나씩 있는 다섯 사람이 한집에 살게 된다."),
    ("m5", "자정의 도서관", "스릴러", 118, "15세 이상", "2026-12-10", 11.9, 91, "문 닫은 도서관에서 매일 밤 책 한 권이 사라진다."),
    ("m6", "눈 오는 간이역", "드라마", 109, "전체 관람가", "2026-12-24", 9.6, None, "폭설로 멈춘 기차의 승객들이 작은 역에서 하룻밤을 보낸다."),
    ("m7", "로봇 요리사 토토", "애니메이션", 92, "전체 관람가", "2027-01-13", 3.1, None, "맛을 모르는 로봇이 할머니의 식당을 물려받는다."),
]]
_CREDITS = {  # invented director and cast
    "m1": ("나무결 감독", ["배우 가람별", "배우 노을빛"]), "m2": ("은하수 감독", ["배우 한별솔", "배우 새벽놀", "배우 바다샘"]),
    "m3": ("솜구름 감독", ["성우 달토끼", "성우 단풍잎"]), "m4": ("봄바람 감독", ["배우 보리밭", "배우 노을빛"]),
    "m5": ("밤안개 감독", ["배우 새벽놀", "배우 겨울숲"]), "m6": ("나무결 감독", ["배우 겨울숲", "배우 가람별"]),
    "m7": ("솜구름 감독", ["성우 단풍잎", "성우 꼬마별"]),
}
_REVIEWS = [("팝콘두개", True, "마지막 장면이 오래 기억에 남아요."), ("조조관객", True, "기대 없이 봤는데 정말 좋았어요."), ("맨뒷자리", False, "중간이 조금 길게 느껴졌어요."),
            ("주말영화", True, "친구들이랑 보기 좋은 영화예요."), ("엔딩크레딧", True, "음악이 좋아서 큰 화면으로 보길 잘했어요.")]
_SNACKS: list[Snack] = [{"id": i, "name": n, "category": c, "price": p, "image_url": f"/img/cgv/{i}.jpg"} for i, n, c, p in [
    ("s1", "고소팝콘 L", "팝콘", 6000), ("s2", "달콤팝콘 L", "팝콘", 6500), ("s3", "콜라 L", "음료", 3500), ("s4", "레몬에이드", "음료", 5000),
    ("s5", "오징어구이", "간식", 4500), ("s6", "나초와 치즈", "간식", 5000), ("s7", "둘이 콤보 (팝콘 L, 콜라 L 2잔)", "콤보", 11000), ("s8", "혼자 콤보 (팝콘 M, 콜라 M)", "콤보", 8000),
]]
_COUPONS: list[Coupon] = [
    {"id": "cp1", "name": "영화 3,000원 할인", "type": "ticket", "discount": 3000, "expires_on": "2026-12-31", "status": "available"},
    {"id": "cp2", "name": "매점 2,000원 할인", "type": "snack", "discount": 2000, "expires_on": "2026-12-24", "status": "available"},
    {"id": "cp3", "name": "가입 축하 영화 2,000원 할인", "type": "ticket", "discount": 2000, "expires_on": "2026-11-30", "status": "used"},
]
_COUPON_CODES = {"WINTER2026": {"id": "cp4", "name": "겨울방학 영화 4,000원 할인", "type": "ticket", "discount": 4000, "expires_on": "2027-01-31", "status": "available"}}
_BOOKINGS = [  # id, movie, theater, date, start, screen, seats, ticket type, total, status, coupon
    ("bk1", "m1", "sinchon", "2026-12-24", "18:55", "1관", ["D4", "D5"], "teen", 22000),
    ("bk2", "m3", "hongdae", "2026-12-05", "13:45", "3관", ["E5", "E6"], "teen", 24000, "watched"),
    ("bk3", "m4", "yongsan", "2026-11-28", "13:45", "4관", ["D3", "D4", "D5", "D6"], "teen", 46000, "watched", "cp3"),
]
_ROWS, _COLS = "ABCDEF", range(1, 11)


def _hhmm(m: int) -> str:
    return f"{m // 60:02d}:{m % 60:02d}"


def _booking(id: str, movie_id: str, theater_id: str, date: str, start_time: str, screen: str, seats: list[str], ticket_type: str,
             total_price: int, status: str = "booked", coupon_id: Optional[str] = None, points_used: int = 0) -> Booking:
    m = find(_MOVIES, movie_id)
    return {"id": id, "movie_id": movie_id, "movie_title": m["title"], "theater_name": find(_THEATERS, theater_id)["name"],
            "showtime_id": f"{theater_id}_{movie_id}_{date}_{start_time}", "date": date, "start_time": start_time,
            "end_time": _hhmm(int(start_time[:2]) * 60 + int(start_time[3:]) + m["runtime_minutes"]), "screen": screen, "seats": seats,
            "ticket_type": ticket_type, "total_price": total_price, "coupon_id": coupon_id, "points_used": points_used, "status": status}


def _bookings() -> list[Booking]:
    return state("cgv.bookings", [_booking(*b) for b in _BOOKINGS])


def _coupons() -> list[Coupon]:
    return state("cgv.coupons", _COUPONS)


def _points() -> dict:
    return state("cgv.points", {"points": 4200})


def _seats(showtime_id: str) -> list[SeatRow]:
    r, mine = rng("seats", showtime_id), {s for b in _bookings() if b["showtime_id"] == showtime_id and b["status"] == "booked" for s in b["seats"]}
    fill, rows = r.uniform(0.2, 0.8), []
    for row in _ROWS:
        taken = [f"{row}{c}" for c in _COLS if (r.random() < fill) | (f"{row}{c}" in mine)]
        rows.append({"row": row, "available": [f"{row}{c}" for c in _COLS if f"{row}{c}" not in taken], "taken": taken})
    return rows


def _schedule(theater_id: str, date: str) -> list[Showtime]:
    find(_THEATERS, theater_id)
    weekend, shows = _date.fromisoformat(date).weekday() >= 5, []
    for n, m in enumerate(_MOVIES, 1):
        if m["release_date"] > date:
            continue
        start = rng("show", theater_id, date, m["id"]).randrange(540, 720, 5)
        while start + m["runtime_minutes"] < 1440:
            sid = f"{theater_id}_{m['id']}_{date}_{_hhmm(start)}"
            if f"{date}T{_hhmm(start)}" > NOW:
                shows.append({"id": sid, "theater_id": theater_id, "movie_id": m["id"], "movie_title": m["title"], "date": date,
                              "start_time": _hhmm(start), "end_time": _hhmm(start + m["runtime_minutes"]), "screen": f"{n}관",
                              "seats_left": sum(len(r["available"]) for r in _seats(sid)),
                              "adult_price": 15000 if weekend else 14000, "teen_price": 12000 if weekend else 11000})
            start += (m["runtime_minutes"] + 34) // 5 * 5  # 30+ min break, start times on 5-minute marks
    return sorted(shows, key=lambda s: s["start_time"])


def _showtime(showtime_id: str) -> Showtime:
    parts = showtime_id.split("_")
    if len(parts) != 4:
        raise ValueError(f"unknown id: {showtime_id}")
    return find(_schedule(parts[0], parts[2]), showtime_id)


def search_theaters(query: str = "") -> list[Theater]:
    """Search CGV theaters by name, area (강남, 홍대, 신촌, 용산) or address."""
    return [dict(t) for t in _THEATERS if query in f"{t['name']} {t['area']} {t['address']}"]


def get_theater(theater_id: str) -> TheaterDetail:
    """Get a theater's phone, special screens (IMAX, 4DX, ...), parking fee and directions."""
    t = find(_THEATERS, theater_id)
    screens, directions = _THEATER_INFO[theater_id]
    return {**t, "phone": f"02-0000-{rng('cgv-phone', theater_id).randint(1000, 9999)}", "screens": screens,
            "parking": "영화 관람 시 3시간 3,000원", "directions": directions, "image_url": f"/img/cgv/{theater_id}.jpg"}


def list_movies(genre: Optional[Literal["드라마", "SF", "애니메이션", "코미디", "스릴러"]] = None, query: str = "",
                status: Literal["showing", "upcoming"] = "showing",
                sort: Literal["booking_rate", "audience_score", "release_date"] = "booking_rate") -> list[Movie]:
    """List movies now showing or coming soon, by genre and title."""
    rows = [dict(m) for m in _MOVIES if genre in (None, m["genre"]) and query in m["title"]
            and (m["release_date"] > TODAY) == (status == "upcoming")]
    if sort == "release_date":
        return sorted(rows, key=lambda m: m["release_date"], reverse=status == "showing")
    return sorted(rows, key=lambda m: -(m[f"{sort}_percent"] or 0))


def get_movie(movie_id: str) -> MovieDetail:
    """Get a movie with its director, cast and screening formats."""
    m = find(_MOVIES, movie_id)
    director, cast = _CREDITS[movie_id]
    return {**m, "director": director, "cast": cast, "formats": ["2D", "IMAX", "4DX"] if m["genre"] == "SF" else ["2D"]}


def list_movie_reviews(movie_id: str, liked: Optional[bool] = None) -> list[MovieReview]:
    """List viewer reviews of a movie, newest first; liked=True or False shows only one side."""
    if find(_MOVIES, movie_id)["release_date"] > TODAY:
        return []
    g = rng("cgv-review", movie_id)
    seed = [{"id": f"{movie_id}-v{n}", "movie_id": movie_id, "author": a, "liked": ok, "text": t, "date": f"2026-12-{16 - n:02d}"}
            for n, (a, ok, t) in enumerate(g.sample(_REVIEWS, 4), 1)]
    mine = [r for r in state("cgv.my_reviews", []) if r["movie_id"] == movie_id]
    return [r for r in mine[::-1] + seed if liked in (None, r["liked"])]


@write
def post_movie_review(booking_id: str, liked: bool, text: str) -> Receipt:
    """Review a movie from a watched booking: liked or not, and a comment."""
    b, rows = find(_bookings(), booking_id), state("cgv.my_reviews", [])
    if b["status"] != "watched" or not text.strip() or b["movie_id"] in {r["movie_id"] for r in rows}:
        raise ValueError("a review needs a watched booking, text, and a movie that is not reviewed yet")
    rid = new_id("review")
    rows.append({"id": rid, "movie_id": b["movie_id"], "author": USER["name"], "liked": liked, "text": text, "date": TODAY})
    return receipt("review", f"{b['movie_title']} {'좋았어요' if liked else '별로예요'}: {text}", id=rid)


def list_showtimes(theater_id: str, date: str = TODAY, movie_id: Optional[str] = None, start_after: str = "00:00",
                   end_before: str = "24:00", people: int = 1, limit: int = 12) -> list[Showtime]:
    """List upcoming showtimes at a theater within a time window that have enough free seats, with ticket prices."""
    if movie_id is not None:
        find(_MOVIES, movie_id)
    return [s for s in _schedule(theater_id, date)
            if (movie_id is None or s["movie_id"] == movie_id) and s["start_time"] >= start_after
            and s["end_time"] <= end_before and s["seats_left"] >= people][:max(limit, 0)]


def list_seats(showtime_id: str) -> list[SeatRow]:
    """List the available and taken seats of a showtime by row (A is nearest the screen)."""
    return _seats(_showtime(showtime_id)["id"])


def _discount(coupon_id: Optional[str], type: str, price: int) -> int:
    """Discount of an available coupon of this type, at most the price."""
    if coupon_id is None:
        return 0
    c = find(_coupons(), coupon_id)
    if c["type"] != type or c["status"] != "available" or c["expires_on"] < TODAY:
        raise ValueError(f"coupon cannot be used here: {c['name']}")
    return min(price, c["discount"])


def _mark_coupon(coupon_id: Optional[str], status: str) -> None:
    if coupon_id is not None:
        find(_coupons(), coupon_id)["status"] = status


@write
def reserve_seats(showtime_id: str, seats: list[str], ticket_type: Literal["adult", "teen"] = "adult",
                  coupon_id: Optional[str] = None, use_points: int = 0) -> Receipt:
    """Book available seats such as ["D4", "D5"], optionally with a ticket coupon and points; the payment app must approve the total."""
    show = _showtime(showtime_id)
    free = {s for row in _seats(showtime_id) for s in row["available"]}
    if not seats or len(set(seats)) != len(seats) or not set(seats) <= free:
        raise ValueError(f"seats not available: {seats}")
    price = show[f"{ticket_type}_price"] * len(seats)
    price -= _discount(coupon_id, "ticket", price)
    if not 0 <= use_points <= min(price, _points()["points"]):
        raise ValueError(f"points must be between 0 and {min(price, _points()['points'])}")
    total, bid = price - use_points, new_id("booking")
    if total:
        _finance.pay_from_wallet(total, "CGV", "문화")
    _mark_coupon(coupon_id, "used")
    _points()["points"] -= use_points
    b = _booking(bid, show["movie_id"], show["theater_id"], show["date"], show["start_time"], show["screen"], list(seats), ticket_type,
                 total, "booked", coupon_id, use_points)
    _bookings().append(b)
    return receipt("booking", f"{b['theater_name']} {show['movie_title']} {show['date']} {show['start_time']}, "
                              f"{', '.join(seats)} ({len(seats)}명), {total:,}원", handoff="kakaopay" if total else None, id=bid)


def list_bookings(status: Optional[Literal["booked", "watched", "canceled"]] = None) -> list[Booking]:
    """List the user's movie bookings with seats and price paid, latest date first."""
    return sorted((b for b in _bookings() if status in (None, b["status"])), key=lambda b: b["date"], reverse=True)


@write
def cancel_booking(booking_id: str) -> Receipt:
    """Cancel an upcoming booking; the payment, coupon and points are returned."""
    b = find(_bookings(), booking_id)
    if b["status"] != "booked":
        raise ValueError(f"booking is {b['status']}")
    b["status"] = "canceled"
    if b["total_price"]:
        _finance.move("kakaopay", b["total_price"], "CGV 환불", "문화")
    _mark_coupon(b["coupon_id"], "available")
    _points()["points"] += b["points_used"]
    return receipt("booking", f"{b['movie_title']} {b['date']} {b['start_time']} 예매 취소, {b['total_price']:,}원 환불", id=booking_id)


def list_snacks(category: Optional[Literal["팝콘", "음료", "간식", "콤보"]] = None) -> list[Snack]:
    """List snack bar items with prices."""
    return [dict(s) for s in _SNACKS if category in (None, s["category"])]


@write
def order_snacks(theater_id: str, snack_ids: list[str], coupon_id: Optional[str] = None) -> Receipt:
    """Order snacks for pickup at a theater; repeat an id to order more than one. The payment app must approve the total."""
    theater, snacks = find(_THEATERS, theater_id)["name"], [find(_SNACKS, i) for i in snack_ids]
    if not snacks:
        raise ValueError("no snacks chosen")
    total = sum(s["price"] for s in snacks)
    total -= _discount(coupon_id, "snack", total)
    _finance.pay_from_wallet(total, "CGV 매점", "문화")
    _mark_coupon(coupon_id, "used")
    items, oid = [f"{find(_SNACKS, i)['name']} x{snack_ids.count(i)}" for i in dict.fromkeys(snack_ids)], new_id("snack")
    state("cgv.snack_orders", []).append({"id": oid, "theater_name": theater, "items": items, "total_price": total,
                                          "coupon_id": coupon_id, "status": "ready_for_pickup"})
    return receipt("snack", f"{theater} 매점: {', '.join(items)}, {total:,}원", handoff="kakaopay", id=oid)


def list_snack_orders() -> list[SnackOrder]:
    """List the user's snack orders and their pickup status, newest first."""
    return state("cgv.snack_orders", [])[::-1]


@write
def cancel_snack_order(order_id: str) -> Receipt:
    """Cancel a snack order that has not been picked up."""
    o = find(state("cgv.snack_orders", []), order_id)
    if o["status"] != "ready_for_pickup":
        raise ValueError(f"order is {o['status']}")
    o["status"] = "canceled"
    _finance.move("kakaopay", o["total_price"], "CGV 매점 환불", "문화")
    _mark_coupon(o["coupon_id"], "available")
    return receipt("snack", f"{o['theater_name']} 매점 주문 취소, {o['total_price']:,}원 환불", id=order_id)


def list_coupons(type: Optional[Literal["ticket", "snack"]] = None, available_only: bool = True) -> list[Coupon]:
    """List the user's discount coupons with expiry dates."""
    return [c for c in _coupons() if type in (None, c["type"])
            and not (available_only and (c["status"] == "used" or c["expires_on"] < TODAY))]


@write
def register_coupon(code: str) -> Receipt:
    """Add a coupon to the account by its code."""
    c = _COUPON_CODES.get(code.strip().upper())
    if c is None or c["id"] in {x["id"] for x in _coupons()}:
        raise ValueError(f"unknown or already registered code: {code}")
    _coupons().append(dict(c))
    return receipt("coupon", f"쿠폰 등록: {c['name']}, {c['expires_on']}까지", id=c["id"])


def get_membership() -> Membership:
    """Get the user's membership tier, point balance and movies left to the next tier."""
    watched = 5 + sum(b["status"] == "watched" for b in _bookings())  # 5 older visits are not listed
    return {"name": USER["name"], "tier": "일반", "points": _points()["points"], "movies_watched_this_year": watched,
            "next_tier": "VIP", "movies_to_next_tier": 12 - watched}


def list_saved_movies() -> list[Movie]:
    """List movies the user wants to see, newest saved first."""
    return [dict(find(_MOVIES, i)) for i in state("cgv.saved", ["m6"])]


@write
def save_movie(movie_id: str, saved: bool = True) -> Receipt:
    """Save a movie to the want-to-see list, or remove it with saved=False."""
    title, ids = find(_MOVIES, movie_id)["title"], state("cgv.saved", ["m6"])
    if movie_id in ids:
        ids.remove(movie_id)
    elif not saved:
        raise ValueError(f"not saved: {movie_id}")
    if saved:
        ids.insert(0, movie_id)
    return receipt("saved", f"{title} {'보고싶어에 저장' if saved else '저장 해제'}", id=movie_id)
