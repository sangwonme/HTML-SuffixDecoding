"""Gmail: search, read, send, schedule, drafts, labels, snooze and subscriptions."""
from __future__ import annotations

from copy import deepcopy as _deepcopy
from typing import Literal, Optional, TypedDict

from . import google_drive as _drive
from ._core import NOW, TODAY, Receipt, new_id, receipt, state, write
from ._productivity import ME, PEOPLE, check_dates as _check_dates, find as _find, match as _match, person as _person, pick as _pick

Mailbox = Literal["inbox", "sent", "archive", "snoozed", "scheduled", "spam", "trash"]


class EmailSummary(TypedDict):
    id: str
    thread_id: str
    sender_name: str
    sender_email: str
    subject: str
    date: str
    time: str
    snippet: str
    unread: bool
    starred: bool
    labels: list[str]


class Email(EmailSummary):
    to: list[str]
    cc: list[str]
    body: str
    attachments: list[str]
    mailbox: Mailbox
    scheduled_for: Optional[str]  # "YYYY-MM-DDTHH:MM" when a scheduled email is sent or a snoozed one returns


class Draft(TypedDict):
    id: str
    to: str
    subject: str
    body: str
    updated_date: str


class Label(TypedDict):
    name: str
    email_count: int
    unread_count: int


class Subscription(TypedDict):
    sender_name: str
    sender_email: str
    emails_last_30_days: int
    latest_subject: str


_PROF, _BOOK = "Professor Han", ("Bookstore", "orders@bookstore.example")
_STUDY, _MOVIE = ("Study Tips Weekly", "news@studytips.example"), ("Movie Club", "hello@movieclub.example")
_SUBSCRIPTIONS = {_STUDY[1]: (_STUDY[0], 4), _MOVIE[1]: (_MOVIE[0], 2), "deals@bookstore.example": ("Bookstore Deals", 8)}
# (id, thread, sender, subject, date, time, unread, starred, labels, mailbox, body, attachments), newest first
_EMAILS = [
    ("m1", "th1", "Caitlin", "Slides for the science presentation", "2026-12-16", "08:42", True, False, ["School"], "inbox",
     "Hi Minseo, I added two charts to the slides. Can you check the titles before tomorrow's check-in?", ["charts.pptx"]),
    ("m2", "th2", _PROF, "Feedback on your essay draft", "2026-12-15", "17:20", True, True, ["School"], "inbox",
     "Hi Minseo, your argument is clear. Please add one more source to section 2 and shorten the introduction. Send me the new version by Friday, December 18.", ["essay_comments.pdf"]),
    ("m3", "th3", "School Office", "Winter break schedule", "2026-12-15", "09:00", False, False, ["School"], "inbox",
     "The last day of classes is December 30. The library stays open on weekdays from 10:00 to 17:00.", []),
    ("s1", "th1", ME, "Slides for the science presentation", "2026-12-15", "20:10", False, False, ["School"], "sent",
     "Hi Caitlin, can you add the result charts to our slides? The data file is in Drive.", []),
    ("s2", "th4", ME, "Re: Meeting time next week", "2026-12-14", "12:30", False, False, ["School"], "sent",
     "Hello Professor Han, Tuesday at 16:00 works for me. Thank you.", []),
    ("m4", "th4", _PROF, "Meeting time next week", "2026-12-14", "11:05", False, False, ["School"], "inbox",
     "Hi Minseo, are you free on Tuesday, December 22 at 16:00 for a 30-minute online meeting?", []),
    ("m9", "th9", _STUDY, "5 ways to remember what you read", "2026-12-14", "07:00", True, False, [], "inbox",
     "This week: close the book and explain it, space your reviews, and sleep well before a test.", []),
    ("m5", "th5", _BOOK, "Your order has shipped", "2026-12-13", "14:31", False, False, ["Shopping"], "inbox",
     "Your order of 'Introduction to Statistics' has shipped and should arrive in 2 days.", []),
    ("s3", "th2", ME, "Essay draft", "2026-12-13", "18:05", False, False, ["School"], "sent",
     "Hello Professor Han, here is the draft of my essay on city parks. I look forward to your comments.", ["English Essay - City Parks"]),
    ("m6", "th6", "Jiho", "Dinner on Thursday?", "2026-12-12", "20:15", False, False, [], "inbox",
     "Let's meet at Hongdae Station, Exit 9 at 18:30. Any food you want?", []),
    ("m10", "th10", _MOVIE, "New this month: family films", "2026-12-11", "12:00", True, False, [], "inbox",
     "Members vote for the film of the month. Voting ends on December 20.", []),
    ("m7", "th7", _PROF, "Reading list for December", "2026-12-08", "10:00", False, False, ["School"], "inbox",
     "Hi everyone, the December reading list is attached. Please read chapters 3 and 4 first.", ["reading_list.pdf"]),
    ("m8", "th8", "Coach Lim", "Basketball practice times", "2026-12-07", "16:45", False, True, ["Team"], "inbox",
     "Practice is every Monday and Wednesday from 17:00 to 19:00 in the school gym.", []),
    ("m11", "th11", ("Prize Center", "win@prizes.example"), "You won a gift", "2026-12-06", "03:12", True, False, [], "spam",
     "Click to receive your gift today.", []),
]
_TO = {"s1": ["Caitlin"], "s2": [_PROF], "s3": [_PROF], "m1": [ME, "Jaeseung", "Geonwoo"]}


def _snippet(body: str) -> str:
    return body if len(body) <= 80 else body[:77] + "..."


def _emails() -> list[Email]:
    rows = []
    for i, th, who, s, d, t, u, star, labels, box, b, files in _EMAILS:
        n, a = who if isinstance(who, tuple) else (who, PEOPLE[who])
        rows.append({"id": i, "thread_id": th, "sender_name": n, "sender_email": a, "subject": s, "date": d, "time": t,
                     "snippet": _snippet(b), "unread": u, "starred": star, "labels": labels, "to": _TO.get(i, [ME]), "cc": [], "body": b,
                     "attachments": files, "mailbox": box, "scheduled_for": None})
    return state("gmail.emails", rows)


def _labels() -> list[str]:
    return state("gmail.labels", ["School", "Shopping", "Team"])


def _drafts() -> list[Draft]:
    return state("gmail.drafts", [{"id": "d1", "to": _PROF, "subject": "Essay: new version", "updated_date": "2026-12-15",
                                   "body": "Hello Professor Han, I added a source to section 2 and"}])


def _names(people: str) -> list[str]:
    return [_person(p)[0] for p in people.split(",") if p.strip()]


def _later(date: str, time: str) -> str:
    """A future moment as "YYYY-MM-DDTHH:MM"."""
    _check_dates(date)
    when = f"{date}T{time}"
    if len(time) != 5 or not "00:00" <= time <= "23:59" or when <= NOW:
        raise ValueError(f"not a future time: {when}")
    return when


def _send(to: list[str], subject: str, body: str, cc=(), files=(), thread=None, when=None) -> Email:
    if not to or not body.strip():
        raise ValueError("an email needs a recipient and a body")
    mid = new_id("email")
    e = {"id": mid, "thread_id": thread or f"th-{mid}", "sender_name": ME, "sender_email": PEOPLE[ME], "subject": subject, "date": TODAY,
         "time": NOW[11:], "snippet": _snippet(body), "unread": False, "starred": False, "labels": [], "to": list(to), "cc": list(cc),
         "body": body, "attachments": list(files), "mailbox": "scheduled" if when else "sent", "scheduled_for": when}
    _emails().insert(0, e)
    return e


def _many(email_ids: list[str]) -> list[Email]:
    rows = [_find(_emails(), i) for i in email_ids]
    if not rows:
        raise ValueError("email_ids is empty")
    return rows


def _title(rows: list) -> str:
    return rows[0]["subject"] if len(rows) == 1 else f"{len(rows)} emails"


def search_emails(query: str = "", sender: str = "", date_from: Optional[str] = None, date_to: Optional[str] = None,
                  unread_only: bool = False, mailbox: Literal["inbox", "sent", "archive", "snoozed", "scheduled", "spam", "trash", "all"] = "inbox",
                  label: Optional[str] = None, starred_only: bool = False, has_attachment: bool = False, limit: int = 12) -> list[EmailSummary]:
    """Search email, newest first, by words, sender, dates, unread, star, label or attachment; "all" skips spam and trash."""
    _check_dates(date_from, date_to)
    rows = [e for e in _emails()
            if _match(query, e["subject"], e["body"], e["sender_name"], *e["to"]) and _match(sender, e["sender_name"], e["sender_email"])
            and (date_from or "") <= e["date"] <= (date_to or "9999") and (e["unread"] or not unread_only)
            and (e["mailbox"] == mailbox or (mailbox == "all" and e["mailbox"] not in ("spam", "trash")))
            and (label is None or label in e["labels"]) and (e["starred"] or not starred_only) and (e["attachments"] or not has_attachment)]
    return [_deepcopy(_pick(e, EmailSummary)) for e in sorted(rows, key=lambda e: (e["date"], e["time"]), reverse=True)[:limit]]


def get_email(email_id: str) -> Email:
    """Get one email with its full body, recipients and attachment names."""
    return _deepcopy(_find(_emails(), email_id))


def list_thread_emails(thread_id: str) -> list[Email]:
    """List every email of a conversation, oldest first."""
    rows = [e for e in _emails() if e["thread_id"] == thread_id]
    if not rows:
        raise ValueError(f"unknown thread_id: {thread_id}")
    return _deepcopy(sorted(rows, key=lambda e: (e["date"], e["time"])))


@write
def send_email(to: str, subject: str, body: str, cc: str = "", drive_file_ids: Optional[list[str]] = None,
               send_date: Optional[str] = None, send_time: str = "08:00") -> Receipt:
    """Send a new email, now or at send_date and send_time; to and cc take names or addresses separated by commas."""
    files = [_drive.get_file(i)["name"] for i in drive_file_ids or []]
    when = _later(send_date, send_time) if send_date else None
    e = _send(_names(to), subject, body, _names(cc), files, when=when)
    text = f"{f'Scheduled for {when[:10]} {when[11:]}' if when else 'Sent'} to {', '.join(e['to'])} ({subject}): {body}"
    return receipt("email", text + (f" [attached: {', '.join(files)}]" if files else ""), id=e["id"])


@write
def reply_email(email_id: str, body: str, reply_all: bool = False) -> Receipt:
    """Reply to the sender of an email, or to everyone in it."""
    old = _find(_emails(), email_id)
    to = [old["sender_name"] if old["sender_name"] in PEOPLE else old["sender_email"]] if old["sender_name"] != ME else old["to"]
    cc = [p for p in old["to"] + old["cc"] if p not in (ME, *to)] if reply_all else []
    e = _send(to, "Re: " + old["subject"].replace("Re: ", "", 1), body, cc, thread=old["thread_id"])
    return receipt("email", f"Replied to {', '.join(to + cc)} ({e['subject']}): {body}", id=e["id"])


@write
def forward_email(email_id: str, to: str, note: str = "") -> Receipt:
    """Forward an email with its attachments, with an optional note on top."""
    old = _find(_emails(), email_id)
    body = f"{note}\n\n" if note else ""
    e = _send(_names(to), f"Fwd: {old['subject']}", f"{body}From {old['sender_name']}, {old['date']}:\n{old['body']}", files=old["attachments"])
    return receipt("email", f"Forwarded {old['subject']} to {', '.join(e['to'])}" + (f": {note}" if note else ""), id=e["id"])


@write
def cancel_scheduled_email(email_id: str) -> Receipt:
    """Cancel a scheduled email and keep it as a draft."""
    e = _find(_emails(), email_id)
    if e["mailbox"] != "scheduled":
        raise ValueError("this email is not scheduled")
    _emails().remove(e)
    did = new_id("draft")
    _drafts().append({"id": did, "to": ", ".join(e["to"]), "subject": e["subject"], "body": e["body"], "updated_date": TODAY})
    return receipt("draft", f"Canceled the scheduled email {e['subject']}; it is now a draft", id=did)


def list_drafts(query: str = "") -> list[Draft]:
    """List drafts that contain the words."""
    return [dict(d) for d in _drafts() if _match(query, d["to"], d["subject"], d["body"])]


@write
def create_draft(to: str = "", subject: str = "", body: str = "") -> Receipt:
    """Save an email as a draft without sending it."""
    _names(to)
    did = new_id("draft")
    _drafts().append({"id": did, "to": to, "subject": subject, "body": body, "updated_date": TODAY})
    return receipt("draft", f"Saved a draft to {to or '(no recipient)'} ({subject}): {body}", id=did)


@write
def update_draft(draft_id: str, to: Optional[str] = None, subject: Optional[str] = None, body: Optional[str] = None) -> Receipt:
    """Change the given fields of a draft."""
    d = _find(_drafts(), draft_id)
    _names(to or "")
    d.update({k: v for k, v in (("to", to), ("subject", subject), ("body", body)) if v is not None}, updated_date=TODAY)
    return receipt("draft", f"Updated the draft to {d['to'] or '(no recipient)'} ({d['subject']}): {d['body']}", id=draft_id)


@write
def send_draft(draft_id: str) -> Receipt:
    """Send a draft."""
    d = _find(_drafts(), draft_id)
    e = _send(_names(d["to"]), d["subject"], d["body"])
    _drafts().remove(d)
    return receipt("email", f"Sent to {', '.join(e['to'])} ({e['subject']}): {e['body']}", id=e["id"])


@write
def delete_draft(draft_id: str) -> Receipt:
    """Delete a draft."""
    d = _find(_drafts(), draft_id)
    _drafts().remove(d)
    return receipt("draft", f"Deleted the draft {d['subject']}", id=draft_id)


def list_labels() -> list[Label]:
    """List the user's labels with their number of emails and unread emails."""
    rows = [e for e in _emails() if e["mailbox"] not in ("spam", "trash")]
    return [{"name": n, "email_count": sum(n in e["labels"] for e in rows),
             "unread_count": sum(n in e["labels"] and e["unread"] for e in rows)} for n in _labels()]


@write
def create_label(name: str) -> Receipt:
    """Create a label."""
    if not name.strip() or name in _labels():
        raise ValueError(f"the label is empty or already exists: {name}")
    _labels().append(name)
    return receipt("label", f"Created the label {name}", id=name)


@write
def update_email_labels(email_ids: list[str], add: Optional[str] = None, remove: Optional[str] = None) -> Receipt:
    """Put a label on emails, take one off, or both."""
    rows = _many(email_ids)
    if not (add or remove) or {add, remove} - {None, *_labels()}:
        raise ValueError(f"use existing labels: {', '.join(_labels())}")
    for e in rows:
        e["labels"] = [x for x in e["labels"] if x not in (add, remove)] + ([add] if add else [])
    text = " and ".join(([f"added {add}"] if add else []) + ([f"removed {remove}"] if remove else []))
    return receipt("label", f"{_title(rows)}: {text}", id=add or remove)


@write
def mark_emails(email_ids: list[str], mark: Literal["read", "unread", "starred", "unstarred"]) -> Receipt:
    """Mark emails as read or unread, or star or unstar them."""
    rows = _many(email_ids)
    for e in rows:
        e.update({"unread": mark == "unread"} if "read" in mark else {"starred": mark == "starred"})
    return receipt("mark", f"Marked {_title(rows)} as {mark}", id=email_ids[0])


@write
def move_emails(email_ids: list[str], mailbox: Literal["inbox", "archive", "spam", "trash"]) -> Receipt:
    """Archive emails, report them as spam, delete them to the trash, or move them back to the inbox."""
    rows = _many(email_ids)
    for e in rows:
        if e["mailbox"] in (mailbox, "scheduled"):
            raise ValueError(f"{e['subject']} is {'scheduled' if e['mailbox'] == 'scheduled' else f'already in {mailbox}'}")
    for e in rows:
        e.update(mailbox=mailbox, scheduled_for=None)
    return receipt("move", f"Moved {_title(rows)} to {mailbox}", id=email_ids[0])


@write
def set_email_snooze(email_id: str, date: str, time: str = "08:00") -> Receipt:
    """Hide an inbox email until a date and time."""
    e, when = _find(_emails(), email_id), _later(date, time)
    if e["mailbox"] not in ("inbox", "snoozed"):
        raise ValueError("only inbox email can be snoozed")
    e.update(mailbox="snoozed", scheduled_for=when)
    return receipt("snooze", f"Snoozed {e['subject']} until {date} {time}", id=email_id)


def list_subscriptions() -> list[Subscription]:
    """List newsletters and promotions the user receives, most frequent first."""
    rows = [{"sender_name": n, "sender_email": a, "emails_last_30_days": c,
             "latest_subject": next((e["subject"] for e in _emails() if e["sender_email"] == a), "Books on sale this week")}
            for a, (n, c) in _SUBSCRIPTIONS.items() if a not in state("gmail.unsubscribed", [])]
    return sorted(rows, key=lambda s: -s["emails_last_30_days"])


@write
def unsubscribe_sender(sender_email: str) -> Receipt:
    """Stop receiving a newsletter."""
    if sender_email not in [s["sender_email"] for s in list_subscriptions()]:
        raise ValueError(f"not subscribed to {sender_email}")
    state("gmail.unsubscribed", []).append(sender_email)
    return receipt("unsubscribe", f"Unsubscribed from {_SUBSCRIPTIONS[sender_email][0]}", id=sender_email)
