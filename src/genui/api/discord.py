"""Discord: servers, channels, messages, direct messages, members and events."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from ._communication import ME, Message, Reaction, check_text, check_when, find, find_mine, has, newest, toggle
from ._core import NOW, Receipt, new_id, receipt, state, write


class Server(TypedDict):
    id: str
    name: str
    description: str
    icon_url: str
    member_count: int
    online_count: int
    my_role: Literal["owner", "admin", "member"]


class Channel(TypedDict):
    id: str
    name: str
    topic: str
    server_id: str
    server_name: str
    is_muted: bool


class ChannelMessage(Message):
    id: str
    channel_id: str
    channel_name: str
    server_name: str
    reply_to: Optional[str]  # text of the message this one answers
    reactions: list[Reaction]
    is_pinned: bool
    is_edited: bool


class DirectMessage(Message):
    id: str
    friend: str


class Member(TypedDict):
    name: str
    role: Literal["owner", "admin", "member"]
    status: Literal["online", "idle", "do_not_disturb", "offline"]
    status_text: str


class Event(TypedDict):
    id: str
    server_id: str
    server_name: str
    name: str
    date: str
    time: str
    location: str
    host: str
    going: list[str]


_SERVERS = [("s1", "Science Club", "Robots, chemistry and school projects"), ("s2", "Game Night", "Casual games every Friday"),
            ("s3", "Study Hall", "Homework help and exam plans"), ("s4", "Chess Corner", "Friendly matches and puzzles")]
_INVITES = {"chess-corner": "s4"}  # discord.gg/<code>
_CHANNELS = [{"id": i, "name": n, "topic": t, "server_id": s} for i, n, t, s in [
    ("d1", "general", "Everyday chat and announcements", "s1"), ("d2", "robotics", "Robot builds, meetings and parts", "s1"),
    ("d3", "chemistry", "Lab schedule and safety", "s1"), ("d4", "help-desk", "Ask for help with projects", "s1"),
    ("d5", "lobby", "Say hi", "s2"), ("d6", "find-a-team", "Look for teammates", "s2"),
    ("d7", "homework", "Questions about assignments", "s3"), ("d8", "exam-prep", "Plans and practice tests", "s3"),
    ("d9", "matches", "Find an opponent", "s4"), ("d10", "puzzles", "A new puzzle every day", "s4")]]
_MESSAGES = [{"id": f"dm{n}", "channel_id": c, "sender": s, "text": t, "sent_at": at, "reply_to": None, "reactions": [], "is_pinned": p,
              "is_edited": False} for n, (c, s, t, at, p) in enumerate([
    ("d1", "Caitlin", "Club photos are up!", "2026-12-15T17:00", False), ("d1", "Jiho", "They look great", "2026-12-15T17:12", False),
    ("d1", "Hana", "Anyone who likes chess: discord.gg/chess-corner", "2026-12-14T12:30", False),
    ("d2", "Jaeseung", "Parts list and wiring guide are in the club drive", "2026-12-01T16:00", True),
    ("d2", "Jaeseung", "The new motor arrived", "2026-12-15T19:40", False),
    ("d2", "Geonwoo", "Nice, let's test it tonight", "2026-12-15T19:52", False),
    ("d2", "Jaeseung", "What time is the meeting?", "2026-12-16T09:15", False),
    ("d3", "Caitlin", "Lab is open on Thursday", "2026-12-14T16:30", False),
    ("d4", "Jiho", "@Minseo can you check my wiring diagram?", "2026-12-15T21:05", False),
    ("d5", "Geonwoo", "Anyone on tonight?", "2026-12-15T20:10", False), ("d6", "Jiho", "Need one more player for Friday", "2026-12-15T22:00", False),
    ("d7", "Caitlin", "Is problem 6 due tomorrow?", "2026-12-15T18:20", False), ("d7", "Jaeseung", "Yes, 1 to 6", "2026-12-15T18:24", False),
    ("d7", ME, "I can explain problem 4 after class", "2026-12-15T18:30", False),
    ("d8", "Geonwoo", "Practice test on Saturday at 10", "2026-12-14T20:45", True),
    ("d9", "Leo", "Looking for a 10-minute match", "2026-12-15T19:00", False), ("d10", "Hana", "White to move, mate in two", "2026-12-16T08:00", False),
], 1)]
_DIRECT = [{"id": f"dd{n}", "friend": f, "sender": s, "text": t, "sent_at": at} for n, (f, s, t, at) in enumerate([
    ("Jaeseung", "Jaeseung", "Can you bring the screwdriver set?", "2026-12-15T20:30"), ("Jaeseung", ME, "Yes, it's in my bag", "2026-12-15T20:34"),
    ("Hana", "Hana", "Want to join the chess server?", "2026-12-14T12:35"), ("Jiho", "Jiho", "Are you playing on Friday?", "2026-12-15T22:03")], 1)]
_PEOPLE = {ME: ("online", ""), "Jaeseung": ("online", "Building"), "Caitlin": ("idle", "Drawing"), "Geonwoo": ("offline", ""),
           "Jiho": ("do_not_disturb", "Studying"), "Hana": ("online", "Solving puzzles"), "Leo": ("offline", "")}
_MEMBERS = {"s1": {ME: "admin", "Jaeseung": "owner", "Caitlin": "member", "Geonwoo": "member", "Jiho": "member", "Hana": "member"},
            "s2": {"Geonwoo": "owner", "Jiho": "admin", ME: "member", "Leo": "member"},
            "s3": {ME: "owner", "Caitlin": "admin", "Jaeseung": "member", "Geonwoo": "member"},
            "s4": {"Hana": "owner", "Leo": "member"}}
_EVENTS = [{"id": i, "server_id": s, "name": n, "date": d, "time": t, "location": lo, "host": h, "going": g} for i, s, n, d, t, lo, h, g in [
    ("de1", "s1", "Robot build night", "2026-12-17", "19:30", "Maker room", "Jaeseung", ["Jaeseung", "Geonwoo"]),
    ("de2", "s2", "Friday game night", "2026-12-18", "20:00", "Voice channel", "Geonwoo", ["Geonwoo", "Jiho", "Leo"]),
    ("de3", "s3", "Practice test", "2026-12-19", "10:00", "Library room 2", ME, [ME, "Geonwoo", "Caitlin"]),
    ("de4", "s1", "Chemistry safety talk", "2026-12-22", "16:00", "Lab 1", "Caitlin", ["Caitlin", "Hana"])]]


def _members() -> dict:
    return state("discord.members", _MEMBERS)


def _people() -> dict:
    return state("discord.people", _PEOPLE)


def _messages() -> list:
    return state("discord.messages", _MESSAGES)


def _events() -> list:
    return state("discord.events", _EVENTS)


def _server(server_id: str, manage: bool = False) -> dict:
    """A joined server; manage=True also needs the owner or admin role."""
    row = find([{"id": i, "name": n, "description": d} for i, n, d in _SERVERS if ME in _members()[i]], "id", server_id)
    if manage and _members()[server_id][ME] == "member":
        raise ValueError(f"only admins of {row['name']} can do this")
    return row


def _channels() -> list[Channel]:
    muted, names = state("discord.muted", ["d5"]), {i: n for i, n, _ in _SERVERS}
    return [{**c, "server_name": names[c["server_id"]], "is_muted": c["id"] in muted}
            for c in state("discord.channels", _CHANNELS) if ME in _members()[c["server_id"]]]


def _message(message_id: str) -> dict:
    """A message in a channel the user can see."""
    m = find(_messages(), "id", message_id)
    find(_channels(), "id", m["channel_id"])
    return m


def list_servers(query: str = "") -> list[Server]:
    """List the servers the user has joined."""
    return [{"id": i, "name": n, "description": d, "icon_url": f"/img/discord/{i}.png", "member_count": len(_members()[i]),
             "online_count": sum(_people()[m][0] != "offline" for m in _members()[i]), "my_role": _members()[i][ME]}
            for i, n, d in _SERVERS if ME in _members()[i] and has(query, n, d)]


@write
def join_server(invite_link: str) -> Receipt:
    """Join a server with an invite link such as discord.gg/abc."""
    sid = _INVITES.get(invite_link.rstrip("/").split("/")[-1])
    if sid is None or ME in _members()[sid]:
        raise ValueError("the invite is invalid, or the user is already a member")
    _members()[sid][ME] = "member"
    return receipt("server", f"Join {_server(sid)['name']}", id=sid)


@write
def leave_server(server_id: str) -> Receipt:
    """Leave a server; owners cannot leave their own."""
    s = _server(server_id)
    if _members()[server_id][ME] == "owner":
        raise ValueError("the owner cannot leave the server")
    del _members()[server_id][ME]
    for e in _events():
        if e["server_id"] == server_id:
            toggle(e["going"], ME, False)
    return receipt("server", f"Leave {s['name']}", id=server_id)


def list_members(server_id: str, online_only: bool = False) -> list[Member]:
    """List the members of a server with role and online status."""
    _server(server_id)
    rows = [{"name": m, "role": r, "status": _people()[m][0], "status_text": _people()[m][1]} for m, r in _members()[server_id].items()]
    return [m for m in rows if m["status"] != "offline" or not online_only]


@write
def set_status(status: Literal["online", "idle", "do_not_disturb", "offline"], text: str = "") -> Receipt:
    """Set the user's own online status and status text; offline means invisible."""
    if len(text) > 128:
        raise ValueError("text must have at most 128 characters")
    _people()[ME] = (status, text)
    return receipt("status", f"Status: {status}" + (f", {text}" if text else ""))


def list_channels(query: str = "", server_id: Optional[str] = None) -> list[Channel]:
    """List channels the user can post in, across all joined servers or in one; query matches channel, topic or server."""
    if server_id is not None:
        _server(server_id)
    rows = [c for c in _channels() if has(query, c["name"], c["topic"], c["server_name"]) and server_id in (None, c["server_id"])]
    return sorted(rows, key=lambda c: not has(query, c["name"]))


@write
def create_channel(server_id: str, name: str, topic: str = "") -> Receipt:
    """Create a text channel in a server where the user is owner or admin."""
    s = _server(server_id, manage=True)
    check_text(name, 100)
    slug = "-".join(name.lower().split())
    if slug in {c["name"] for c in _channels() if c["server_id"] == server_id}:
        raise ValueError(f"#{slug} already exists")
    cid = new_id("channel")
    state("discord.channels", _CHANNELS).append({"id": cid, "name": slug, "topic": topic, "server_id": server_id})
    return receipt("channel", f"Create #{slug} in {s['name']}", id=cid)


@write
def mute_channel(channel_id: str, muted: bool = True) -> Receipt:
    """Turn a channel's notifications off, or on again with muted=False."""
    c = find(_channels(), "id", channel_id)
    toggle(state("discord.muted", ["d5"]), channel_id, muted)
    return receipt("channel", f"{'Mute' if muted else 'Unmute'} {c['server_name']} #{c['name']}", id=channel_id)


def list_messages(channel_id: Optional[str] = None, query: str = "", pinned_only: bool = False, mentions_only: bool = False,
                  limit: int = 12) -> list[ChannelMessage]:
    """List messages of one channel, or of all channels, newest first: search the text, only pinned, or only mentions of the user."""
    channels = {c["id"]: c for c in _channels()}
    if channel_id is not None:
        find(_channels(), "id", channel_id)
    rows = [m for m in _messages() if m["channel_id"] in channels and channel_id in (None, m["channel_id"]) and has(query, m["text"])
            and (m["is_pinned"] or not pinned_only) and (f"@{ME}" in m["text"] or not mentions_only)]
    return [{**m, "channel_name": channels[m["channel_id"]]["name"], "server_name": channels[m["channel_id"]]["server_name"]}
            for m in newest(rows, "sent_at", limit)]


@write
def send_message(channel_id: str, text: str, reply_to_id: Optional[str] = None) -> Receipt:
    """Post a message in a channel, optionally as a reply to another message of that channel."""
    c = find(_channels(), "id", channel_id)
    check_text(text, 2000)
    original = find([m for m in _messages() if m["channel_id"] == channel_id], "id", reply_to_id)["text"] if reply_to_id else None
    mid = new_id("message")
    _messages().append({"id": mid, "channel_id": channel_id, "sender": ME, "text": text, "sent_at": NOW, "reply_to": original,
                        "reactions": [], "is_pinned": False, "is_edited": False})
    return receipt("message", f"{c['server_name']} #{c['name']}: {text}" + (f" (reply to: {original})" if original else ""), id=mid)


@write
def update_message(message_id: str, text: str) -> Receipt:
    """Edit one of the user's own channel messages."""
    check_text(text, 2000)
    _message(message_id)
    find_mine(_messages(), message_id, "sender", ME).update(text=text, is_edited=True)
    return receipt("message", f"Edit message: {text}", id=message_id)


@write
def delete_message(message_id: str) -> Receipt:
    """Delete one of the user's own channel messages."""
    _message(message_id)
    m = find_mine(_messages(), message_id, "sender", ME)
    _messages().remove(m)
    return receipt("message", f"Delete message: {m['text']}", id=message_id)


@write
def add_reaction(message_id: str, emoji: str) -> Receipt:
    """Add an emoji reaction to a channel message."""
    check_text(emoji, 32)
    m = _message(message_id)
    users = [u for r in m["reactions"] if r["name"] == emoji for u in r["users"] if u != ME]
    m["reactions"] = [r for r in m["reactions"] if r["name"] != emoji] + [{"name": emoji, "users": users + [ME]}]
    return receipt("reaction", f"{emoji} on: {m['text']}", id=message_id)


@write
def pin_message(message_id: str, pinned: bool = True) -> Receipt:
    """Pin a message in its channel, or unpin it with pinned=False (owner or admin only)."""
    m = _message(message_id)
    _server(find(_channels(), "id", m["channel_id"])["server_id"], manage=True)
    m["is_pinned"] = pinned
    return receipt("message", f"{'Pin' if pinned else 'Unpin'}: {m['text']}", id=message_id)


def list_direct_messages(friend: Optional[str] = None, limit: int = 12) -> list[DirectMessage]:
    """List private messages with one person, or with everyone, newest first."""
    if friend is not None and (friend not in _PEOPLE or friend == ME):
        raise ValueError(f"unknown friend: {friend}")
    return newest([m for m in state("discord.direct", _DIRECT) if friend in (None, m["friend"])], "sent_at", limit)


@write
def send_direct_message(friend: str, text: str) -> Receipt:
    """Send a private message to a person who shares a server with the user."""
    if friend == ME or not any(ME in m and friend in m for m in _members().values()):
        raise ValueError(f"{friend} shares no server with the user")
    check_text(text, 2000)
    mid = new_id("direct")
    state("discord.direct", _DIRECT).append({"id": mid, "friend": friend, "sender": ME, "text": text, "sent_at": NOW})
    return receipt("direct", f"To {friend}: {text}", id=mid)


def list_events(server_id: Optional[str] = None) -> list[Event]:
    """List upcoming events of one server, or of all joined servers, earliest first."""
    if server_id is not None:
        _server(server_id)
    rows = [{**e, "server_name": _server(e["server_id"])["name"], "going": list(e["going"])} for e in _events()
            if ME in _members()[e["server_id"]] and server_id in (None, e["server_id"])]
    return sorted(rows, key=lambda e: (e["date"], e["time"]))


@write
def create_event(server_id: str, name: str, date: str, time: str, location: str) -> Receipt:
    """Schedule a server event (owner or admin only)."""
    s = _server(server_id, manage=True)
    check_text(name, 100)
    check_when(date, time)
    eid = new_id("event")
    _events().append({"id": eid, "server_id": server_id, "name": name, "date": date, "time": time, "location": location, "host": ME, "going": [ME]})
    return receipt("event", f"{s['name']}: {name}, {date} {time}, {location}", id=eid)


@write
def join_event(event_id: str, going: bool = True) -> Receipt:
    """Say that the user is going to an event, or no longer going with going=False."""
    e = find(_events(), "id", event_id)
    _server(e["server_id"])
    toggle(e["going"], ME, going)
    return receipt("event", f"{'Going' if going else 'Not going'}: {e['name']}, {e['date']} {e['time']}", id=event_id)


@write
def cancel_event(event_id: str) -> Receipt:
    """Cancel an event in a server where the user is owner or admin."""
    e = find(_events(), "id", event_id)
    _server(e["server_id"], manage=True)
    _events().remove(e)
    return receipt("event", f"Cancel {e['name']}, {e['date']} {e['time']}", id=event_id)
