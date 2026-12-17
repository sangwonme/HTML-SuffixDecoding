"""Substack: inbox of followed writers, discovery, subscriptions, likes, comments and Notes (the writers are fictional)."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from ._core import NOW, TODAY, USER, Receipt, new_id, receipt, rng, state, write
from ._news import Comment, add_comment, by_id, comments, drop_comment, matches, pick, toggle


class Writer(TypedDict):
    id: str
    name: str
    newsletter: str
    about: str


class FollowedWriter(Writer):
    plan: Literal["free", "paid"]
    since: str
    email_on: bool


class WriterProfile(Writer):
    subscriber_count: int
    publishes: str
    price_usd_per_month: float
    is_followed: bool


class Post(TypedDict):
    id: str
    writer_id: str
    writer: str
    newsletter: str
    title: str
    subtitle: str
    published_at: str
    minutes_to_read: int
    is_read: bool
    is_paid_only: bool


class PostDetail(Post):
    text: str
    is_preview: bool  # True if only the start is shown because the post needs a paid plan
    like_count: int
    comment_count: int
    is_liked: bool
    is_saved: bool


class Note(TypedDict):
    id: str
    author: str
    text: str
    posted_at: str
    like_count: int
    shared_post_id: Optional[str]
    shared_post_title: Optional[str]
    is_mine: bool


_WRITERS = [  # id, name, newsletter, about, subscribers, publishes, USD per month
    ("w1", "Nora Fielding", "Small Experiments", "Science you can try at home", 18400, "weekly", 5.0),
    ("w2", "Theo Marsh", "The Quiet Desk", "Study habits and focus", 32100, "weekly", 6.0),
    ("w3", "Iris Calloway", "Plain Code", "Programming explained simply", 27500, "twice a week", 8.0),
    ("w4", "윤다온", "주말의 부엌", "쉬운 집밥 이야기", 9300, "weekly", 4.0),
    ("w5", "Maren Oakley", "Street Nature", "Plants and birds in the city", 12700, "weekly", 5.0),
    ("w6", "Felix Arden", "Odd Maps", "Maps, places and how we draw them", 21900, "every two weeks", 7.0),
    ("w7", "한여름", "세 줄 생각", "짧은 글쓰기와 기록 습관", 6800, "weekly", 4.0),
]
_FOLLOWED = {"w1": ("free", "2026-09-02"), "w2": ("free", "2026-05-18"), "w3": ("free", "2026-03-30"), "w4": ("free", "2026-10-11")}
# id, writer, published_at, minutes, read, title, subtitle, text
_POSTS = [
    ("sp1", "w1", "2026-12-16T08:00", 4, False, "The paper towel test", "How to run a fair comparison in your kitchen",
     "Which paper towel holds the most water? It sounds silly, but it is a perfect first experiment. Cut every sheet to the same size, use the same amount of water, and wait the same time before weighing. If you change two things at once, you will not know which one mattered.\n\nI repeated each test five times, and the results moved around more than I expected. The brand I thought would win came second. That is the real lesson: one measurement is a story, five are evidence.\n\nTry it this weekend, write down your guess before you start, and keep the result even if it is boring."),
    ("sp2", "w2", "2026-12-15T18:30", 3, False, "Study in halves", "A simple way to stop rereading the same page",
     "Most of us study by reading the same page again. It feels productive because the words become familiar, but familiar is not the same as learned.\n\nHere is what I do instead. I split every session in half. In the first half I read and take short notes. In the second half I close everything and write down what I remember. The gaps show me exactly what to read next.\n\nIt is uncomfortable for the first week. Then sessions get shorter, because you stop spending time on things you already know. Start with one subject and 30 minutes."),
    ("sp3", "w3", "2026-12-15T07:00", 5, False, "What is a cache, really?", "The idea behind every fast app, with a bookshelf",
     "Imagine a library with a million books and a small shelf next to your chair. Walking to the stacks takes ten minutes. Reaching the shelf takes a second. So you keep the books you use most on the shelf. That shelf is a cache.\n\nThe hard part is choosing what to remove when the shelf is full. A common rule is to remove the book you have not touched for the longest time. Another problem is old copies: if the library gets a new edition, your shelf is now wrong.\n\nSo every cache is a trade. You give up some space and some freshness, and you get speed."),
    ("sp4", "w4", "2026-12-14T09:00", 3, False, "묵은 김치로 만드는 세 가지 저녁", "냉장고 속 김치 한 통이면 충분해요",
     "김치가 너무 시었다면 요리할 때가 됐다는 뜻이에요. 첫날은 참치와 함께 찌개를 끓여요. 설탕을 반 숟가락 넣으면 신맛이 부드러워져요.\n\n둘째 날은 잘게 썰어 밥과 볶아요. 물기를 꼭 짜고 센 불에서 볶아야 질척이지 않아요. 마지막 날은 밀가루 반죽에 섞어 얇게 부쳐요. 반죽은 되도록 적게, 김치는 넉넉히 넣는 것이 바삭함의 비결이에요.\n\n남은 국물은 버리지 말고 작은 통에 얼려 두세요. 다음 찌개의 맛을 책임져 줘요."),
    ("sp5", "w1", "2026-12-12T08:00", 4, True, "Why ice cubes crack", "Drop one in water and listen",
     "Drop an ice cube into warm water and you will hear a sharp crack. The outside warms and tries to expand while the inside stays cold. The ice cannot bend, so it breaks.\n\nTry cubes of different sizes and note which ones crack loudest. Larger cubes usually do, because the difference between outside and inside is greater. Ice that has sat on the counter for a minute often stays silent."),
    ("sp6", "w3", "2026-12-11T07:00", 4, True, "Read the error message", "The most useful skill nobody teaches",
     "When code breaks, beginners often scroll past the red text and start changing things. Stop and read the last line first. It usually names the kind of problem. Then look for the first line that mentions your own file.\n\nSay the message aloud in plain words. If you cannot, search for that exact phrase. Change one thing at a time and run the program again. You will be surprised how often the computer already told you the answer."),
    ("sp7", "w2", "2026-12-08T18:30", 2, True, "A desk with three things", "What I learned from clearing everything else",
     "For one week I kept only three things on my desk: a lamp, a notebook and the book I was using. I did not become a different person, but starting became easier.\n\nEvery extra object is a small invitation to do something else. Put the phone in another room, not face down beside you. At the end of the day, reset the desk so that tomorrow starts clean."),
    ("sp8", "w3", "2026-12-13T07:00", 6, False, "How a program forgets", "Memory, explained with a messy desk",
     "Every program has a desk where it keeps the things it is working on. When the desk is full, something has to go.\n\nSome languages ask you to clean up yourself. Others send a cleaner who throws away anything nobody is using. The cleaner is convenient, but the work stops for a moment while the desk is being cleared.\n\nIn the exercise below, you will watch a small program fill its desk, and then fix it by letting go of one list at the right time."),
    ("sp9", "w5", "2026-12-15T12:00", 3, False, "Ten trees on my street", "Learning names changes what you see",
     "I walked past the same trees for six years without knowing what they were. Last month I decided to learn ten names, one each day.\n\nBy the fifth day the street looked different. I noticed which tree kept its leaves longest and which one the birds preferred. Naming a thing is a way of paying attention to it. Pick one street and start with bark, since most leaves are gone."),
    ("sp10", "w5", "2026-12-09T12:00", 3, False, "The sound of frost", "A five-minute walk before breakfast",
     "On cold mornings grass makes a small crunch, like paper being folded. It only lasts until the sun reaches it. I set my alarm ten minutes earlier this week to hear it, and it was the best part of each day. Leave your headphones at home."),
    ("sp11", "w6", "2026-12-14T17:00", 4, False, "Why every map is wrong", "Flattening a ball always costs something",
     "You cannot press an orange peel flat without tearing it. The Earth has the same problem. Every flat map keeps one thing right, such as shape or area, and gives up another.\n\nThat is not a failure. A sailor needs directions, a farmer needs areas. The useful question is not which map is true, but what it was made for."),
    ("sp12", "w7", "2026-12-12T10:00", 3, False, "하루 세 줄 일기", "길게 쓰지 않아도 괜찮아요",
     "일기를 꾸준히 쓰는 비결은 짧게 쓰는 거예요. 저는 하루에 딱 세 줄만 써요. 오늘 본 것, 들은 것, 고마운 것을 한 줄씩 적어요.\n\n한 달이 지나면 아흔 줄이 쌓여요. 다시 읽어 보면 별일 없던 날에도 웃을 일이 있었다는 걸 알게 돼요. 오늘 밤 세 줄부터 시작해 보세요."),
]
_PAID_ONLY = {"sp8"}
_BY = {w[0]: dict(zip(("id", "name", "newsletter", "about", "subscriber_count", "publishes", "price_usd_per_month"), w)) for w in _WRITERS}
_ROWS = [{"id": i, "writer_id": w, "writer": _BY[w]["name"], "newsletter": _BY[w]["newsletter"], "title": t, "subtitle": s,
          "published_at": d, "minutes_to_read": m, "is_read": r, "is_paid_only": i in _PAID_ONLY, "text": x}
         for i, w, d, m, r, t, s, x in _POSTS]
_ROWS.sort(key=lambda r: r["published_at"], reverse=True)
_COMMENTS = [("Robin", "I tried this yesterday and it really works."), ("June K.", "Clear and kind writing, as always."),
             ("Sol", "Could you write a follow-up with more examples?"), ("Pat M.", "Sharing this with my study group."),
             ("Ode", "The second paragraph changed my mind."), ("Wren", "Saved this one to read again.")]
_NOTES = [  # author, text, time, likes, shared post
    ("Nora Fielding", "Guess first, measure second. It makes being wrong much more fun.", "2026-12-16T09:10", 64, None),
    ("Theo Marsh", "Two 30-minute sessions beat one tired two-hour session.", "2026-12-15T21:00", 112, "sp2"),
    ("Maren Oakley", "Spotted a wren in the hedge behind the bus stop this morning.", "2026-12-15T08:30", 47, None),
    ("Iris Calloway", "Name your variables for the person who reads them next. It is usually you.", "2026-12-14T16:20", 203, None),
    ("Felix Arden", "Today I learned that some old maps put east at the top.", "2026-12-13T13:45", 88, "sp11"),
]


def _followed() -> dict:
    return state("substack.followed", {w: {"plan": p, "since": d, "email_on": True} for w, (p, d) in _FOLLOWED.items()})


def _writer(writer_id: str) -> dict:
    if writer_id not in _BY:
        raise ValueError(f"unknown writer_id: {writer_id}")
    return _BY[writer_id]


def _post(post_id: str) -> dict:
    r = by_id(_ROWS, post_id, "post_id")
    return {**r, "is_read": state("substack.read", {}).get(post_id, r["is_read"])}


def list_followed_writers() -> list[FollowedWriter]:
    """List the writers the user follows with the plan, start date and email setting."""
    return [{**pick(_BY[w], Writer), **f} for w, f in _followed().items()]


def search_writers(query: str = "") -> list[WriterProfile]:
    """Search all Substack writers by name or subject, most subscribers first."""
    rows = [get_writer(w) for w, r in _BY.items() if matches(query, r["name"], r["newsletter"], r["about"])]
    return sorted(rows, key=lambda r: -r["subscriber_count"])


def get_writer(writer_id: str) -> WriterProfile:
    """Get a writer's profile: subject, subscribers, how often they publish and the paid price."""
    return {**_writer(writer_id), "is_followed": writer_id in _followed()}


@write
def subscribe_writer(writer_id: str, plan: Literal["free", "paid"] = "free") -> Receipt:
    """Follow a writer on the free or paid plan; choosing the other plan changes it."""
    w, now = _writer(writer_id), _followed().get(writer_id)
    if now and now["plan"] == plan:
        raise ValueError(f"already on the {plan} plan: {writer_id}")
    _followed()[writer_id] = {"since": TODAY, "email_on": True, **(now or {}), "plan": plan}
    price = f", ${w['price_usd_per_month']:.2f} per month" if plan == "paid" else ""
    return receipt("subscription", f"{w['newsletter']} by {w['name']}: {plan} plan{price}", "substack" if plan == "paid" else None, id=writer_id)


@write
def unsubscribe_writer(writer_id: str) -> Receipt:
    """Stop following a writer; a paid plan ends too."""
    if _followed().pop(writer_id, None) is None:
        raise ValueError(f"not following: {writer_id}")
    return receipt("subscription", f"Unsubscribed from {_writer(writer_id)['newsletter']}", id=writer_id)


@write
def set_email_delivery(writer_id: str, enabled: bool) -> Receipt:
    """Turn emails from a followed writer on or off; posts still arrive in the app."""
    if writer_id not in _followed():
        raise ValueError(f"not following: {writer_id}")
    _followed()[writer_id]["email_on"] = enabled
    return receipt("email", f"Emails from {_writer(writer_id)['newsletter']} {'on' if enabled else 'off'}", id=writer_id)


def search_posts(query: str = "", writer_id: Optional[str] = None, unread_only: bool = False,
                 since: Optional[str] = None) -> list[Post]:
    """Search posts from followed writers, or from any one writer_id, newest first; since is the earliest date."""
    ids = _followed() if writer_id is None else [_writer(writer_id)["id"]]
    rows = [_post(r["id"]) for r in _ROWS
            if r["writer_id"] in ids and matches(query, r["title"], r["subtitle"], r["writer"], r["newsletter"], r["text"])
            and (since is None or r["published_at"][:10] >= since)]
    return [pick(r, Post) for r in rows if not (unread_only and r["is_read"])]


def get_post(post_id: str) -> PostDetail:
    """Get the text of one post with likes and comments; a paid-only post gives a preview without a paid plan."""
    r = _post(post_id)
    locked = r["is_paid_only"] and _followed().get(r["writer_id"], {}).get("plan") != "paid"
    liked = post_id in state("substack.liked", [])
    return {**r, "text": r["text"].split("\n\n")[0] if locked else r["text"], "is_preview": locked,
            "like_count": rng("substack-likes", post_id).randint(30, 600) + liked, "is_liked": liked,
            "comment_count": len(comments("substack", post_id, _COMMENTS)), "is_saved": post_id in state("substack.saved", ["sp6"])}


@write
def mark_post_read(post_id: str, read: bool = True) -> Receipt:
    """Mark a post as read, or as unread with read=False."""
    title = _post(post_id)["title"]
    state("substack.read", {})[post_id] = read
    return receipt("read", f"Marked as {'read' if read else 'unread'}: {title}", id=post_id)


@write
def like_post(post_id: str, liked: bool = True) -> Receipt:
    """Like a post, or take the like back with liked=False."""
    title = _post(post_id)["title"]
    toggle(state("substack.liked", []), post_id, liked)
    return receipt("like", f"{'Liked' if liked else 'Removed like from'} {title}", id=post_id)


@write
def save_post(post_id: str, saved: bool = True) -> Receipt:
    """Save a post for later, or remove it from the saved list with saved=False."""
    title = _post(post_id)["title"]
    toggle(state("substack.saved", ["sp6"]), post_id, saved)
    return receipt("saved", f"{'Saved' if saved else 'Removed from saved'}: {title}", id=post_id)


def list_saved_posts() -> list[Post]:
    """List the user's saved posts, last saved first."""
    return [pick(_post(i), Post) for i in state("substack.saved", ["sp6"])]


def list_comments(post_id: str) -> list[Comment]:
    """List comments on a post, newest first."""
    return comments("substack", _post(post_id)["id"], _COMMENTS)[::-1]


@write
def post_comment(post_id: str, text: str) -> Receipt:
    """Comment on a post."""
    title = _post(post_id)["title"]
    return receipt("comment", f"Comment on {title}: {text}", id=add_comment("substack", post_id, _COMMENTS, text))


@write
def delete_comment(comment_id: str) -> Receipt:
    """Delete one of the user's own comments."""
    return receipt("comment", f"Deleted comment: {drop_comment('substack', comment_id)}", id=comment_id)


def _notes() -> list:
    return state("substack.notes", [
        {"id": f"note-{'abcde'[n]}", "author": a, "text": t, "posted_at": d, "like_count": k, "shared_post_id": p,
         "shared_post_title": by_id(_ROWS, p, "post_id")["title"] if p else None, "is_mine": False}
        for n, (a, t, d, k, p) in enumerate(_NOTES)])


def list_notes(mine_only: bool = False, limit: int = 10) -> list[Note]:
    """List short posts from the Notes feed, newest first, or only the user's own."""
    return [n for n in _notes() if n["is_mine"] or not mine_only][:limit]


@write
def post_note(text: str, shared_post_id: Optional[str] = None) -> Receipt:
    """Publish a short note, optionally sharing a post (restack)."""
    title = _post(shared_post_id)["title"] if shared_post_id else None
    if not text.strip():
        raise ValueError("empty note")
    nid = new_id("note")
    _notes().insert(0, {"id": nid, "author": USER["name"], "text": text, "posted_at": NOW, "like_count": 0,
                        "shared_post_id": shared_post_id, "shared_post_title": title, "is_mine": True})
    return receipt("note", f"Note: {text}{f' (sharing {title})' if title else ''}", id=nid)


@write
def delete_note(note_id: str) -> Receipt:
    """Delete one of the user's own notes."""
    note = by_id(_notes(), note_id, "note_id")
    if not note["is_mine"]:
        raise ValueError("only the user's own note can be deleted")
    _notes().remove(note)
    return receipt("note", f"Deleted note: {note['text']}", id=note_id)
