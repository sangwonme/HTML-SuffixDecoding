"""밴드: group pages (bands) with posts, notices, comments, schedules, photos and members."""
from __future__ import annotations

from datetime import date
from typing import Literal, Optional, TypedDict

from ._communication import (ME, Comment, add_comment, check_text, check_when, comments_of, find, find_mine, has, newest,
                             seed_comments, toggle)
from ._core import NOW, TODAY, Receipt, new_id, receipt, rng, state, write


class Band(TypedDict):
    id: str
    name: str
    description: str
    member_count: int
    leader: str
    cover_image_url: str


class Post(TypedDict):
    id: str
    band_id: str
    author: str
    text: str
    is_notice: bool
    event_date: Optional[str]
    posted_at: str
    like_count: int
    comment_count: int
    is_liked: bool


class Member(TypedDict):
    name: str
    role: Literal["leader", "member"]
    joined_on: str


class Schedule(TypedDict):
    id: str
    band_id: str
    band_name: str
    title: str
    date: str
    time: str
    place: str
    going: list[str]
    not_going: list[str]
    my_reply: Literal["going", "not_going", "no_reply"]


class Photo(TypedDict):
    id: str
    image_url: str
    caption: str
    author: str
    uploaded_on: str


_BANDS = {i: {"id": i, "name": n, "description": d, "members": m, "leader": le} for i, n, d, m, le in [  # members: without the user for b5-b8
    ("b1", "한빛고 농구 동아리", "농구 연습 일정과 공지", 18, ME), ("b2", "2학년 3반", "우리 반 소식과 준비물", 27, "Caitlin"),
    ("b3", "신촌 러닝 크루", "주말 아침 달리기 모임", 42, "하윤"), ("b4", "주말 봉사단", "매월 셋째 주 봉사 활동", 15, "수빈"),
    ("b5", "마포 배드민턴", "초보 환영, 매주 수요일 저녁", 31, "서연"), ("b6", "주말 독서 모임", "한 달에 한 권 같이 읽어요", 12, "지안"),
    ("b7", "처음 배우는 코딩", "파이썬 기초부터 함께 공부", 56, "시우"), ("b8", "한강 자전거", "주말 자전거 나들이", 38, "은호")]}
_JOINED = ["b1", "b2", "b3", "b4"]
_NAMES = ("하윤 도윤 수빈 서연 지안 시우 은호 민재 예린 태오 나은 준서 유나 현우 소율 지후 다은 건희 채원 승민 아린 우진 세아 동현 "
          "보람 정우 가온 해인 선우 미소").split()
_POSTS = [{"id": i, "band_id": b, "author": a, "text": t, "is_notice": n, "event_date": e, "posted_at": p, "likes": k}
          for i, b, a, t, n, e, p, k in [
              ("p1", "b1", ME, "이번 주 연습은 목요일 저녁 6시, 체육관입니다.", True, "2026-12-17", "2026-12-14T12:00", 9),
              ("p2", "b1", "Jaeseung", "새 농구공 두 개 들어왔어요!", False, None, "2026-12-15T18:30", 12),
              ("p3", "b1", "Geonwoo", "지난 연습 경기 사진 올립니다.", False, None, "2026-12-12T20:10", 14),
              ("p4", "b2", "Caitlin", "금요일까지 독서 기록장 제출해 주세요.", True, "2026-12-18", "2026-12-15T16:00", 8),
              ("p5", "b2", "Jiho", "체육복 잃어버린 사람 있나요?", False, None, "2026-12-15T13:20", 3),
              ("p6", "b3", "하윤", "토요일 아침 7시 한강공원 입구에서 만나요.", True, "2026-12-19", "2026-12-14T21:00", 21),
              ("p7", "b3", "도윤", "오늘 5km 완주!", False, None, "2026-12-13T09:10", 17),
              ("p8", "b4", "수빈", "이번 봉사는 도서관 책 정리입니다.", True, "2026-12-20", "2026-12-11T19:00", 10),
              *[(f"p{n}", b, _BANDS[b]["leader"], "환영합니다! 가입하신 분은 댓글로 인사를 남겨 주세요.", True, None, "2026-12-01T10:00", 6)
                for n, b in enumerate(("b5", "b6", "b7", "b8"), 9)]]]
_COMMENTS = seed_comments([
    ("p1", "Jaeseung", "확인했습니다!", "2026-12-14T12:20"), ("p1", "Geonwoo", "조금 늦을 수도 있어요", "2026-12-14T13:02"),
    ("p1", "도윤", "참석합니다", "2026-12-14T18:45"), ("p2", "Geonwoo", "오 좋다", "2026-12-15T18:41"),
    ("p2", ME, "목요일에 써 보자", "2026-12-15T19:00"), ("p3", "Jaeseung", "사진 잘 나왔다", "2026-12-12T20:30"),
    ("p4", "Jiho", "분량 제한 있나요?", "2026-12-15T16:12"), ("p4", "Caitlin", "한 쪽 이상이면 됩니다", "2026-12-15T16:20"),
    ("p5", "수빈", "교실 뒤 사물함 위에 있어요", "2026-12-15T13:40"), ("p6", "도윤", "저도 갈게요", "2026-12-14T21:30"),
    ("p6", "서연", "따뜻하게 입고 오세요", "2026-12-15T08:10"), ("p7", "하윤", "축하해요!", "2026-12-13T09:30"),
    ("p8", "예린", "몇 시까지 가면 되나요?", "2026-12-11T19:30"), ("p8", "수빈", "오후 2시입니다", "2026-12-11T19:42")])
_SCHEDULES = [{"id": i, "band_id": b, "title": t, "date": d, "time": h, "place": p, "going": g, "not_going": n} for i, b, t, d, h, p, g, n in [
    ("sc1", "b1", "농구 연습", "2026-12-17", "18:00", "체육관", [ME, "Jaeseung", "도윤"], []),
    ("sc2", "b1", "연습 경기", "2026-12-26", "14:00", "시민체육관", ["Jaeseung"], ["Geonwoo"]),
    ("sc3", "b2", "독서 기록장 제출", "2026-12-18", "16:00", "교실", ["Caitlin", "Jiho"], []),
    ("sc4", "b3", "토요일 아침 달리기", "2026-12-19", "07:00", "한강공원 입구", ["하윤", "도윤", "서연"], []),
    ("sc5", "b4", "도서관 책 정리 봉사", "2026-12-20", "14:00", "마포 도서관", ["수빈", "예린"], ["태오"])]]
_PHOTOS = {"b1": [("연습 경기 1쿼터", "Geonwoo", "2026-12-12"), ("연습 경기 단체 사진", "Geonwoo", "2026-12-12"), ("새 농구공", "Jaeseung", "2026-12-15")],
           "b2": [("교실 크리스마스 장식", "Caitlin", "2026-12-10"), ("체육 대회", "Jiho", "2026-10-16")],
           "b3": [("한강 일출", "하윤", "2026-12-12"), ("5km 완주 기념", "도윤", "2026-12-13")],
           "b4": [("지난달 공원 청소", "수빈", "2026-11-15")]}


def _posts() -> list:
    return state("band.posts", _POSTS)


def _comments() -> list:
    return state("band.comments", _COMMENTS)


def _joined() -> list:
    return state("band.joined", _JOINED)


def _band(band_id: str) -> dict:
    """A band the user belongs to."""
    if band_id not in _joined():
        raise ValueError(f"the user is not a member of band {band_id}")
    return _BANDS[band_id]


def _view(b: dict) -> Band:
    change = (b["id"] in _joined()) - (b["id"] in _JOINED)
    return {"id": b["id"], "name": b["name"], "description": b["description"], "member_count": b["members"] + change,
            "leader": b["leader"], "cover_image_url": f"/img/band/{b['id']}.jpg"}


def _post(post_id: str) -> dict:
    p = find(_posts(), "id", post_id)
    _band(p["band_id"])
    return p


def _schedule(schedule_id: str, change: bool = False) -> dict:
    s = find(state("band.schedules", _SCHEDULES), "id", schedule_id)
    if change and _band(s["band_id"])["leader"] != ME and s.get("author") != ME:
        raise ValueError("only the leader or the person who made the schedule can change it")
    _band(s["band_id"])
    return s


def list_bands(query: str = "") -> list[Band]:
    """List the bands the user belongs to, filtered by name or description."""
    return [_view(_BANDS[i]) for i in _joined() if has(query, _BANDS[i]["name"], _BANDS[i]["description"])]


def search_bands(query: str = "") -> list[Band]:
    """Search public bands the user could join, by name or description."""
    return [_view(b) for i, b in _BANDS.items() if i not in _joined() and has(query, b["name"], b["description"])]


@write
def join_band(band_id: str) -> Receipt:
    """Join a public band."""
    b = find(list(_BANDS.values()), "id", band_id)
    if band_id in _joined():
        raise ValueError("already a member")
    _joined().append(band_id)
    return receipt("band", f"{b['name']} 가입", id=band_id)


@write
def leave_band(band_id: str) -> Receipt:
    """Leave a band; the leader cannot leave."""
    b = _band(band_id)
    if b["leader"] == ME:
        raise ValueError("the leader cannot leave the band")
    _joined().remove(band_id)
    for s in state("band.schedules", _SCHEDULES):
        if s["band_id"] == band_id:
            toggle(s["going"], ME, False)
            toggle(s["not_going"], ME, False)
    return receipt("band", f"{b['name']} 탈퇴", id=band_id)


def list_members(band_id: str, query: str = "", limit: int = 12) -> list[Member]:
    """List members of a band, leader first; query matches names. Band.member_count is the total."""
    b, g = _band(band_id), rng("band-members", band_id)
    posts = {p["id"]: p["author"] for p in _posts() if p["band_id"] == band_id}
    active = [b["leader"], ME, *posts.values(), *(c["author"] for c in _comments() if c["post_id"] in posts)]
    active += [n for s in state("band.schedules", _SCHEDULES) if s["band_id"] == band_id for n in s["going"] + s["not_going"]]
    names = list(dict.fromkeys(active + g.sample(_NAMES, len(_NAMES))))[:_view(b)["member_count"]]
    dates = {n: f"2026-{rng(band_id, n).randint(3, 11):02d}-{rng(band_id, n, 'd').randint(1, 28):02d}" for n in names}
    if band_id not in _JOINED:
        dates[ME] = TODAY
    dates[b["leader"]] = "2026-03-02"
    return [{"name": n, "role": "leader" if n == b["leader"] else "member", "joined_on": dates[n]} for n in names if has(query, n)][:limit]


def list_posts(band_id: str, notices_only: bool = False, limit: int = 10, query: str = "") -> list[Post]:
    """List the posts of a band, newest first, or only its notices; query searches the text."""
    _band(band_id)
    liked = state("band.liked", ["p2"])
    rows = [p for p in _posts() if p["band_id"] == band_id and (p["is_notice"] or not notices_only) and has(query, p["text"])]
    return [{**{k: p[k] for k in ("id", "band_id", "author", "text", "is_notice", "event_date", "posted_at")},
             "like_count": p["likes"] + (p["id"] in liked), "is_liked": p["id"] in liked,
             "comment_count": sum(c["post_id"] == p["id"] for c in _comments())} for p in newest(rows, "posted_at", limit)]


@write
def create_post(band_id: str, text: str, is_notice: bool = False, event_date: Optional[str] = None) -> Receipt:
    """Write a post in a band, as a notice if wanted, with the date of the event it is about."""
    band = _band(band_id)
    check_text(text, 5000)
    if event_date is not None:
        date.fromisoformat(event_date)  # ValueError if it is not a date
    pid = new_id("post")
    _posts().append({"id": pid, "band_id": band_id, "author": ME, "text": text, "is_notice": is_notice, "event_date": event_date,
                     "posted_at": NOW, "likes": 0})
    return receipt("post", f"{band['name']} {'공지' if is_notice else '글'}: {text}" + (f" (일정 {event_date})" if event_date else ""), id=pid)


@write
def update_post(post_id: str, text: Optional[str] = None, is_notice: Optional[bool] = None, event_date: Optional[str] = None) -> Receipt:
    """Edit the user's own post: its text, notice setting or event date."""
    _post(post_id)
    p = find_mine(_posts(), post_id, "author", ME)
    if text is not None:
        check_text(text, 5000)
    if event_date is not None:
        date.fromisoformat(event_date)
    p.update({k: v for k, v in {"text": text, "is_notice": is_notice, "event_date": event_date}.items() if v is not None})
    return receipt("post", f"{'공지' if p['is_notice'] else '글'} 수정: {p['text']}" + (f" (일정 {p['event_date']})" if p["event_date"] else ""), id=post_id)


@write
def delete_post(post_id: str) -> Receipt:
    """Delete the user's own post."""
    _post(post_id)
    p = find_mine(_posts(), post_id, "author", ME)
    _posts().remove(p)
    return receipt("post", f"글 삭제: {p['text']}", id=post_id)


@write
def like_post(post_id: str, liked: bool = True) -> Receipt:
    """Like a post, or take the like back with liked=False."""
    p = _post(post_id)
    toggle(state("band.liked", ["p2"]), post_id, liked)
    return receipt("like", f"{p['author']}님의 글 {'좋아요' if liked else '좋아요 취소'}", id=post_id)


def list_comments(post_id: str, limit: int = 12) -> list[Comment]:
    """List the comments on a post, newest first."""
    _post(post_id)
    return comments_of(_comments(), post_id, limit)


@write
def post_comment(post_id: str, text: str) -> Receipt:
    """Comment on a post."""
    p = _post(post_id)
    return receipt("comment", f"{p['author']}님의 글에 댓글: {text}", id=add_comment(_comments(), post_id, ME, text))


@write
def delete_comment(comment_id: str) -> Receipt:
    """Delete the user's own comment."""
    c = find_mine(_comments(), comment_id, "author", ME)
    _comments().remove(c)
    return receipt("comment", f"댓글 삭제: {c['text']}", id=comment_id)


def list_schedules(band_id: Optional[str] = None, from_date: str = TODAY) -> list[Schedule]:
    """List schedules with attendance, of one band or of all joined bands, from a date on, earliest first."""
    if band_id is not None:
        _band(band_id)
    rows = [{**{k: s[k] for k in ("id", "band_id", "title", "date", "time", "place")}, "band_name": _BANDS[s["band_id"]]["name"],
             "going": list(s["going"]), "not_going": list(s["not_going"]),
             "my_reply": "going" if ME in s["going"] else "not_going" if ME in s["not_going"] else "no_reply"}
            for s in state("band.schedules", _SCHEDULES)
            if s["band_id"] in _joined() and band_id in (None, s["band_id"]) and s["date"] >= from_date]
    return sorted(rows, key=lambda s: (s["date"], s["time"]))[:12]


@write
def create_schedule(band_id: str, title: str, date: str, time: str, place: str) -> Receipt:
    """Add a schedule to a band; the user is marked as going."""
    b = _band(band_id)
    check_text(title, 100)
    check_when(date, time)
    sid = new_id("schedule")
    state("band.schedules", _SCHEDULES).append({"id": sid, "band_id": band_id, "title": title, "date": date, "time": time, "place": place,
                                                "going": [ME], "not_going": [], "author": ME})
    return receipt("schedule", f"{b['name']} 일정: {title} {date} {time}, {place}", id=sid)


@write
def update_schedule(schedule_id: str, title: Optional[str] = None, date: Optional[str] = None, time: Optional[str] = None,
                    place: Optional[str] = None) -> Receipt:
    """Change a schedule's title, date, time or place (its maker or the band leader)."""
    s = _schedule(schedule_id, change=True)
    new = {k: v for k, v in {"title": title, "date": date, "time": time, "place": place}.items() if v is not None}
    if title is not None:
        check_text(title, 100)
    check_when(new.get("date", s["date"]), new.get("time", s["time"]))
    s.update(new)
    return receipt("schedule", f"일정 변경: {s['title']} {s['date']} {s['time']}, {s['place']}", id=schedule_id)


@write
def delete_schedule(schedule_id: str) -> Receipt:
    """Delete a schedule (its maker or the band leader)."""
    s = _schedule(schedule_id, change=True)
    state("band.schedules", _SCHEDULES).remove(s)
    return receipt("schedule", f"일정 삭제: {s['title']} {s['date']} {s['time']}", id=schedule_id)


@write
def reply_schedule(schedule_id: str, going: bool) -> Receipt:
    """Answer whether the user will attend a schedule."""
    s = _schedule(schedule_id)
    toggle(s["going"], ME, going)
    toggle(s["not_going"], ME, not going)
    return receipt("schedule", f"{s['title']} {s['date']} {s['time']} {'참석' if going else '불참'}", id=schedule_id)


def list_photos(band_id: str, query: str = "") -> list[Photo]:
    """List the photos in a band's album, newest first; query searches the captions."""
    _band(band_id)
    rows = [{"id": f"{band_id}-ph{n}", "image_url": f"/img/band/{band_id}-{n}.jpg", "caption": c, "author": a, "uploaded_on": d}
            for n, (c, a, d) in enumerate(_PHOTOS.get(band_id, []), 1) if has(query, c)]
    return newest(rows, "uploaded_on", 12)
