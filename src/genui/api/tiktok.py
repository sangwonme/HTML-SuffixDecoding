"""TikTok: videos, creators, comments, saved videos, own uploads, trends and screen time."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Literal, Optional, TypedDict

from ._communication import ME, Comment, add_comment, check_text, comments_of, find, find_mine, has, newest, toggle
from ._core import NOW, TODAY, Receipt, new_id, receipt, rng, state, write


class Video(TypedDict):
    id: str
    title: str
    hashtag: str
    creator: str           # username
    creator_name: str
    thumbnail_url: str
    duration_seconds: int
    posted_at: str
    view_count: int
    like_count: int
    comment_count: int
    is_liked: bool
    is_saved: bool
    visibility: Literal["everyone", "friends", "only_me"]
    url: str               # opens the video in the TikTok app


class WatchedVideo(Video):
    watched_at: str


class Creator(TypedDict):
    username: str
    name: str
    bio: str
    profile_image_url: str
    follower_count: int
    video_count: int
    is_following: bool


class Trend(TypedDict):
    hashtag: str
    view_count: int
    video_count: int
    description: str


class DayUsage(TypedDict):
    date: str
    minutes: int


class ScreenTime(TypedDict):
    daily_limit_minutes: Optional[int]
    today_minutes: int
    average_minutes: int      # per day over the 7 listed days
    days: list[DayUsage]      # the last 7 days, oldest first


_ME = "minseo.makes"
_FOLLOWING = ["mini.robot.lab", "cook.with.hana", "pocket.science", "court.drills"]
_CREATORS = [{"username": u, "name": n, "bio": b, "followers": f} for u, n, b, f in [
    (_ME, ME, "Small builds after school", 58), ("mini.robot.lab", "Mini Robot Lab", "Tiny robots, big mistakes", 84000),
    ("cook.with.hana", "Cook with Hana", "Meals in under 15 minutes", 312000), ("pocket.science", "Pocket Science", "One experiment a day", 530000),
    ("court.drills", "Court Drills", "Basketball basics", 97000), ("seoul.bites", "Seoul Bites", "Market food every weekend", 1200000),
    ("desk.makeover", "Desk Makeover", "Tidy desks on a budget", 410000)]]
_VIDEOS = [{"id": i, "title": t, "hashtag": h, "creator": c, "duration_seconds": d, "posted_at": p, "view_count": v, "visibility": s}
           for i, t, h, c, d, p, v, s in [
    ("tt01", "Building a line-following robot", "#robotics", "mini.robot.lab", 58, "2026-12-16T08:30", 12400, "everyone"),
    ("tt02", "10-minute kimchi fried rice", "#easyrecipe", "cook.with.hana", 45, "2026-12-16T07:15", 48200, "everyone"),
    ("tt03", "Why ice floats", "#science", "pocket.science", 37, "2026-12-15T21:00", 90300, "everyone"),
    ("tt04", "3 dribbling drills for beginners", "#basketball", "court.drills", 52, "2026-12-15T18:20", 31800, "everyone"),
    ("tt05", "Soldering without mistakes", "#robotics", "mini.robot.lab", 64, "2026-12-14T19:45", 22700, "everyone"),
    ("tt06", "Easy egg sandwich for school", "#easyrecipe", "cook.with.hana", 33, "2026-12-13T07:30", 120500, "everyone"),
    ("tt07", "A rainbow in a glass of water", "#science", "pocket.science", 29, "2026-12-12T20:10", 67400, "everyone"),
    ("tt08", "Free throw routine", "#basketball", "court.drills", 41, "2026-12-11T17:00", 18900, "everyone"),
    ("tt09", "Tteokbokki market tour", "#streetfood", "seoul.bites", 60, "2026-12-16T09:00", 210000, "everyone"),
    ("tt10", "Cheap desk setup for students", "#desksetup", "desk.makeover", 48, "2026-12-15T12:40", 154000, "everyone"),
    ("tt11", "Best winter street snacks", "#streetfood", "seoul.bites", 55, "2026-12-13T18:00", 98700, "everyone"),
    ("tt12", "Our poster in 20 seconds", "#science", _ME, 20, "2026-12-15T22:00", 640, "everyone"),
    ("tt13", "First robot arm test", "#robotics", _ME, 31, "2026-12-06T21:10", 1280, "friends")]]
_HISTORY = [("tt03", "2026-12-15T22:40"), ("tt10", "2026-12-15T22:38"), ("tt06", "2026-12-14T21:15"), ("tt08", "2026-12-12T18:05")]
_TRENDS = [("#streetfood", 820000000, 540000, "Market snacks and winter food stalls"), ("#easyrecipe", 610000000, 730000, "Short recipes for busy days"),
           ("#desksetup", 340000000, 210000, "Tidy and cozy study desks"), ("#science", 290000000, 260000, "Simple experiments at home"),
           ("#basketball", 270000000, 480000, "Drills, shots and practice clips"), ("#robotics", 95000000, 62000, "Small robots built at home or school")]
_FANS = [("mina.reads", "This helped a lot, thank you"), ("oh.haneul", "Saving this for later"), ("slow.morning", "I tried it and it works"),
         ("blue.backpack", "Part two please"), ("lemon.tea", "So satisfying to watch"), ("kite.day", "Sent this to my brother"),
         ("paper.plane", "What camera do you use?"), ("small.steps", "Finally a clear explanation")]
_MINUTES = [64, 48, 71, 39, 92, 85, 22]  # the last day is today


def _following() -> list:
    return state("tiktok.following", _FOLLOWING)


def _videos() -> list:
    return state("tiktok.videos", _VIDEOS)


def _creator(username: str) -> dict:
    return find(_CREATORS, "username", _ME if username == "me" else username)


def _seed_comments(v: dict) -> list:
    """Generated comments of a video, posted between its upload and now."""
    g, start = rng("tiktok-comments", v["id"]), datetime.fromisoformat(v["posted_at"])
    span = int((datetime.fromisoformat(NOW) - start).total_seconds() // 60)
    return [{"id": f"{v['id']}-c{n}", "post_id": v["id"], "author": a, "text": t,
             "posted_at": (start + timedelta(minutes=g.randint(1, span - 1))).isoformat(timespec="minutes")}
            for n, (a, t) in enumerate(g.sample(_FANS, 5), 1)]


_COMMENTS = [c for v in _VIDEOS for c in _seed_comments(v)]


def _comments() -> list:
    return state("tiktok.comments", _COMMENTS)


def _view(v: dict) -> Video:
    liked, saved = v["id"] in state("tiktok.liked", ["tt03"]), v["id"] in state("tiktok.saved", ["tt06", "tt10"])
    likes = round(v["view_count"] * rng("tiktok-likes", v["id"]).uniform(0.06, 0.14))
    return {**v, "creator_name": _creator(v["creator"])["name"], "thumbnail_url": f"/img/{v['id']}/270/480", "like_count": likes + liked,
            "comment_count": likes // 40 + sum(c["post_id"] == v["id"] for c in _comments()), "is_liked": liked, "is_saved": saved,
            "url": f"https://www.tiktok.com/@{v['creator']}/video/{v['id']}"}


def list_videos(feed: Literal["following", "all"] = "following", query: str = "", creator: Optional[str] = None,
                sort: Literal["newest", "most_viewed"] = "newest", limit: int = 10) -> list[Video]:
    """List videos from followed creators, from all of TikTok, or from one creator ("me" for the user's own); query matches title and hashtag."""
    name = _creator(creator)["username"] if creator is not None else None
    hidden = state("tiktok.not_interested", [])
    rows = [v for v in _videos() if has(query, v["title"], v["hashtag"], _creator(v["creator"])["name"])
            and (v["creator"] == name if name else v["creator"] != _ME and v["id"] not in hidden and (feed == "all" or v["creator"] in _following()))]
    return [_view(v) for v in newest(rows, "posted_at" if sort == "newest" else "view_count", limit)]


def search_creators(query: str = "", following_only: bool = False) -> list[Creator]:
    """Search creators by name, username or bio, optionally only those the user follows."""
    on = {c["username"]: c["username"] in _following() for c in _CREATORS}
    return [{"username": c["username"], "name": c["name"], "bio": c["bio"], "profile_image_url": f"/img/{c['username']}/96/96",
             "follower_count": c["followers"] + on[c["username"]] - (c["username"] in _FOLLOWING),
             "video_count": sum(v["creator"] == c["username"] for v in _videos()), "is_following": on[c["username"]]}
            for c in _CREATORS if c["username"] != _ME and has(query, c["username"], c["name"], c["bio"]) and (on[c["username"]] or not following_only)]


@write
def follow_creator(username: str, following: bool = True) -> Receipt:
    """Follow a creator, or unfollow with following=False."""
    c = _creator(username)
    if c["username"] == _ME:
        raise ValueError("choose another creator")
    toggle(_following(), username, following)
    return receipt("follow", f"{'Follow' if following else 'Unfollow'} {c['name']} (@{username})", id=username)


@write
def like_video(video_id: str, liked: bool = True) -> Receipt:
    """Like a video, or take the like back with liked=False."""
    v = find(_videos(), "id", video_id)
    toggle(state("tiktok.liked", ["tt03"]), video_id, liked)
    return receipt("like", f"{'Like' if liked else 'Unlike'}: {v['title']}", id=video_id)


def list_saved_videos() -> list[Video]:
    """List the videos in the user's favorites, last saved first."""
    videos = {v["id"]: v for v in _videos()}
    return [_view(videos[i]) for i in state("tiktok.saved", ["tt06", "tt10"]) if i in videos][:12]


@write
def save_video(video_id: str, saved: bool = True) -> Receipt:
    """Add a video to favorites, or remove it with saved=False."""
    v = find(_videos(), "id", video_id)
    toggle(state("tiktok.saved", ["tt06", "tt10"]), video_id, saved)
    return receipt("saved", f"{'Save' if saved else 'Unsave'}: {v['title']}", id=video_id)


@write
def mark_not_interested(video_id: str) -> Receipt:
    """Hide a video from the feeds because the user is not interested in it."""
    v = find(_videos(), "id", video_id)
    toggle(state("tiktok.not_interested", []), video_id, True)
    return receipt("feed", f"Not interested: {v['title']}", id=video_id)


def list_comments(video_id: str, limit: int = 10) -> list[Comment]:
    """List recent comments on a video, newest first; Video.comment_count is the total."""
    find(_videos(), "id", video_id)
    return comments_of(_comments(), video_id, limit)


@write
def post_comment(video_id: str, text: str) -> Receipt:
    """Comment on a video."""
    v = find(_videos(), "id", video_id)
    check_text(text, 150)
    return receipt("comment", f"Comment on {v['title']}: {text}", id=add_comment(_comments(), video_id, _ME, text))


@write
def delete_comment(comment_id: str) -> Receipt:
    """Delete the user's own comment."""
    c = find_mine(_comments(), comment_id, "author", _ME)
    _comments().remove(c)
    return receipt("comment", f"Delete comment: {c['text']}", id=comment_id)


@write
def upload_video(title: str, hashtag: str = "", visibility: Literal["everyone", "friends", "only_me"] = "everyone") -> Receipt:
    """Upload the latest video on the phone with a title, a hashtag and who can see it."""
    check_text(title, 150)
    vid = new_id("video")
    _videos().append({"id": vid, "title": title, "hashtag": f"#{hashtag.lstrip('#')}" if hashtag else "", "creator": _ME, "duration_seconds": 30,
                      "posted_at": NOW, "view_count": 0, "visibility": visibility})
    return receipt("video", f"Upload: {title} (visible to {visibility})", id=vid)


@write
def update_video(video_id: str, title: Optional[str] = None, visibility: Optional[Literal["everyone", "friends", "only_me"]] = None) -> Receipt:
    """Change the title of the user's own video or who can see it."""
    v = find_mine(_videos(), video_id, "creator", _ME)
    if title is not None:
        check_text(title, 150)
    v.update(title=title or v["title"], visibility=visibility or v["visibility"])
    return receipt("video", f"{v['title']} (visible to {v['visibility']})", id=video_id)


@write
def delete_video(video_id: str) -> Receipt:
    """Delete the user's own video."""
    v = find_mine(_videos(), video_id, "creator", _ME)
    _videos().remove(v)
    return receipt("video", f"Delete video: {v['title']}", id=video_id)


def list_trending_hashtags() -> list[Trend]:
    """List trending hashtags, most viewed first; find their videos with list_videos(feed="all", query=hashtag)."""
    return [{"hashtag": h, "view_count": v, "video_count": n, "description": d} for h, v, n, d in _TRENDS]


def list_watch_history() -> list[WatchedVideo]:
    """List the videos the user watched, last watched first."""
    videos = {v["id"]: v for v in _videos()}
    return [{**_view(videos[i]), "watched_at": at} for i, at in state("tiktok.history", _HISTORY) if i in videos]


@write
def delete_watch_history(video_id: Optional[str] = None) -> Receipt:
    """Delete one video from the watch history, or the whole history without a video_id."""
    rows = state("tiktok.history", _HISTORY)
    if video_id is not None and video_id not in {i for i, _ in rows}:
        raise ValueError(f"not in the watch history: {video_id}")
    rows[:] = [r for r in rows if video_id is not None and r[0] != video_id]
    return receipt("history", f"Delete from watch history: {find(_videos(), 'id', video_id)['title'] if video_id else 'all videos'}")


def get_screen_time() -> ScreenTime:
    """Get the user's TikTok minutes for the last 7 days and the daily limit."""
    start = date.fromisoformat(TODAY) - timedelta(days=len(_MINUTES) - 1)
    return {"daily_limit_minutes": state("tiktok.limit", {"minutes": None})["minutes"], "today_minutes": _MINUTES[-1],
            "average_minutes": round(sum(_MINUTES) / len(_MINUTES)),
            "days": [{"date": (start + timedelta(days=n)).isoformat(), "minutes": m} for n, m in enumerate(_MINUTES)]}


@write
def set_screen_time_limit(minutes: Optional[int] = 60) -> Receipt:
    """Set a daily screen time limit in minutes, or remove it with None."""
    if minutes is not None and not 1 <= minutes <= 1440:
        raise ValueError("minutes must be 1-1440")
    state("tiktok.limit", {"minutes": None})["minutes"] = minutes
    return receipt("limit", f"Daily limit: {minutes} minutes" if minutes else "Daily limit off")
