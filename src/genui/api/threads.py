"""Threads: profiles, text posts, replies, reposts, saved posts, notifications and insights."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Literal, Optional, TypedDict

from ._communication import (ME, Comment, Notification, add_comment, check_text, comments_of, find, find_mine, has, newest,
                             seed_comments, toggle)
from ._core import NOW, TODAY, Receipt, new_id, receipt, rng, state, write


class Profile(TypedDict):
    username: str
    name: str
    bio: str
    profile_image_url: str
    follower_count: int
    is_following: bool
    is_muted: bool


class Post(TypedDict):
    id: str
    username: str
    text: str
    posted_at: str
    like_count: int
    reply_count: int
    repost_count: int
    is_liked: bool
    is_saved: bool
    is_pinned: bool               # at the top of the author's profile
    who_can_reply: Literal["everyone", "followers", "mentioned"]
    shared_post: Optional[str]    # "@user: text" of the post this one reposts or quotes


class Insights(TypedDict):
    from_date: str
    to_date: str
    view_count: int
    like_count: int
    reply_count: int
    repost_count: int
    new_follower_count: int
    top_post: Optional[str]       # text of the most liked post in the period


_ME = "minseo.makes"
_FOLLOWING = ["jaeseung.builds", "caitlin.draws", "geonwoo_run", "jiho.photo"]
_PROFILES = [{"username": u, "name": n, "bio": b, "profile_image_url": f"/img/{u}/96/96", "followers": f} for u, n, b, f in [
    (_ME, ME, "Student, maker, KSEF team", 214), ("jaeseung.builds", "Jaeseung", "Robots and basketball", 301),
    ("caitlin.draws", "Caitlin", "Sketchbook diary", 528), ("geonwoo_run", "Geonwoo", "Running every morning", 187),
    ("jiho.photo", "Jiho", "Film camera beginner", 243), ("slow.reader", "Slow Reader", "One book a month", 5400),
    ("bus.window", "Bus Window", "Small things seen on the way home", 9100)]]
_POSTS = [{"id": i, "username": u, "text": t, "posted_at": p, "likes": k, "reposts": r, "who_can_reply": "everyone", "shared_post": None}
          for i, u, t, p, k, r in [
    ("th1", _ME, "Poster printed. One more rehearsal to go.", "2026-12-15T21:30", 32, 2), ("th2", _ME, "Debugging is just asking better questions.", "2026-12-10T22:05", 45, 7),
    ("th3", "jaeseung.builds", "The robot finally turns left.", "2026-12-16T08:20", 58, 4), ("th4", "caitlin.draws", "Drawing hands is still hard.", "2026-12-15T19:10", 77, 5),
    ("th5", "geonwoo_run", "Cold morning, good run.", "2026-12-16T07:05", 29, 1), ("th6", "jiho.photo", "Developed my first roll of film!", "2026-12-14T16:40", 63, 3),
    ("th7", "slow.reader", "Finished a book I started in spring.", "2026-12-15T20:00", 410, 22), ("th8", "bus.window", "A dog in a yellow raincoat got the front seat today.", "2026-12-16T08:50", 980, 64),
    ("th9", _ME, "Week one of the project: everything is on fire, politely.", "2026-11-28T20:15", 51, 6)]]
_REPLIES = seed_comments([
    ("th1", "jaeseung.builds", "Rehearsal at lunch?", "2026-12-15T21:41"), ("th1", "caitlin.draws", "You've got this", "2026-12-15T22:03"),
    ("th2", "jiho.photo", "Putting this on my wall", "2026-12-10T22:30"), ("th2", "geonwoo_run", "And better coffee", "2026-12-11T07:10"),
    ("th3", _ME, "Right turns next week!", "2026-12-16T08:31"), ("th3", "geonwoo_run", "Progress!", "2026-12-16T08:45"),
    ("th4", "jiho.photo", "Yours look great though", "2026-12-15T19:30"), ("th5", "jaeseung.builds", "Respect", "2026-12-16T07:40"),
    ("th6", "caitlin.draws", "Show us!", "2026-12-14T17:00"), ("th7", "bus.window", "That counts double", "2026-12-15T20:20"),
    ("th8", "slow.reader", "Best seat for the best passenger", "2026-12-16T09:05"), ("th9", "jaeseung.builds", "Very politely", "2026-11-28T20:40")])
_NOTIFICATIONS = [{"id": f"tn{n}", "type": k, "username": u, "text": t, "created_at": at} for n, (k, u, t, at) in enumerate([
    ("reply", "caitlin.draws", "replied: You've got this", "2026-12-15T22:03"), ("reply", "jaeseung.builds", "replied: Rehearsal at lunch?", "2026-12-15T21:41"),
    ("like", "jiho.photo", "liked: Poster printed. One more rehearsal to go.", "2026-12-15T21:50"), ("follow", "slow.reader", "started following you", "2026-12-13T12:00"),
    ("mention", "geonwoo_run", "mentioned you: @minseo.makes good luck this week", "2026-12-14T07:20")], 1)]


def _following() -> list:
    return state("threads.following", _FOLLOWING)


def _posts() -> list:
    return state("threads.posts", _POSTS)


def _replies() -> list:
    return state("threads.replies", _REPLIES)


def _muted() -> list:
    return state("threads.muted", [])


def _person(username: Optional[str]) -> dict:
    """Raw profile row; None and "me" mean the signed-in user."""
    return find(state("threads.profiles", _PROFILES), "username", _ME if username in (None, "me") else username)


def _other(username: str) -> dict:
    p = _person(username)
    if p["username"] == _ME:
        raise ValueError("choose another person")
    return p


def _profile(p: dict) -> Profile:
    on = p["username"] in _following()
    return {**{k: p[k] for k in ("username", "name", "bio", "profile_image_url")}, "is_following": on, "is_muted": p["username"] in _muted(),
            "follower_count": p["followers"] + on - (p["username"] in _FOLLOWING)}


def _view(p: dict) -> Post:
    liked = p["id"] in state("threads.liked", ["th4"])
    return {**{k: p[k] for k in ("id", "username", "text", "posted_at", "who_can_reply", "shared_post")}, "like_count": p["likes"] + liked,
            "reply_count": sum(r["post_id"] == p["id"] for r in _replies()), "repost_count": p["reposts"], "is_liked": liked,
            "is_saved": p["id"] in state("threads.saved", ["th7"]), "is_pinned": p["id"] in state("threads.pinned", ["th2"])}


def _add(text: str, who_can_reply: str = "everyone", shared_post: Optional[str] = None) -> str:
    pid = new_id("post")
    _posts().append({"id": pid, "username": _ME, "text": text, "posted_at": NOW, "likes": 0, "reposts": 0, "who_can_reply": who_can_reply,
                     "shared_post": shared_post})
    return pid


def get_profile(username: Optional[str] = None) -> Profile:
    """Get a profile; without a username, the signed-in user's own."""
    return _profile(_person(username))


def search_profiles(query: str = "", following_only: bool = False) -> list[Profile]:
    """Search people by name, username or bio, optionally only those the user follows."""
    return [_profile(p) for p in state("threads.profiles", _PROFILES) if p["username"] != _ME and has(query, p["username"], p["name"], p["bio"])
            and (p["username"] in _following() or not following_only)]


@write
def update_profile(name: Optional[str] = None, bio: Optional[str] = None) -> Receipt:
    """Change the name or bio on the user's own profile."""
    if not (name or bio) or len(bio or "") > 150 or len(name or "") > 30:
        raise ValueError("give a name (up to 30 characters) or a bio (up to 150)")
    _person(None).update({k: v for k, v in {"name": name, "bio": bio}.items() if v})
    return receipt("profile", "Profile: " + ", ".join(v for v in (name, bio) if v), id=_ME)


@write
def follow_user(username: str, following: bool = True) -> Receipt:
    """Follow a person, or unfollow with following=False."""
    p = _other(username)
    toggle(_following(), username, following)
    return receipt("follow", f"{'Follow' if following else 'Unfollow'} {p['name']} (@{username})", id=username)


@write
def mute_user(username: str, muted: bool = True) -> Receipt:
    """Hide a person's posts from the feed without unfollowing, or show them again with muted=False."""
    p = _other(username)
    toggle(_muted(), username, muted)
    return receipt("mute", f"{'Mute' if muted else 'Unmute'} {p['name']} (@{username})", id=username)


def list_posts(username: Optional[str] = None, query: str = "", limit: int = 10, following_only: bool = False) -> list[Post]:
    """List the newest posts of one person ("me" for the user's own, pinned first), of the whole feed, or of followed people; query searches the text."""
    name = _person(username)["username"] if username is not None else None
    rows = [_view(p) for p in newest(_posts(), "posted_at", 999) if has(query, p["text"])
            and (p["username"] == name if name else p["username"] not in _muted() and (p["username"] in _following() or not following_only))]
    return (sorted(rows, key=lambda p: not p["is_pinned"]) if name else rows)[:limit]


@write
def create_post(text: str, who_can_reply: Literal["everyone", "followers", "mentioned"] = "everyone") -> Receipt:
    """Publish a text post of up to 500 characters on the signed-in user's profile."""
    check_text(text, 500)
    return receipt("thread", f"@{_ME}: {text} (replies: {who_can_reply})", id=_add(text, who_can_reply))


@write
def update_post(post_id: str, text: str) -> Receipt:
    """Edit the text of the user's own post."""
    check_text(text, 500)
    find_mine(_posts(), post_id, "username", _ME)["text"] = text
    return receipt("thread", f"Edit post: {text}", id=post_id)


@write
def delete_post(post_id: str) -> Receipt:
    """Delete the user's own post."""
    p = find_mine(_posts(), post_id, "username", _ME)
    _posts().remove(p)
    return receipt("thread", f"Delete post: {p['text'] or p['shared_post']}", id=post_id)


@write
def pin_post(post_id: str, pinned: bool = True) -> Receipt:
    """Pin the user's own post to the top of the profile, replacing the pinned one, or unpin it with pinned=False."""
    p, ids = find_mine(_posts(), post_id, "username", _ME), state("threads.pinned", ["th2"])
    if pinned:
        ids.clear()
    toggle(ids, post_id, pinned)
    return receipt("pin", f"{'Pin' if pinned else 'Unpin'}: {p['text']}", id=post_id)


@write
def share_post(post_id: str, text: str = "") -> Receipt:
    """Repost a post on the user's profile, or quote it by adding text."""
    if len(text) > 500:
        raise ValueError("text must have at most 500 characters")
    p = find(_posts(), "id", post_id)
    p["reposts"] += 1
    return receipt("thread", f"{'Quote' if text else 'Repost'} @{p['username']}: {p['text']}" + (f" with: {text}" if text else ""),
                   id=_add(text, shared_post=f"@{p['username']}: {p['text']}"))


@write
def like_post(post_id: str, liked: bool = True) -> Receipt:
    """Like a post, or take the like back with liked=False."""
    p = find(_posts(), "id", post_id)
    toggle(state("threads.liked", ["th4"]), post_id, liked)
    return receipt("like", f"{'Like' if liked else 'Unlike'} @{p['username']}: {p['text']}", id=post_id)


def list_saved_posts() -> list[Post]:
    """List the posts the user saved, last saved first."""
    posts = {p["id"]: p for p in _posts()}
    return [_view(posts[i]) for i in state("threads.saved", ["th7"]) if i in posts][:12]


@write
def save_post(post_id: str, saved: bool = True) -> Receipt:
    """Save a post for later, or remove it from the saved posts with saved=False."""
    p = find(_posts(), "id", post_id)
    toggle(state("threads.saved", ["th7"]), post_id, saved)
    return receipt("saved", f"{'Save' if saved else 'Unsave'} @{p['username']}: {p['text']}", id=post_id)


def list_replies(post_id: str, limit: int = 12) -> list[Comment]:
    """List the replies to a post, newest first."""
    find(_posts(), "id", post_id)
    return comments_of(_replies(), post_id, limit)


@write
def reply_post(post_id: str, text: str) -> Receipt:
    """Reply to a post."""
    p = find(_posts(), "id", post_id)
    return receipt("reply", f"Reply to @{p['username']}: {text}", id=add_comment(_replies(), post_id, _ME, text))


@write
def delete_reply(reply_id: str) -> Receipt:
    """Delete the user's own reply."""
    r = find_mine(_replies(), reply_id, "author", _ME)
    _replies().remove(r)
    return receipt("reply", f"Delete reply: {r['text']}", id=reply_id)


def list_notifications(type: Literal["all", "like", "reply", "follow", "mention"] = "all") -> list[Notification]:
    """List likes, replies, follows and mentions the user received, newest first."""
    return newest([n for n in _NOTIFICATIONS if type in ("all", n["type"])], "created_at", 12)


def get_insights(days: int = 7) -> Insights:
    """Get views, likes, replies, reposts and new followers of the user's own posts published in the last days (1-90)."""
    if not 1 <= days <= 90:
        raise ValueError("days must be 1-90")
    start = (date.fromisoformat(TODAY) - timedelta(days=days - 1)).isoformat()
    rows = [_view(p) for p in _posts() if p["username"] == _ME and p["posted_at"][:10] >= start]
    total = {k: sum(p[k] for p in rows) for k in ("like_count", "reply_count", "repost_count")}
    return {"from_date": start, "to_date": TODAY, **total,
            "view_count": sum(p["like_count"] * rng("threads-views", p["id"]).randint(9, 16) for p in rows),
            "new_follower_count": sum(rng("threads-followers", days_ago).randint(0, 2) for days_ago in range(days)),
            "top_post": max(rows, key=lambda p: p["like_count"])["text"] if rows else None}
