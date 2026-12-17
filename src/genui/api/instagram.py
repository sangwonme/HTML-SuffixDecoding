"""Instagram: people, posts, stories, comments, saved posts, notifications and direct messages."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Literal, Optional, TypedDict

from ._communication import (ME, Comment, Message, Notification, add_comment, check_image, check_text, comments_of, find, find_mine,
                             has, newest, seed_comments, toggle)
from ._core import NOW, Receipt, new_id, receipt, state, write


class User(TypedDict):
    username: str
    name: str
    bio: str
    profile_image_url: str
    is_following: bool
    follows_me: bool
    follower_count: int


class Profile(User):
    following_count: int
    post_count: int
    url: str


class Post(TypedDict):
    id: str
    username: str
    image_url: str
    caption: str
    posted_at: str
    like_count: int
    comment_count: int
    is_liked: bool
    is_saved: bool
    url: str


class Story(TypedDict):
    id: str
    username: str
    image_url: str
    text: str
    posted_at: str
    expires_at: str


class DirectMessage(Message):
    id: str
    username: str                    # the other person in the chat
    shared_post_url: Optional[str]


_ME = "minseo.makes"
_USERS = [{"username": u, "name": n, "bio": b, "profile_image_url": f"/img/{u}/96/96", "follows_me": m, "followers": k, "following_count": g}
          for u, n, b, m, k, g in [
              (_ME, ME, "Student, maker, KSEF team", False, 312, 0), ("jaeseung.builds", "Jaeseung", "Robots and basketball", True, 428, 390),
              ("caitlin.draws", "Caitlin", "Sketchbook diary", True, 951, 310), ("geonwoo_run", "Geonwoo", "Running every morning", True, 276, 244),
              ("jiho.photo", "Jiho", "Film camera beginner", False, 503, 198), ("daily.seoul.walks", "Seoul Walks", "Quiet streets of Seoul", False, 48200, 120),
              ("tiny.kitchen.lab", "Tiny Kitchen", "Five-ingredient recipes", False, 31500, 85), ("plant.corner", "Plant Corner", "Easy house plants", True, 8700, 640)]]
_FOLLOWING = ["jaeseung.builds", "caitlin.draws", "geonwoo_run", "jiho.photo", "daily.seoul.walks"]
_POSTS = [{"id": i, "username": u, "image_url": f"/img/{i}/400/400", "caption": c, "posted_at": p, "likes": k} for i, u, c, p, k in [
    ("ig1", "jaeseung.builds", "First test drive of our robot", "2026-12-15T20:10", 84), ("ig2", "jaeseung.builds", "Practice day", "2026-12-12T18:30", 61),
    ("ig3", "caitlin.draws", "Page 40 of my sketchbook", "2026-12-16T08:05", 132), ("ig4", "geonwoo_run", "10 km before breakfast", "2026-12-14T07:40", 57),
    ("ig5", "jiho.photo", "Morning light in the library", "2026-12-13T09:15", 98), ("ig6", "daily.seoul.walks", "A snowy alley in Mapo", "2026-12-15T11:00", 1240),
    ("ig7", "tiny.kitchen.lab", "One-pan tofu rice", "2026-12-15T17:45", 860), ("ig8", "plant.corner", "How often I water my fern", "2026-12-11T13:20", 415),
    ("ig9", _ME, "Our poster is finally printed", "2026-12-15T21:20", 73), ("ig10", _ME, "Late night soldering", "2026-12-05T22:40", 65)]]
_COMMENTS = seed_comments([
    ("ig1", "caitlin.draws", "It moves!", "2026-12-15T20:25"), ("ig1", "geonwoo_run", "So smooth", "2026-12-15T21:02"),
    ("ig2", "jiho.photo", "Nice shot", "2026-12-12T19:00"), ("ig3", "jaeseung.builds", "Love the shading", "2026-12-16T08:20"),
    ("ig3", _ME, "Page 41 when?", "2026-12-16T08:41"), ("ig4", "jaeseung.builds", "How are you awake at that hour", "2026-12-14T08:15"),
    ("ig5", "caitlin.draws", "The light is beautiful", "2026-12-13T10:00"), ("ig6", "jiho.photo", "Which alley is this?", "2026-12-15T11:30"),
    ("ig6", "plant.corner", "So peaceful", "2026-12-15T12:10"), ("ig7", "caitlin.draws", "Trying this tonight", "2026-12-15T18:00"),
    ("ig8", "tiny.kitchen.lab", "I needed this, thanks", "2026-12-11T14:00"), ("ig9", "jaeseung.builds", "We did it!", "2026-12-15T21:30"),
    ("ig9", "caitlin.draws", "The colors came out great", "2026-12-15T21:44"), ("ig10", "geonwoo_run", "Go to sleep!", "2026-12-05T22:52")])
_STORIES = [{"id": f"st{n}", "username": u, "image_url": f"/img/st{n}/270/480", "text": t, "posted_at": p} for n, (u, t, p) in enumerate([
    ("jaeseung.builds", "Motor test number 12", "2026-12-15T19:50"), ("caitlin.draws", "Today's desk", "2026-12-16T07:30"),
    ("geonwoo_run", "5 degrees below zero, still running", "2026-12-16T06:40"), ("daily.seoul.walks", "Snow on the rooftops", "2026-12-15T16:20"),
    ("tiny.kitchen.lab", "Soup or rice?", "2026-12-16T08:30")], 1)]
_DIRECT = [{"id": f"di{n}", "username": u, "sender": s, "text": t, "sent_at": at, "shared_post_url": None} for n, (u, s, t, at) in enumerate([
    ("jaeseung.builds", "jaeseung.builds", "Did you see the test drive?", "2026-12-15T20:15"), ("jaeseung.builds", _ME, "Watching it now!", "2026-12-15T20:22"),
    ("caitlin.draws", "caitlin.draws", "Can I draw your robot?", "2026-12-14T19:05"), ("jiho.photo", "jiho.photo", "I'll send the team photos tonight", "2026-12-15T17:30")], 1)]
_NOTIFICATIONS = [{"id": f"no{n}", "type": k, "username": u, "text": t, "created_at": at} for n, (k, u, t, at) in enumerate([
    ("comment", "caitlin.draws", "commented: The colors came out great", "2026-12-15T21:44"), ("comment", "jaeseung.builds", "commented: We did it!", "2026-12-15T21:30"),
    ("like", "geonwoo_run", "liked your post: Our poster is finally printed", "2026-12-15T21:26"), ("follow", "plant.corner", "started following you", "2026-12-14T13:10"),
    ("mention", "jaeseung.builds", "mentioned you in a story", "2026-12-15T19:50"), ("like", "jiho.photo", "liked your post: Late night soldering", "2026-12-06T09:00")], 1)]


def _following() -> list:
    return state("instagram.following", _FOLLOWING)


def _posts() -> list:
    return state("instagram.posts", _POSTS)


def _comments() -> list:
    return state("instagram.comments", _COMMENTS)


def _person(username: Optional[str]) -> dict:
    """Raw user row; None and "me" mean the signed-in user."""
    return find(state("instagram.users", _USERS), "username", _ME if username in (None, "me") else username)


def _other(username: str) -> dict:
    u = _person(username)
    if u["username"] == _ME:
        raise ValueError("choose another person")
    return u


def _user(u: dict) -> User:
    on = u["username"] in _following()
    return {**{k: u[k] for k in ("username", "name", "bio", "profile_image_url", "follows_me")}, "is_following": on,
            "follower_count": u["followers"] + on - (u["username"] in _FOLLOWING)}


def _view(p: dict) -> Post:
    liked, saved = p["id"] in state("instagram.liked", ["ig3"]), p["id"] in state("instagram.saved", ["ig7", "ig5"])
    return {**{k: p[k] for k in ("id", "username", "image_url", "caption", "posted_at")}, "like_count": p["likes"] + liked,
            "comment_count": sum(c["post_id"] == p["id"] for c in _comments()), "is_liked": liked, "is_saved": saved,
            "url": f"https://www.instagram.com/p/{p['id']}/"}


def search_users(query: str = "", following_only: bool = False) -> list[User]:
    """Search people by name, username or bio, optionally only those the user follows."""
    return [_user(u) for u in state("instagram.users", _USERS) if u["username"] != _ME and has(query, u["username"], u["name"], u["bio"])
            and (u["username"] in _following() or not following_only)]


def get_profile(username: Optional[str] = None) -> Profile:
    """Get a profile with follower, following and post counts; without a username, the user's own."""
    u = _person(username)
    count = len(_following()) if u["username"] == _ME else u["following_count"]
    return {**_user(u), "following_count": count, "post_count": sum(p["username"] == u["username"] for p in _posts()),
            "url": f"https://www.instagram.com/{u['username']}/"}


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
    u = _other(username)
    toggle(_following(), username, following)
    return receipt("follow", f"{'Follow' if following else 'Unfollow'} {u['name']} (@{username})", id=username)


def list_posts(username: Optional[str] = None, limit: int = 10, query: str = "", feed: Literal["following", "explore"] = "following") -> list[Post]:
    """List the newest posts of one person ("me" for the user's own), of everyone the user follows, or of accounts not followed yet (explore)."""
    if username is not None:
        wanted = [_person(username)["username"]]
    else:
        wanted = [u["username"] for u in _USERS if u["username"] != _ME and (u["username"] in _following()) == (feed == "following")]
    return [_view(p) for p in newest([p for p in _posts() if p["username"] in wanted and has(query, p["caption"])], "posted_at", limit)]


@write
def create_post(caption: str, image_url: str = "/img/latest_photo/400/400") -> Receipt:
    """Publish a photo post; without image_url it uses the latest photo on the phone."""
    check_text(caption, 2200)
    check_image(image_url)
    pid = new_id("post")
    _posts().append({"id": pid, "username": _ME, "image_url": image_url, "caption": caption, "posted_at": NOW, "likes": 0})
    return receipt("post", f"Post: {caption}", id=pid)


@write
def update_post(post_id: str, caption: str) -> Receipt:
    """Change the caption of the user's own post."""
    check_text(caption, 2200)
    find_mine(_posts(), post_id, "username", _ME)["caption"] = caption
    return receipt("post", f"New caption: {caption}", id=post_id)


@write
def delete_post(post_id: str) -> Receipt:
    """Delete the user's own post."""
    p = find_mine(_posts(), post_id, "username", _ME)
    _posts().remove(p)
    return receipt("post", f"Delete post: {p['caption']}", id=post_id)


@write
def like_post(post_id: str, liked: bool = True) -> Receipt:
    """Like a post, or take the like back with liked=False."""
    p = find(_posts(), "id", post_id)
    toggle(state("instagram.liked", ["ig3"]), post_id, liked)
    return receipt("like", f"{'Like' if liked else 'Unlike'} @{p['username']}: {p['caption']}", id=post_id)


def list_saved_posts() -> list[Post]:
    """List the posts the user saved, last saved first."""
    posts = {p["id"]: p for p in _posts()}
    return [_view(posts[i]) for i in state("instagram.saved", ["ig7", "ig5"]) if i in posts][:12]


@write
def save_post(post_id: str, saved: bool = True) -> Receipt:
    """Save a post for later, or remove it from the saved posts with saved=False."""
    p = find(_posts(), "id", post_id)
    toggle(state("instagram.saved", ["ig7", "ig5"]), post_id, saved)
    return receipt("saved", f"{'Save' if saved else 'Unsave'} @{p['username']}: {p['caption']}", id=post_id)


def list_comments(post_id: str, limit: int = 12) -> list[Comment]:
    """List the comments on a post, newest first."""
    find(_posts(), "id", post_id)
    return comments_of(_comments(), post_id, limit)


@write
def post_comment(post_id: str, text: str) -> Receipt:
    """Comment on a post."""
    p = find(_posts(), "id", post_id)
    return receipt("comment", f"Comment to @{p['username']}: {text}", id=add_comment(_comments(), post_id, _ME, text))


@write
def delete_comment(comment_id: str) -> Receipt:
    """Delete the user's own comment."""
    c = find_mine(_comments(), comment_id, "author", _ME)
    _comments().remove(c)
    return receipt("comment", f"Delete comment: {c['text']}", id=comment_id)


def list_stories(username: Optional[str] = None) -> list[Story]:
    """List stories of the last 24 hours from one person ("me" for the user's own), or from followed people and the user."""
    wanted = [_person(username)["username"]] if username is not None else [_ME, *_following()]
    return [{**s, "expires_at": (datetime.fromisoformat(s["posted_at"]) + timedelta(days=1)).isoformat(timespec="minutes")}
            for s in newest([s for s in state("instagram.stories", _STORIES) if s["username"] in wanted], "posted_at", 12)]


@write
def create_story(text: str = "", image_url: str = "/img/latest_photo/270/480") -> Receipt:
    """Share a photo story for 24 hours; without image_url it uses the latest photo on the phone."""
    check_image(image_url)
    sid = new_id("story")
    state("instagram.stories", _STORIES).append({"id": sid, "username": _ME, "image_url": image_url, "text": text, "posted_at": NOW})
    return receipt("story", f"Story: {text or 'photo'}", id=sid)


def list_notifications(type: Literal["all", "like", "comment", "follow", "mention"] = "all") -> list[Notification]:
    """List likes, comments, follows and mentions the user received, newest first."""
    return newest([n for n in _NOTIFICATIONS if type in ("all", n["type"])], "created_at", 12)


def list_messages(username: Optional[str] = None, limit: int = 12) -> list[DirectMessage]:
    """List direct messages with one person, or the whole inbox, newest first."""
    if username is not None:
        _other(username)
    return newest([m for m in state("instagram.direct", _DIRECT) if username in (None, m["username"])], "sent_at", limit)


def _send(username: str, text: str, link: Optional[str]) -> str:
    mid = new_id("dm")
    state("instagram.direct", _DIRECT).append({"id": mid, "username": username, "sender": _ME, "text": text, "sent_at": NOW, "shared_post_url": link})
    return mid


@write
def send_message(username: str, text: str) -> Receipt:
    """Send a direct message (DM) to a person."""
    user = _other(username)
    check_text(text, 1000)
    return receipt("dm", f"DM to {user['name']} (@{username}): {text}", id=_send(username, text, None))


@write
def share_post(post_id: str, username: str, text: str = "") -> Receipt:
    """Send a post to a person as a direct message, with optional text."""
    user, p = _other(username), _view(find(_posts(), "id", post_id))
    return receipt("dm", f"Send @{p['username']}'s post to {user['name']}: {p['caption']}", id=_send(username, text or p["caption"], p["url"]))
