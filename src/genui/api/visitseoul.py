"""비짓서울: things to do, festivals, recommended courses, guided walking tours, reviews, saved items and itineraries."""
from __future__ import annotations

import math
from datetime import date as _date
from typing import Literal, Optional, TypedDict

from ._core import NOW, TODAY, USER, Place, Receipt, new_id, receipt, rng, state, write
from ._scenario import find


class Activity(Place):
    area: str
    indoor: bool
    price_per_person: int
    open_time: str
    close_time: str
    image_url: str


class ActivityDetail(Activity):
    description: str
    closed_weekday: Optional[str]
    duration_minutes: int
    phone: str


class NearbyActivity(Activity):
    walk_meters: int
    walk_minutes: int


class Event(Place):
    area: str
    start_date: str
    end_date: str
    open_time: str
    close_time: str
    indoor: bool
    price_per_person: int
    image_url: str


class EventDetail(Event):
    description: str
    booking_required: bool
    phone: str


class Course(TypedDict):
    id: str
    title: str
    theme: str
    stop_count: int
    start_time: str
    end_time: str
    price_per_person: int
    image_url: str


class Stop(TypedDict):
    order: int
    activity_id: str
    name: str
    arrival_time: str
    stay_minutes: int
    travel_mode: Optional[Literal["walk", "transit"]]  # from the previous stop
    travel_minutes: int
    price_per_person: int


class CourseDetail(Course):
    description: str
    stops: list[Stop]


class Tour(TypedDict):
    id: str
    title: str
    area: str
    meeting_point: str
    duration_minutes: int
    distance_km: float
    languages: list[str]
    price_per_person: int
    description: str


class TourSlot(TypedDict):
    tour_id: str
    date: str
    time: str
    seats_left: int


class TourReservation(TypedDict):
    id: str
    tour_id: str
    tour_title: str
    meeting_point: str
    date: str
    time: str
    people: int
    language: str
    status: Literal["confirmed", "completed", "canceled"]


class Review(TypedDict):
    id: str
    activity_id: str
    author: str
    rating: int
    text: str
    date: str


class SavedItem(TypedDict):
    id: str
    type: Literal["activity", "event", "course"]
    name: str
    area: str
    image_url: str


class Itinerary(TypedDict):
    id: str
    title: str
    date: str
    start_time: str
    end_time: str
    price_per_person: int
    stops: list[Stop]


_DAYS = ["월", "화", "수", "목", "금", "토", "일"]
_KEYS = ["id", "name", "category", "area", "address", "lat", "lng", "indoor", "price_per_person",
         "open_time", "close_time", "closed_weekday", "duration_minutes", "description"]
_ACTIVITIES = [dict(zip(_KEYS, r), image_url=f"/img/visitseoul/{r[0]}.jpg") for r in [
    ("vs1", "CGV 강남", "영화관", "강남", "서울 강남구 강남대로 438", 37.5016, 127.0263, True, 15000, "09:00", "24:00", None, 120, "강남역 근처 영화관. 청소년 요금이 따로 있습니다."),
    ("vs2", "CGV 홍대", "영화관", "홍대", "서울 마포구 양화로 153", 37.5563, 126.9226, True, 15000, "09:00", "24:00", None, 120, "홍대입구역 근처 영화관. 청소년 요금이 따로 있습니다."),
    ("vs3", "강남 스트라이크 볼링장", "스포츠", "강남", "서울 강남구 테헤란로 8길 15", 37.4979, 127.0312, True, 18000, "11:00", "24:00", None, 90, "신발 대여를 포함한 2게임 요금입니다."),
    ("vs4", "홍대 방탈출 미로", "체험", "홍대", "서울 마포구 와우산로 21길 10", 37.5532, 126.9229, True, 24000, "10:00", "22:00", None, 75, "2~5명이 한 팀으로 60분 동안 문제를 풉니다."),
    ("vs5", "연남 도자기 공방", "체험", "홍대", "서울 마포구 동교로 46길 20", 37.5628, 126.9246, True, 35000, "11:00", "20:00", "월", 120, "머그컵 한 개를 직접 만들고 4주 뒤에 받습니다."),
    ("vs6", "강남 빛 전시관", "전시", "강남", "서울 강남구 역삼로 14", 37.4951, 127.0318, True, 22000, "10:00", "19:00", "월", 80, "빛과 소리를 주제로 한 몰입형 전시입니다."),
    ("vs7", "경의선숲길 산책", "공원", "홍대", "서울 마포구 연남동 일대", 37.5606, 126.9256, False, 0, "00:00", "24:00", None, 60, "옛 철길을 따라 만든 산책로입니다."),
    ("vs8", "서울광장 스케이트장", "스포츠", "시청", "서울 중구 세종대로 110", 37.5657, 126.9779, False, 1000, "10:00", "21:30", None, 60, "겨울에만 여는 야외 스케이트장. 1회 1시간입니다."),
    ("vs9", "한강 자전거 대여", "스포츠", "여의도", "서울 영등포구 여의동로 330", 37.5284, 126.9336, False, 6000, "09:00", "18:00", None, 120, "2시간 대여 요금. 비가 오면 운영하지 않습니다."),
    ("vs10", "경복궁", "역사", "광화문", "서울 종로구 사직로 161", 37.5796, 126.9770, False, 3000, "09:00", "17:00", "화", 120, "조선 시대 궁궐. 한복을 입으면 무료입니다."),
    ("vs11", "국립중앙박물관", "전시", "용산", "서울 용산구 서빙고로 137", 37.5239, 126.9804, True, 0, "10:00", "18:00", None, 120, "선사 시대부터 근대까지의 유물을 보는 박물관. 상설 전시는 무료입니다."),
    ("vs12", "북촌한옥마을", "역사", "종로", "서울 종로구 계동길 37", 37.5826, 126.9836, False, 0, "10:00", "17:00", None, 60, "한옥이 모인 주택가 골목. 주민이 사는 곳이라 조용히 걸어야 합니다."),
]]
_EVENT_KEYS = ["id", "name", "category", "area", "address", "lat", "lng", "start_date", "end_date", "open_time", "close_time",
               "indoor", "price_per_person", "booking_required", "description"]
_EVENTS = [dict(zip(_EVENT_KEYS, r), image_url=f"/img/visitseoul/{r[0]}.jpg") for r in [
    ("ev1", "청계천 겨울 등불 축제", "축제", "종로", "서울 종로구 청계천로 1", 37.5690, 126.9787, "2026-12-11", "2027-01-03", "17:00", "22:00", False, 0, False, "물길을 따라 놓인 등불 작품을 걸으면서 봅니다."),
    ("ev2", "광화문 겨울 마켓", "마켓", "광화문", "서울 종로구 세종대로 172", 37.5723, 126.9769, "2026-12-12", "2026-12-31", "11:00", "21:00", False, 0, False, "수공예품과 겨울 간식을 파는 야외 시장입니다."),
    ("ev3", "홍대 인디 음악의 밤", "공연", "홍대", "서울 마포구 와우산로 60", 37.5508, 126.9235, "2026-12-19", "2026-12-19", "18:00", "21:00", True, 20000, True, "인디 밴드 네 팀이 차례로 공연합니다. 예매가 필요합니다."),
    ("ev4", "강남 겨울 책 잔치", "축제", "강남", "서울 강남구 영동대로 513", 37.5118, 127.0592, "2026-12-18", "2026-12-21", "10:00", "19:00", True, 5000, False, "작은 출판사들의 책을 보고 사는 행사입니다."),
    ("ev5", "북촌 전통 놀이 체험", "체험", "종로", "서울 종로구 북촌로 59", 37.5811, 126.9848, "2026-12-19", "2026-12-20", "10:00", "16:00", False, 3000, False, "윷놀이, 제기차기, 투호를 해 봅니다."),
    ("ev6", "한강 새해맞이 불빛 쇼", "공연", "여의도", "서울 영등포구 여의동로 330", 37.5284, 126.9336, "2026-12-31", "2026-12-31", "21:00", "24:00", False, 0, False, "한강에서 불빛 쇼를 보며 새해를 맞습니다."),
    ("ev7", "설맞이 한옥 마당", "축제", "종로", "서울 종로구 계동길 37", 37.5826, 126.9836, "2027-02-06", "2027-02-08", "10:00", "17:00", False, 0, False, "떡메치기와 연 만들기를 하는 설 행사입니다."),
    ("ev8", "한강 가을 걷기 축제", "축제", "여의도", "서울 영등포구 여의동로 330", 37.5284, 126.9336, "2026-10-17", "2026-10-25", "09:00", "18:00", False, 0, False, "한강을 따라 5km를 걷는 가을 행사입니다."),
]]
_COURSES = {i: {"title": t, "theme": th, "start_time": s, "activity_ids": a, "description": d} for i, t, th, s, a, d in [
    ("co1", "비 오는 날 강남 실내 코스", "실내", "13:00", ["vs6", "vs3", "vs1"], "비나 눈이 와도 걱정 없는 실내 코스입니다."),
    ("co2", "홍대 친구 모임 코스", "친구", "14:00", ["vs4", "vs7", "vs2"], "방탈출을 하고 숲길을 걸은 뒤 영화를 봅니다."),
    ("co3", "궁궐과 한옥 역사 코스", "역사", "10:00", ["vs10", "vs12"], "궁궐과 한옥 골목을 걸어서 둘러봅니다."),
    ("co4", "만 원으로 즐기는 하루", "알뜰", "10:00", ["vs11", "vs12", "vs8"], "무료 박물관과 골목 산책, 스케이트를 묶었습니다."),
    ("co5", "한강과 숲길 야외 코스", "야외", "10:30", ["vs9", "vs7"], "자전거와 산책으로 보내는 맑은 날 코스입니다."),
]}
_TOURS: list[Tour] = [{"id": i, "title": t, "area": ar, "meeting_point": m, "duration_minutes": du, "distance_km": km, "languages": la,
                       "price_per_person": 0, "description": d} for i, t, ar, m, du, km, la, d in [
    ("to1", "경복궁과 서촌 골목", "광화문", "경복궁역 4번 출구", 150, 2.8, ["한국어", "English", "日本語"], "궁궐 담장을 따라 서촌의 오래된 골목까지 걷습니다."),
    ("to2", "북촌 한옥 이야기", "종로", "안국역 2번 출구", 120, 2.3, ["한국어", "English"], "한옥의 구조와 동네의 역사를 듣습니다."),
    ("to3", "청계천 물길 걷기", "종로", "청계광장 입구", 120, 2.9, ["한국어", "English", "中文"], "청계천의 다리와 복원 이야기를 듣습니다."),
    ("to4", "한양도성 낙산 성곽길", "종로", "동대문역 1번 출구", 150, 3.1, ["한국어"], "성곽을 따라 걸으며 서울을 내려다봅니다. 오르막이 있습니다."),
]]
_TOUR_TIMES = ("10:00", "14:00")
_REVIEWS = [("서울나들이", 5, "사진보다 실제로 보는 게 더 좋았어요."), ("걷는사람", 4, "평일에 가면 여유롭게 볼 수 있어요."),
            ("세친구", 5, "친구들과 시간 가는 줄 몰랐어요."), ("느긋하게", 3, "주말에는 사람이 많아서 오래 기다렸어요."),
            ("동네주민", 4, "지하철역에서 가까워서 편해요.")]


def _pick(row: dict, shape) -> dict:
    return {k: row[k] for k in (*Place.__annotations__, *shape.__annotations__)}


def _phone(item_id: str) -> str:
    return f"02-0000-{rng('vs-phone', item_id).randint(1000, 9999)}"


def _walk(a: dict, b: dict) -> tuple:
    """(meters, minutes) on foot; same detour factor and speed as _map.walk, which cannot be imported here."""
    m = math.hypot((a["lat"] - b["lat"]) * 111000, (a["lng"] - b["lng"]) * 111000 * math.cos(math.radians(a["lat"]))) * 1.25
    return round(m / 10) * 10, max(1, math.ceil(m / 67))


def _plan(activity_ids: list[str], start_time: str) -> dict:
    """Stops with arrival times, end time and total price for activities visited in the given order."""
    if not activity_ids:
        raise ValueError("at least one activity is needed")
    now, stops, prev = int(start_time[:2]) * 60 + int(start_time[3:]), [], None
    for n, i in enumerate(activity_ids, 1):
        a, mode, travel = find(_ACTIVITIES, i), None, 0
        if prev:
            m, travel = _walk(prev, a)
            mode = "walk" if travel <= 25 else "transit"
            if mode == "transit":
                travel = 15 + round(m / 400)  # waiting and walking, then about 24 km/h
        now += travel
        arrival = f"{now // 60:02d}:{now % 60:02d}"
        if not a["open_time"] <= arrival < a["close_time"]:
            raise ValueError(f"{a['name']} is open {a['open_time']}-{a['close_time']}, but arrival is {arrival}")
        stops.append({"order": n, "activity_id": i, "name": a["name"], "arrival_time": arrival,
                      "stay_minutes": a["duration_minutes"], "travel_mode": mode, "travel_minutes": travel, "price_per_person": a["price_per_person"]})
        now, prev = now + a["duration_minutes"], a
    if now > 1440:
        raise ValueError("these activities do not fit in one day")
    return {"start_time": start_time, "end_time": f"{now // 60:02d}:{now % 60:02d}", "stops": stops,
            "price_per_person": sum(s["price_per_person"] for s in stops)}


def _course(course_id: str) -> CourseDetail:
    if course_id not in _COURSES:
        raise ValueError(f"unknown id: {course_id}")
    c = _COURSES[course_id]
    plan = _plan(c["activity_ids"], c["start_time"])
    return {"id": course_id, "title": c["title"], "theme": c["theme"], "stop_count": len(plan["stops"]),
            "image_url": f"/img/visitseoul/{course_id}.jpg", "description": c["description"], **plan}


def _weekday(date: str) -> str:
    return _DAYS[_date.fromisoformat(date).weekday()]


def _itinerary(id: str, title: str, date: str, activity_ids: list[str], start_time: str) -> Itinerary:
    closed = [a["name"] for a in _ACTIVITIES if a["id"] in activity_ids and a["closed_weekday"] == _weekday(date)]
    if closed or date < TODAY or not title.strip():
        raise ValueError(f"closed on {date}: {closed}" if closed else "an itinerary needs a title and a date from today on")
    return {"id": id, "title": title, "date": date, **_plan(activity_ids, start_time)}


def _itineraries() -> list[Itinerary]:
    return state("visitseoul.itineraries", [_itinerary("it1", "겨울방학 궁궐 나들이", "2027-01-09", ["vs10", "vs12"], "10:00")])


def _tour_reservations() -> list[TourReservation]:
    rows = [("to3", "2026-11-14", "14:00", 2, "completed"), ("to2", "2026-12-27", "10:00", 2, "confirmed")]
    return state("visitseoul.tour_reservations", [
        {"id": f"tr{n}", "tour_id": i, "tour_title": find(_TOURS, i)["title"], "meeting_point": find(_TOURS, i)["meeting_point"],
         "date": d, "time": t, "people": p, "language": "한국어", "status": s} for n, (i, d, t, p, s) in enumerate(rows, 1)])


def search_activities(query: str = "", area: Optional[str] = None, place_type: Literal["all", "indoor", "outdoor"] = "all",
                      max_price: Optional[int] = None, date: str = TODAY,
                      sort: Literal["recommended", "price"] = "recommended") -> list[Activity]:
    """Search things to do that are open on a date, by name or category, area (강남, 홍대, ...) and price per person."""
    day = _weekday(date)
    found = [_pick(a, Activity) for a in _ACTIVITIES
             if query in a["name"] + a["category"] and (area is None or area == a["area"])
             and (place_type == "all" or a["indoor"] == (place_type == "indoor"))
             and (max_price is None or a["price_per_person"] <= max_price) and a["closed_weekday"] != day]
    return sorted(found, key=lambda a: a["price_per_person"]) if sort == "price" else found


def get_activity(activity_id: str) -> ActivityDetail:
    """Get one activity with its description, closed weekday, typical duration and phone."""
    return {**find(_ACTIVITIES, activity_id), "phone": _phone(activity_id)}


def list_nearby_activities(activity_id: str, max_walk_minutes: int = 20) -> list[NearbyActivity]:
    """List other activities within walking distance of an activity, nearest first."""
    here = find(_ACTIVITIES, activity_id)
    rows = [dict(_pick(a, Activity), walk_meters=m, walk_minutes=t) for a in _ACTIVITIES if a is not here for m, t in [_walk(here, a)]]
    return sorted((r for r in rows if r["walk_minutes"] <= max_walk_minutes), key=lambda r: r["walk_meters"])


def list_events(query: str = "", start_date: str = TODAY, end_date: Optional[str] = None,
                category: Optional[Literal["축제", "마켓", "공연", "체험"]] = None, free_only: bool = False) -> list[Event]:
    """List festivals and events running at any time between two dates (no end date: all upcoming), by start date."""
    rows = [_pick(e, Event) for e in _EVENTS
            if query in f"{e['name']} {e['area']}" and e["end_date"] >= start_date and (end_date is None or e["start_date"] <= end_date)
            and category in (None, e["category"]) and not (free_only and e["price_per_person"])]
    return sorted(rows, key=lambda e: e["start_date"])


def get_event(event_id: str) -> EventDetail:
    """Get a festival or event with its description, phone and whether it needs booking."""
    return {**find(_EVENTS, event_id), "phone": _phone(event_id)}


def list_courses(theme: Optional[Literal["실내", "친구", "역사", "알뜰", "야외"]] = None, max_price: Optional[int] = None) -> list[Course]:
    """List recommended one-day courses by theme and total price per person."""
    rows = [_course(i) for i in _COURSES if theme in (None, _COURSES[i]["theme"])]
    return [{k: c[k] for k in Course.__annotations__} for c in rows if max_price is None or c["price_per_person"] <= max_price]


def get_course(course_id: str) -> CourseDetail:
    """Get a recommended course with its stops in order, arrival times and travel between stops."""
    return _course(course_id)


def list_tours(query: str = "", language: Optional[Literal["한국어", "English", "日本語", "中文"]] = None) -> list[Tour]:
    """List free guided walking tours by title or area, and by guide language."""
    return [dict(t) for t in _TOURS if query in f"{t['title']} {t['area']}" and (language is None or language in t["languages"])]


def list_tour_slots(tour_id: str, date: str, people: int = 1) -> list[TourSlot]:
    """List start times of a walking tour on a date with enough places left for the group."""
    find(_TOURS, tour_id)
    _date.fromisoformat(date)
    booked = {t: sum(r["people"] for r in _tour_reservations() if (r["tour_id"], r["date"], r["time"], r["status"]) == (tour_id, date, t, "confirmed"))
              for t in _TOUR_TIMES}
    slots = [{"tour_id": tour_id, "date": date, "time": t, "seats_left": max(0, rng("tour", tour_id, date, t).randint(2, 10) - booked[t])}
             for t in _TOUR_TIMES if f"{date}T{t}" > NOW]
    return [s for s in slots if s["seats_left"] >= people]


@write
def reserve_tour(tour_id: str, date: str, time: str, people: int, language: Literal["한국어", "English", "日本語", "中文"] = "한국어") -> Receipt:
    """Reserve places on a free guided walking tour."""
    tour = find(_TOURS, tour_id)
    if people < 1 or language not in tour["languages"] or time not in {s["time"] for s in list_tour_slots(tour_id, date, people)}:
        raise ValueError(f"no {language} tour for {people} at {date} {time}")
    rid = new_id("tour")
    _tour_reservations().append({"id": rid, "tour_id": tour_id, "tour_title": tour["title"], "meeting_point": tour["meeting_point"],
                                 "date": date, "time": time, "people": people, "language": language, "status": "confirmed"})
    return receipt("tour", f"{tour['title']} {date} {time}, {people}명, {language} 해설 예약", id=rid)


def list_tour_reservations(status: Optional[Literal["confirmed", "completed", "canceled"]] = None) -> list[TourReservation]:
    """List the user's walking tour reservations, latest date first."""
    return sorted((r for r in _tour_reservations() if status in (None, r["status"])), key=lambda r: r["date"], reverse=True)


@write
def cancel_tour_reservation(reservation_id: str) -> Receipt:
    """Cancel a confirmed walking tour reservation."""
    r = find(_tour_reservations(), reservation_id)
    if r["status"] != "confirmed":
        raise ValueError(f"reservation is {r['status']}")
    r["status"] = "canceled"
    return receipt("tour", f"{r['tour_title']} {r['date']} {r['time']} 예약 취소", id=reservation_id)


def list_reviews(activity_id: str, min_rating: int = 1) -> list[Review]:
    """List visitor reviews of an activity, newest first."""
    find(_ACTIVITIES, activity_id)
    g = rng("vs-review", activity_id)
    seed = [{"id": f"{activity_id}-v{n}", "activity_id": activity_id, "author": a, "rating": s, "text": t, "date": f"2026-{12 - n:02d}-{g.randint(1, 28):02d}"}
            for n, (a, s, t) in enumerate(g.sample(_REVIEWS, 3), 1)]
    mine = [r for r in state("visitseoul.my_reviews", []) if r["activity_id"] == activity_id]
    return [r for r in mine[::-1] + seed if r["rating"] >= min_rating]


@write
def post_review(activity_id: str, rating: int, text: str) -> Receipt:
    """Post a review of an activity (rating 1-5)."""
    name = find(_ACTIVITIES, activity_id)["name"]
    if not 1 <= rating <= 5 or not text.strip():
        raise ValueError("a review needs a rating of 1-5 and text")
    rid = new_id("review")
    state("visitseoul.my_reviews", []).append({"id": rid, "activity_id": activity_id, "author": USER["name"], "rating": rating, "text": text, "date": TODAY})
    return receipt("review", f"{name} 후기 {rating}점: {text}", id=rid)


def _item(item_id: str) -> SavedItem:
    if item_id in _COURSES:
        return {"id": item_id, "type": "course", "name": _COURSES[item_id]["title"],
                "area": find(_ACTIVITIES, _COURSES[item_id]["activity_ids"][0])["area"], "image_url": f"/img/visitseoul/{item_id}.jpg"}
    x = find(_ACTIVITIES + _EVENTS, item_id)
    return {"id": item_id, "type": "event" if x in _EVENTS else "activity", "name": x["name"], "area": x["area"], "image_url": x["image_url"]}


def list_saved_items(type: Optional[Literal["activity", "event", "course"]] = None) -> list[SavedItem]:
    """List saved activities, events and courses, newest first."""
    return [i for i in map(_item, state("visitseoul.saved", ["vs6", "ev1"])) if type in (None, i["type"])]


@write
def save_item(item_id: str, saved: bool = True) -> Receipt:
    """Save an activity, event or course by id, or remove it from the saved list with saved=False."""
    name, ids = _item(item_id)["name"], state("visitseoul.saved", ["vs6", "ev1"])
    if item_id in ids:
        ids.remove(item_id)
    elif not saved:
        raise ValueError(f"not saved: {item_id}")
    if saved:
        ids.insert(0, item_id)
    return receipt("saved", f"{name} {'저장' if saved else '저장 해제'}", id=item_id)


def list_itineraries() -> list[Itinerary]:
    """List the user's own day plans with stops, arrival times and total price, by date."""
    return sorted(_itineraries(), key=lambda i: i["date"])


@write
def create_itinerary(title: str, date: str, activity_ids: list[str], start_time: str = "10:00") -> Receipt:
    """Create a day plan that visits activities in the given order; travel and arrival times are filled in."""
    it = _itinerary("", title, date, activity_ids, start_time)
    it["id"] = new_id("itinerary")
    _itineraries().append(it)
    return receipt("itinerary", f"{title}: {date} {it['start_time']}-{it['end_time']}, {' → '.join(s['name'] for s in it['stops'])}", id=it["id"])


@write
def update_itinerary(itinerary_id: str, title: Optional[str] = None, date: Optional[str] = None,
                     activity_ids: Optional[list[str]] = None, start_time: Optional[str] = None) -> Receipt:
    """Change a day plan; activity_ids replaces all stops in the new order."""
    it = find(_itineraries(), itinerary_id)
    it.update(_itinerary(itinerary_id, title or it["title"], date or it["date"],
                         [s["activity_id"] for s in it["stops"]] if activity_ids is None else activity_ids, start_time or it["start_time"]))
    return receipt("itinerary", f"{it['title']} 수정: {it['date']} {it['start_time']}-{it['end_time']}, {' → '.join(s['name'] for s in it['stops'])}", id=itinerary_id)


@write
def delete_itinerary(itinerary_id: str) -> Receipt:
    """Delete a day plan."""
    it = find(_itineraries(), itinerary_id)
    _itineraries().remove(it)
    return receipt("itinerary", f"{it['title']} 삭제", id=itinerary_id)
