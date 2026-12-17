"""카카오톡: friends, chats, messages, polls, chat events, notices and gifts."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from . import _finance
from ._communication import ME, Message, Reaction, check_text, check_when, find, find_mine, has, newest, toggle
from ._core import NOW, TODAY, Receipt, new_id, receipt, rng, state, write


class Friend(TypedDict):
    name: str
    status_message: str
    profile_image_url: str
    next_birthday: str
    chat_id: Optional[str]  # direct chat with this friend


class Chat(TypedDict):
    id: str
    name: str
    type: Literal["direct", "group"]
    members: list[str]  # everyone in the chat except the user
    last_message: str
    last_message_at: str
    unread_count: int
    notice: Optional[str]
    is_pinned: bool
    is_muted: bool


class ChatMessage(Message):
    id: str
    chat_id: str
    chat_name: str
    link: Optional[str]
    reactions: list[Reaction]


class PollOption(TypedDict):
    text: str
    votes: int
    voters: list[str]


class Poll(TypedDict):
    id: str
    chat_id: str
    question: str
    created_at: str
    options: list[PollOption]
    top_option: str  # the option with the most votes (the first one if tied)


class Event(TypedDict):
    id: str
    chat_id: str
    chat_name: str
    title: str
    date: str
    time: str
    place: Optional[str]


class Gift(TypedDict):
    id: str
    name: str
    brand: str
    category: str
    price: int
    image_url: str


class GiftRecord(TypedDict):
    id: str
    direction: Literal["received", "sent"]
    friend: str
    gift_name: str
    price: int
    message: str
    date: str
    expires_on: str
    status: Literal["unused", "used"]


_FRIENDS = [  # name, status message, next birthday
    ("Jaeseung", "대회 준비 중", "2027-03-08"), ("Caitlin", "Drawing every day", "2027-05-21"),
    ("Geonwoo", "아침 러닝 30일째", "2026-12-22"), ("Jiho", "필름 카메라 입문", "2027-01-14"),
    ("수빈", "시험 끝!", "2027-07-02"), ("도윤", "", "2027-09-17"),
    ("엄마", "오늘도 좋은 하루", "2027-02-11"), ("아빠", "등산이 최고", "2026-12-30"),
]
_CHATS = [{"id": i, "name": n, "type": "group" if len(m) > 1 else "direct", "members": m, "unread_count": u, "notice": no,
           "is_pinned": i == "k7", "is_muted": i == "k6"} for i, n, m, u, no in [
    ("k1", "Jaeseung", ["Jaeseung"], 1, None), ("k2", "Caitlin", ["Caitlin"], 0, None), ("k3", "Geonwoo", ["Geonwoo"], 0, None),
    ("k4", "Jiho", ["Jiho"], 1, None), ("k5", "토요일 저녁 모임", ["Jaeseung", "Caitlin", "Geonwoo"], 2, None),
    ("k6", "로봇 동아리", ["Jaeseung", "Jiho", "수빈", "도윤"], 0, "회의 자료는 전날까지 올려 주세요."),
    ("k7", "우리 가족", ["엄마", "아빠"], 2, None), ("k8", "엄마", ["엄마"], 0, None)]]
_MESSAGES = [{"id": f"m{n}", "chat_id": c, "sender": s, "text": t, "sent_at": at, "link": None, "reactions": []}
             for n, (c, s, t, at) in enumerate([  # oldest first in each chat
    ("k1", "Jaeseung", "내일 연습 6시 맞지?", "2026-12-16T09:20"), ("k1", ME, "응 내일 6시 체육관!", "2026-12-16T09:31"),
    ("k1", "Jaeseung", "오케이 내일 봐", "2026-12-16T09:42"),
    ("k2", "Caitlin", "Can you share the physics notes?", "2026-12-15T20:54"), ("k2", ME, "Sure, one sec", "2026-12-15T21:02"),
    ("k2", "Caitlin", "Thanks for the notes!", "2026-12-15T21:10"),
    ("k3", ME, "수학 숙제 범위 어디까지야?", "2026-12-15T18:01"), ("k3", "Geonwoo", "84쪽까지", "2026-12-15T18:05"),
    ("k4", "Jiho", "내일 자료 가져갈게", "2026-12-14T17:30"),
    ("k5", "Jaeseung", "토요일 저녁 같이 먹자", "2026-12-16T08:40"), ("k5", "Geonwoo", "좋아, 7시 어때?", "2026-12-16T08:47"),
    ("k5", "Caitlin", "7 works for me!", "2026-12-16T08:55"), ("k5", "Jaeseung", "그럼 식당만 정하면 되겠다", "2026-12-16T09:05"),
    ("k6", "Jiho", "대회 부품 목록 올렸어", "2026-12-15T16:20"), ("k6", "수빈", "확인했어요", "2026-12-15T16:41"),
    ("k7", "엄마", "저녁에 뭐 먹고 싶어?", "2026-12-16T07:50"), ("k7", "아빠", "나는 김치찌개", "2026-12-16T07:58"),
    ("k8", "엄마", "우산 챙겨 가렴", "2026-12-16T07:30")], 1)]
_EVENTS = [{"id": i, "chat_id": c, "title": t, "date": d, "time": h, "place": p} for i, c, t, d, h, p in [
    ("ke1", "k6", "로봇 동아리 회의", "2026-12-23", "17:00", "과학실"), ("ke2", "k7", "가족 점심", "2026-12-27", "12:00", "집"),
    ("ke3", "k1", "농구 연습", "2026-12-17", "18:00", "체육관"), ("ke4", "k2", "물리 스터디", "2026-12-21", "16:30", "도서관")]]
_GIFTS = [{"id": i, "name": n, "brand": b, "category": c, "price": p, "image_url": f"/img/kakaotalk/{i}.jpg"} for i, n, b, c, p in [
    ("g1", "카페라떼 2잔", "온기커피", "카페", 9800), ("g2", "아메리카노 1잔", "온기커피", "카페", 4500),
    ("g3", "딸기 생크림 케이크", "구름베이커리", "케이크", 32000), ("g4", "초코 조각 케이크 세트", "구름베이커리", "케이크", 15900),
    ("g5", "치킨 한 마리와 콜라", "바삭치킨", "식사", 23000), ("g6", "핸드크림 2개 세트", "포근", "뷰티", 18000),
    ("g7", "수면 양말 선물 상자", "포근", "생활", 12000), ("g8", "문화상품권 1만원권", "책나무", "상품권", 10000),
    ("g9", "겨울 장갑", "하루상점", "패션", 27000), ("g10", "견과 초콜릿 상자", "달콤상점", "간식", 13500)]]
_GIFT_RECORDS = [{"id": i, "direction": d, "friend": f, "gift_name": g, "price": p, "message": m, "date": on, "expires_on": ex, "status": s}
                 for i, d, f, g, p, m, on, ex, s in [
    ("gr1", "received", "Caitlin", "카페라떼 2잔", 9800, "Thanks for the notes!", "2026-12-15", "2027-03-15", "unused"),
    ("gr2", "received", "Jiho", "초코 조각 케이크 세트", 15900, "생일 축하해!", "2026-10-03", "2027-01-03", "unused"),
    ("gr3", "received", "엄마", "문화상품권 1만원권", 10000, "책 사 보렴", "2026-09-01", "2026-12-01", "used"),
    ("gr4", "sent", "Jaeseung", "치킨 한 마리와 콜라", 23000, "대회 수고했어", "2026-11-20", "2027-02-20", "used")]]


def _poll(pid: str, chat_id: str, question: str, options: list, created_at: str, members: list) -> dict:
    # ponytail: friends' votes are simulated and instant; one option always gets their majority
    r = rng("poll", chat_id, question, *options)
    top, majority = r.choice(options), len(members) // 2 + 1
    choice = {m: top if i < majority else r.choice(options) for i, m in enumerate(r.sample(members, len(members)))}
    return {"id": pid, "chat_id": chat_id, "question": question, "created_at": created_at,
            "voters": {o: [m for m in members if choice[m] == o] for o in options}}


_POLLS = [_poll(i, c, q, o, at, find(_CHATS, "id", c)["members"]) for i, c, q, o, at in [
    ("poll-3", "k7", "주말 나들이 장소는?", ["한강공원", "수목원"], "2026-12-13T19:00"),
    ("poll-2", "k6", "다음 회의 요일은?", ["월요일", "수요일", "금요일"], "2026-12-14T15:00"),
    ("poll-1", "k5", "토요일 저녁 어디서 먹을까?", ["온기식당", "파스타공방", "초록부엌"], "2026-12-16T09:10")]]


def _chats() -> list:
    return state("kakaotalk.chats", _CHATS)


def _messages() -> list:
    return state("kakaotalk.messages", _MESSAGES)


def _chat(chat_id: str, group: bool = False) -> dict:
    chat = find(_chats(), "id", chat_id)
    if group and chat["type"] != "group":
        raise ValueError("this needs a group chat")
    return chat


def _say(chat_id: str, sender: str, text: str, link: Optional[str] = None) -> str:
    mid = new_id("message")
    _messages().append({"id": mid, "chat_id": chat_id, "sender": sender, "text": text, "sent_at": NOW, "link": link, "reactions": []})
    return mid


def _check_friends(friends: list) -> None:
    for f in friends:
        find([{"name": n} for n, _, _ in _FRIENDS], "name", f)
    if not friends or len(set(friends)) < len(friends):
        raise ValueError("choose one or more different friends")


def list_friends(query: str = "", sort: Literal["name", "birthday"] = "name") -> list[Friend]:
    """List friends with status message and next birthday; sort="birthday" puts the nearest birthday first."""
    direct = {c["members"][0]: c["id"] for c in _chats() if c["type"] == "direct"}
    rows = [{"name": n, "status_message": s, "profile_image_url": f"/img/kakaotalk/{n}.jpg", "next_birthday": b, "chat_id": direct.get(n)}
            for n, s, b in _FRIENDS if has(query, n)]
    return sorted(rows, key=lambda f: f["name"] if sort == "name" else f["next_birthday"])


def list_chats(query: str = "", type: Literal["all", "direct", "group"] = "all", unread_only: bool = False) -> list[Chat]:
    """List chats with their members, pinned and newest first; query matches chat or member names, chat names ranked first."""
    rows = []
    for c in _chats():
        last = [m for m in _messages() if m["chat_id"] == c["id"]][-1:]
        rows.append({**c, "last_message": last[0]["text"] if last else "", "last_message_at": last[0]["sent_at"] if last else ""})
    rows = [c for c in newest(rows, "last_message_at", 999)
            if has(query, c["name"], *c["members"]) and type in ("all", c["type"]) and (c["unread_count"] or not unread_only)]
    return sorted(rows, key=lambda c: (not has(query, c["name"]), not c["is_pinned"]))[:12]


def list_messages(chat_id: Optional[str] = None, query: str = "", limit: int = 12) -> list[ChatMessage]:
    """List messages of one chat, or of all chats, newest first; query searches the text."""
    names = {c["id"]: c["name"] for c in _chats()}
    if chat_id is not None:
        _chat(chat_id)
    return [{**m, "chat_name": names[m["chat_id"]]} for m in newest(_messages(), "sent_at", 999)
            if m["chat_id"] in names and chat_id in (None, m["chat_id"]) and has(query, m["text"])][:limit]


@write
def send_message(chat_id: str, text: str, link: Optional[str] = None) -> Receipt:
    """Send a text message to a chat, optionally with a link to share."""
    chat = _chat(chat_id)
    check_text(text, 1000)
    if link is not None and not link.startswith(("https://", "http://")):
        raise ValueError("link must be a web address")
    chat["unread_count"] = 0
    return receipt("message", f"{chat['name']}: {text}" + (f" ({link})" if link else ""), id=_say(chat_id, ME, text, link))


@write
def delete_message(message_id: str) -> Receipt:
    """Delete one of the user's own messages for everyone in the chat."""
    m = find_mine(_messages(), message_id, "sender", ME)
    _messages().remove(m)
    return receipt("message", f"메시지 삭제: {m['text']}", id=message_id)


@write
def add_reaction(message_id: str, reaction: Literal["하트", "좋아요", "체크", "웃음", "놀람", "슬픔"]) -> Receipt:
    """React to a message; a new reaction replaces the user's earlier one."""
    m = find(_messages(), "id", message_id)
    others = [{**r, "users": [u for u in r["users"] if u != ME]} for r in m["reactions"]]
    same = [u for r in others if r["name"] == reaction for u in r["users"]]
    m["reactions"] = [r for r in others if r["users"] and r["name"] != reaction] + [{"name": reaction, "users": same + [ME]}]
    return receipt("reaction", f"'{m['text']}'에 {reaction}", id=message_id)


@write
def create_chat(friends: list[str], name: Optional[str] = None) -> Receipt:
    """Start a chat with friends: one friend opens the direct chat, several friends make a group chat."""
    _check_friends(friends)
    old = [c for c in _chats() if c["type"] == "direct" and c["members"] == friends]
    if old:
        return receipt("chat", f"{friends[0]}님과의 채팅방", id=old[0]["id"])
    cid, title = new_id("chat"), name or ", ".join(friends)
    _chats().append({"id": cid, "name": title, "type": "group" if len(friends) > 1 else "direct", "members": list(friends),
                     "unread_count": 0, "notice": None, "is_pinned": False, "is_muted": False})
    _say(cid, "알림", f"{ME}님이 {', '.join(friends)}님을 초대했습니다.")
    return receipt("chat", f"채팅방 만들기: {title} ({', '.join(friends)})", id=cid)


@write
def update_chat(chat_id: str, name: Optional[str] = None, is_pinned: Optional[bool] = None, is_muted: Optional[bool] = None,
                mark_read: bool = False) -> Receipt:
    """Rename a chat, pin it to the top, turn its notifications off (is_muted) or mark it as read."""
    chat = _chat(chat_id)
    if name is not None:
        check_text(name, 50)
    new = {k: v for k, v in {"name": name, "is_pinned": is_pinned, "is_muted": is_muted, "unread_count": 0 if mark_read else None}.items()
           if v is not None}
    if not new:
        raise ValueError("nothing to change")
    old_name = chat["name"]
    chat.update(new)
    labels = {"name": f"이름 '{name}'", "is_pinned": "상단 고정" if is_pinned else "고정 해제",
              "is_muted": "알림 끄기" if is_muted else "알림 켜기", "unread_count": "읽음 처리"}
    return receipt("chat", f"{old_name}: {', '.join(labels[k] for k in new)}", id=chat_id)


@write
def invite_friends(chat_id: str, friends: list[str]) -> Receipt:
    """Invite friends to a group chat."""
    chat = _chat(chat_id, group=True)
    _check_friends(friends)
    if set(friends) & set(chat["members"]):
        raise ValueError("already in the chat")
    chat["members"] = chat["members"] + friends
    _say(chat_id, "알림", f"{ME}님이 {', '.join(friends)}님을 초대했습니다.")
    return receipt("chat", f"{chat['name']}에 {', '.join(friends)} 초대", id=chat_id)


@write
def leave_chat(chat_id: str) -> Receipt:
    """Leave a chat and delete its messages from the user's list."""
    chat = _chat(chat_id)
    _chats().remove(chat)
    _messages()[:] = [m for m in _messages() if m["chat_id"] != chat_id]
    return receipt("chat", f"{chat['name']} 채팅방 나가기", id=chat_id)


@write
def post_notice(chat_id: str, text: str) -> Receipt:
    """Put a notice at the top of a chat, replacing the current one; list_chats shows it."""
    chat = _chat(chat_id)
    check_text(text, 500)
    chat["notice"] = text
    return receipt("notice", f"{chat['name']} 공지: {text}", id=chat_id)


def list_polls(chat_id: str) -> list[Poll]:
    """List the polls of a chat with their current votes, newest first."""
    _chat(chat_id)
    rows = []
    for p in newest(state("kakaotalk.polls", _POLLS), "created_at", 999):
        if p["chat_id"] == chat_id:
            options = [{"text": o, "votes": len(v), "voters": list(v)} for o, v in p["voters"].items()]
            rows.append({**{k: p[k] for k in ("id", "chat_id", "question", "created_at")}, "options": options,
                         "top_option": max(options, key=lambda o: o["votes"])["text"]})
    return rows


@write
def create_poll(chat_id: str, question: str, options: list[str]) -> Receipt:
    """Create a poll with 2-10 options in a group chat; read the votes with list_polls."""
    chat = _chat(chat_id, group=True)
    check_text(question, 100)
    if not 2 <= len(options) <= 10 or len(set(options)) < len(options) or not all(o.strip() for o in options):
        raise ValueError("a poll needs 2-10 different options")
    pid = new_id("chatpoll")
    state("kakaotalk.polls", _POLLS).append(_poll(pid, chat_id, question, options, NOW, chat["members"]))
    return receipt("poll", f"{chat['name']} 투표: {question} ({' / '.join(options)})", id=pid)


@write
def update_poll_vote(poll_id: str, option: str) -> Receipt:
    """Vote in a poll, or move the user's vote to another option."""
    p = find(state("kakaotalk.polls", _POLLS), "id", poll_id)
    if option not in p["voters"]:
        raise ValueError(f"unknown option: {option}")
    for o, voters in p["voters"].items():
        toggle(voters, ME, o == option)
    return receipt("poll", f"{p['question']} → {option}에 투표", id=poll_id)


def list_events(chat_id: Optional[str] = None, from_date: str = TODAY) -> list[Event]:
    """List events shared in one chat, or in all chats, from a date on, earliest first."""
    names = {c["id"]: c["name"] for c in _chats()}
    if chat_id is not None:
        _chat(chat_id)
    rows = [{**e, "chat_name": names[e["chat_id"]]} for e in state("kakaotalk.events", _EVENTS)
            if e["chat_id"] in names and chat_id in (None, e["chat_id"]) and e["date"] >= from_date]
    return sorted(rows, key=lambda e: (e["date"], e["time"]))[:12]


@write
def create_event(chat_id: str, title: str, date: str, time: str, place: Optional[str] = None) -> Receipt:
    """Share an event (title, date, time, place) in a chat."""
    chat = _chat(chat_id)
    check_text(title, 100)
    check_when(date, time)
    eid = new_id("event")
    state("kakaotalk.events", _EVENTS).append({"id": eid, "chat_id": chat_id, "title": title, "date": date, "time": time, "place": place})
    return receipt("event", f"{chat['name']} 일정: {title} {date} {time}" + (f", {place}" if place else ""), id=eid)


@write
def delete_event(event_id: str) -> Receipt:
    """Delete an event from a chat."""
    e = find(state("kakaotalk.events", _EVENTS), "id", event_id)
    state("kakaotalk.events", _EVENTS).remove(e)
    return receipt("event", f"일정 삭제: {e['title']} {e['date']} {e['time']}", id=event_id)


def search_gifts(query: str = "", max_price: Optional[int] = None) -> list[Gift]:
    """Search gifts to send by name, brand or category (카페, 케이크, 식사, 뷰티, 생활, 상품권, 패션, 간식) and price."""
    return [g for g in _GIFTS if has(query, g["name"], g["brand"], g["category"]) and (max_price is None or g["price"] <= max_price)]


def list_gifts(direction: Literal["received", "sent"] = "received", unused_only: bool = False) -> list[GiftRecord]:
    """List gift coupons the user received or sent, newest first."""
    return newest([g for g in state("kakaotalk.gifts", _GIFT_RECORDS)
                   if g["direction"] == direction and (g["status"] == "unused" or not unused_only)], "date", 12)


@write
def send_gift(friend: str, gift_id: str, message: str = "") -> Receipt:
    """Buy a gift for a friend and send it with a card message; KakaoPay approves the payment."""
    _check_friends([friend])
    g, rid = find(_GIFTS, "id", gift_id), new_id("gift")
    _finance.pay_from_wallet(g["price"], "카카오톡 선물하기", "쇼핑", friend)
    state("kakaotalk.gifts", _GIFT_RECORDS).append({
        "id": rid, "direction": "sent", "friend": friend, "gift_name": g["name"], "price": g["price"], "message": message,
        "date": TODAY, "expires_on": "2027-03-16", "status": "unused"})
    return receipt("gift", f"{friend}님에게 {g['name']} {g['price']:,}원 선물", handoff="kakaopay", id=rid)
