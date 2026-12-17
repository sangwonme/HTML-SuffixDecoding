"""Notion: tasks, projects, pages with blocks, comments and databases."""
from __future__ import annotations

from copy import deepcopy as _deepcopy
from typing import Literal, Optional, TypedDict

from ._core import TODAY, Receipt, new_id, receipt, state, write
from ._productivity import ME, changes as _changes, check_dates as _check_dates, find as _find, match as _match, pick as _pick

Status = Literal["Not started", "In progress", "Done"]


class Task(TypedDict):
    id: str
    title: str
    project: str
    due_date: str
    status: Status
    estimated_minutes: int  # total work, not the remaining part
    progress_percent: int


class TaskDetail(Task):
    notes: str
    page_id: Optional[str]  # page with more information
    remaining_minutes: int


class Project(TypedDict):
    name: str
    task_count: int
    done_count: int
    progress_percent: int
    remaining_minutes: int
    next_due_date: Optional[str]


class Page(TypedDict):
    id: str
    title: str
    parent_id: Optional[str]
    last_edited_date: str
    last_edited_by: str
    favorite: bool


class Block(TypedDict):
    id: str
    type: Literal["heading", "paragraph", "bullet", "todo"]
    text: str
    checked: Optional[bool]  # only for todo


class PageContent(Page):
    blocks: list[Block]
    comment_count: int


class Comment(TypedDict):
    id: str
    page_id: str
    author: str
    date: str
    text: str


class Database(TypedDict):
    id: str
    title: str
    property_names: list[str]
    row_count: int


class Property(TypedDict):
    name: str
    value: str


class Row(TypedDict):
    id: str
    title: str
    properties: list[Property]


_TASKS = [  # fields of Task, notes, page
    ("t1", "Choose presentation topic", "Science presentation", "2026-12-14", "Done", 30, 100, "Sleep and memory, approved by the teacher.", "p1"),
    ("t2", "Review math chapter 5", "Math", "2026-12-16", "In progress", 40, 50, "Problems 1 to 12 are due on Friday.", None),
    ("t3", "Reply to Professor Han", "English essay", "2026-12-16", "Not started", 10, 0, "Answer the essay feedback.", "p2"),
    ("t4", "Pack basketball shoes", "Personal", "2026-12-16", "Done", 5, 100, "", None),
    ("t5", "Research for presentation", "Science presentation", "2026-12-17", "In progress", 120, 50, "Find three papers; one must not fully support the hypothesis.", "p1"),
    ("t6", "Revise essay draft", "English essay", "2026-12-18", "In progress", 90, 30, "Add a source to section 2 and shorten the introduction.", "p2"),
    ("t7", "Make result charts", "Science presentation", "2026-12-19", "Not started", 60, 0, "Use the data file in Drive.", "p1"),
    ("t8", "Design slides", "Science presentation", "2026-12-22", "Not started", 180, 0, "6 to 8 slides, one main idea per slide.", "p1"),
    ("t9", "Write speaker script", "Science presentation", "2026-12-23", "Not started", 60, 0, "Stay within 5 minutes.", "p1"),
    ("t10", "Rehearse presentation", "Science presentation", "2026-12-24", "Not started", 60, 0, "Practice twice with a timer.", "p1"),
    ("t11", "Buy holiday gifts", "Personal", "2026-12-23", "Not started", 60, 0, "Small gift for the party on December 24.", None),
]
_PAGES = [  # id, title, parent, last edited, by, favorite, text
    ("p0", "Home", None, "2026-12-10", ME, True, "# This term\n- Science presentation\n- English essay\n- Basketball"),
    ("p1", "Science presentation plan", "p0", "2026-12-15", "Caitlin", True,
     "# Hypothesis\nTeenagers who sleep at least 8 hours remember more the next day.\n# To do\n[x] Choose the topic\n[ ] Find three papers\n[ ] Make the result chart\n# Questions\n- How many students were in each study?"),
    ("p2", "English essay notes", "p0", "2026-12-15", ME, False,
     "# City parks\n- Exercise for free\n- Cooler summers\n- Neighbors meet\n# Feedback\n[ ] Add a source to section 2\n[ ] Shorten the introduction"),
    ("p3", "Weekly journal", None, "2026-12-13", ME, False, "# December 7 to 13\nFinished the math review and won a practice game.\nNext week: start the slides early."),
    ("p4", "Winter trip plan", None, "2026-12-10", "Jaeseung", False, "# Ideas\n- Gangneung by train\n- One night\n# To do\n[ ] Compare hotels\n[ ] Ask parents"),
    ("p5", "Vocabulary tips", "p2", "2026-11-28", ME, False, "Review new words after 1, 3 and 7 days."),
]
_COMMENTS = [("n1", "p1", "Caitlin", "2026-12-15", "I can make the chart if you send me the data."),
             ("n2", "p1", "Jaeseung", "2026-12-15", "The hypothesis is clear now."), ("n3", "p4", "Geonwoo", "2026-12-11", "January 9 works for me.")]
_DATABASES = [  # id, title, property names, rows
    ("db1", "Reading list", ["Author", "Status", "Rating"], [("The Quiet Garden", "L. Moore", "Finished", "5"), ("Numbers Around Us", "J. Park", "Reading", ""),
     ("A Short History of Maps", "R. Cole", "Want to read", ""), ("Letters from the Sea", "M. Ito", "Finished", "4")]),
    ("db2", "English vocabulary", ["Meaning", "Level"], [("evidence", "증거", "Review"), ("hypothesis", "가설", "Known"), ("district", "구역, 지구", "New"),
     ("consolidate", "굳히다, 통합하다", "New"), ("retain", "유지하다, 기억하다", "Review")]),
    ("db3", "Club budget", ["Amount (KRW)", "Date", "Paid by"], [("Snacks", "24000", "2026-12-02", "Geonwoo"), ("Printing", "8000", "2026-12-09", ME),
     ("Poster board", "12000", "2026-12-11", "Caitlin")]),
]


def _block(line: str) -> Block:
    """One line of text as a block: "# " heading, "- " bullet, "[ ] " or "[x] " to-do, otherwise a paragraph."""
    for mark, kind, checked in (("# ", "heading", None), ("- ", "bullet", None), ("[ ] ", "todo", False), ("[x] ", "todo", True)):
        if line.startswith(mark):
            return {"id": "", "type": kind, "text": line[len(mark):], "checked": checked}
    return {"id": "", "type": "paragraph", "text": line, "checked": None}


def _blocks(text: str) -> list[Block]:
    return [{**_block(line.strip()), "id": new_id("block")} for line in text.splitlines() if line.strip()]


def _tasks() -> list[dict]:
    return state("notion.tasks", [dict(zip([*Task.__annotations__, "notes", "page_id"], t)) for t in _TASKS])


def _pages() -> list[dict]:
    return state("notion.pages", [
        {"id": i, "title": t, "parent_id": p, "last_edited_date": d, "last_edited_by": by, "favorite": f,
         "blocks": [{**_block(line), "id": f"{i}-b{n}"} for n, line in enumerate(text.split("\n"), 1)]} for i, t, p, d, by, f, text in _PAGES])


def _comments() -> list[Comment]:
    return state("notion.comments", [dict(zip(Comment.__annotations__, c)) for c in _COMMENTS])


def _databases() -> list[dict]:
    return state("notion.databases", [
        {"id": i, "title": t, "property_names": names, "rows": [
            {"id": f"{i}-r{n}", "title": r[0], "properties": [{"name": k, "value": v} for k, v in zip(names, r[1:])]} for n, r in enumerate(rows, 1)]}
        for i, t, names, rows in _DATABASES])


def _left(t: dict) -> int:
    return round(t["estimated_minutes"] * (100 - t["progress_percent"]) / 100)


def _check(minutes: Optional[int], progress: Optional[int] = None) -> None:
    if minutes is not None and minutes <= 0:
        raise ValueError("estimated_minutes must be positive")
    if progress is not None and not 0 <= progress <= 100:
        raise ValueError("progress_percent must be 0 to 100")


def _edit(page: dict) -> None:
    page.update(last_edited_date=TODAY, last_edited_by=ME)


def _find_block(block_id: str) -> tuple:
    for p in _pages():
        for b in p["blocks"]:
            if b["id"] == block_id:
                return p, b
    raise ValueError(f"unknown block_id: {block_id}")


def _set_properties(db: dict, row: Row, properties: list[str]) -> None:
    """Apply "name: value" texts to a row."""
    new = {}
    for text in properties:
        name, colon, value = text.partition(":")
        if not colon or name.strip() not in db["property_names"]:
            raise ValueError(f"write \"name: value\" with a name from {db['property_names']}: {text}")
        new[name.strip()] = value.strip()
    for p in row["properties"]:
        p["value"] = new.get(p["name"], p["value"])


def list_tasks(due_from: Optional[str] = None, due_to: Optional[str] = None, status: Optional[Status] = None,
               project: str = "", query: str = "") -> list[Task]:
    """List tasks by due date range, status, project and words in the title, earliest due first."""
    _check_dates(due_from, due_to)
    return sorted((_pick(t, Task) for t in _tasks()
                   if (due_from or "") <= t["due_date"] <= (due_to or "9999") and status in (None, t["status"])
                   and _match(project, t["project"]) and _match(query, t["title"])), key=lambda t: t["due_date"])


def get_task(task_id: str) -> TaskDetail:
    """Get a task with its notes, linked page and remaining minutes."""
    t = _find(_tasks(), task_id)
    return {**t, "remaining_minutes": _left(t)}


@write
def create_task(title: str, due_date: str, estimated_minutes: int = 60, project: str = "Personal", notes: str = "") -> Receipt:
    """Add a task that is not started."""
    _check_dates(due_date)
    _check(estimated_minutes)
    if not title.strip():
        raise ValueError("title is empty")
    tid = new_id("task")
    _tasks().append({"id": tid, "title": title, "project": project, "due_date": due_date, "status": "Not started",
                     "estimated_minutes": estimated_minutes, "progress_percent": 0, "notes": notes, "page_id": None})
    return receipt("task", f"Added {title} to {project}: due {due_date}, {estimated_minutes} min", id=tid)


@write
def update_task(task_id: str, status: Optional[Status] = None, progress_percent: Optional[int] = None,
                due_date: Optional[str] = None, estimated_minutes: Optional[int] = None, title: Optional[str] = None,
                project: Optional[str] = None, notes: Optional[str] = None) -> Receipt:
    """Change only the given fields of a task; status Done also sets progress to 100, and progress updates the status."""
    t = _find(_tasks(), task_id)
    _check_dates(due_date)
    _check(estimated_minutes, progress_percent)
    if progress_percent is None and status in ("Done", "Not started"):
        progress_percent = 100 if status == "Done" else 0
    if status is None and progress_percent is not None:
        status = "Done" if progress_percent == 100 else "In progress" if progress_percent else "Not started"
    new = {"status": status, "progress_percent": progress_percent, "due_date": due_date, "estimated_minutes": estimated_minutes,
           "title": title, "project": project, "notes": notes}
    summary = f"Updated {t['title']}: {_changes(**new)}"
    t.update({k: v for k, v in new.items() if v is not None})
    return receipt("task", summary, id=task_id)


@write
def delete_task(task_id: str) -> Receipt:
    """Delete a task."""
    t = _find(_tasks(), task_id)
    _tasks().remove(t)
    return receipt("task", f"Deleted {t['title']} (due {t['due_date']})", id=task_id)


def list_projects() -> list[Project]:
    """List projects with their number of tasks, progress by estimated time, remaining minutes and next due date."""
    groups = {}
    for t in _tasks():
        groups.setdefault(t["project"], []).append(t)
    rows = []
    for name, ts in groups.items():
        total, left = sum(t["estimated_minutes"] for t in ts), sum(map(_left, ts))
        rows.append({"name": name, "task_count": len(ts), "done_count": sum(t["status"] == "Done" for t in ts),
                     "progress_percent": round(100 * (total - left) / total), "remaining_minutes": left,
                     "next_due_date": min((t["due_date"] for t in ts if t["status"] != "Done"), default=None)})
    return sorted(rows, key=lambda p: p["next_due_date"] or "9999")


def search_pages(query: str = "", favorites_only: bool = False, parent_id: Optional[str] = None, limit: int = 12) -> list[Page]:
    """Search pages by words in the title or content, favorites or parent page, last edited first."""
    rows = [_pick(p, Page) for p in _pages() if _match(query, p["title"], *[b["text"] for b in p["blocks"]])
            and (p["favorite"] or not favorites_only) and parent_id in (None, p["parent_id"])]
    return sorted(rows, key=lambda p: p["last_edited_date"], reverse=True)[:limit]


def get_page(page_id: str) -> PageContent:
    """Get a page with its content blocks."""
    p = _find(_pages(), page_id)
    return {**_deepcopy(p), "comment_count": sum(c["page_id"] == page_id for c in _comments())}


@write
def create_page(title: str, text: str = "", parent_id: Optional[str] = None) -> Receipt:
    """Create a page; each line of text is a block: "# " heading, "- " bullet, "[ ] " to-do, or a paragraph."""
    if parent_id:
        _find(_pages(), parent_id)
    if not title.strip():
        raise ValueError("title is empty")
    pid = new_id("page")
    _pages().append({"id": pid, "title": title, "parent_id": parent_id, "last_edited_date": TODAY, "last_edited_by": ME, "favorite": False,
                     "blocks": _blocks(text)})
    return receipt("page", f"Created the page {title}", id=pid)


@write
def update_page(page_id: str, title: Optional[str] = None, favorite: Optional[bool] = None, parent_id: Optional[str] = None) -> Receipt:
    """Rename a page, add it to or remove it from favorites, or move it under another page."""
    p, up = _find(_pages(), page_id), parent_id
    while up:  # a page cannot move into itself or one of its subpages
        if up == page_id:
            raise ValueError("a page cannot be inside itself")
        up = _find(_pages(), up)["parent_id"]
    new = {"title": title, "favorite": favorite, "parent_id": parent_id}
    summary = f"Updated {p['title']}: {_changes(**new)}"
    p.update({k: v for k, v in new.items() if v is not None})
    _edit(p)
    return receipt("page", summary, id=page_id)


@write
def delete_page(page_id: str) -> Receipt:
    """Delete a page and its subpages."""
    title, gone, pages = _find(_pages(), page_id)["title"], {page_id}, _pages()
    for _ in pages:  # at most one level is added per pass
        gone |= {p["id"] for p in pages if p["parent_id"] in gone}
    pages[:] = [p for p in pages if p["id"] not in gone]
    for t in _tasks():
        t["page_id"] = None if t["page_id"] in gone else t["page_id"]
    return receipt("page", f"Deleted {title}" + (f" and {len(gone) - 1} subpages" if len(gone) > 1 else ""), id=page_id)


@write
def add_blocks(page_id: str, text: str) -> Receipt:
    """Add lines to the end of a page: "# " heading, "- " bullet, "[ ] " to-do, or a paragraph."""
    p, new = _find(_pages(), page_id), _blocks(text)
    if not new:
        raise ValueError("text is empty")
    p["blocks"] += new
    _edit(p)
    return receipt("block", f"Added {len(new)} lines to {p['title']}: {text}", id=new[0]["id"])


@write
def update_block(block_id: str, text: Optional[str] = None, checked: Optional[bool] = None) -> Receipt:
    """Change the text of a block or check a to-do."""
    p, b = _find_block(block_id)
    if checked is not None and b["type"] != "todo":
        raise ValueError("only a to-do can be checked")
    summary = f"{p['title']}, {b['text']}: {_changes(text=text, checked=checked)}"
    b.update({k: v for k, v in (("text", text), ("checked", checked)) if v is not None})
    _edit(p)
    return receipt("block", summary, id=block_id)


@write
def delete_block(block_id: str) -> Receipt:
    """Delete one block from its page."""
    p, b = _find_block(block_id)
    p["blocks"].remove(b)
    _edit(p)
    return receipt("block", f"Deleted from {p['title']}: {b['text']}", id=block_id)


def list_comments(page_id: str) -> list[Comment]:
    """List the comments on a page, oldest first."""
    _find(_pages(), page_id)
    return [dict(c) for c in _comments() if c["page_id"] == page_id]


@write
def add_comment(page_id: str, text: str) -> Receipt:
    """Comment on a page."""
    title = _find(_pages(), page_id)["title"]
    if not text.strip():
        raise ValueError("text is empty")
    cid = new_id("comment")
    _comments().append({"id": cid, "page_id": page_id, "author": ME, "date": TODAY, "text": text})
    return receipt("comment", f"Commented on {title}: {text}", id=cid)


def list_database_rows(database_id: str, query: str = "", sort_by: Optional[str] = None, limit: int = 12) -> list[Row]:
    """List rows of a database that contain the words, optionally sorted by the title or a property name."""
    db = _find(_databases(), database_id)
    if sort_by not in (None, "title", *db["property_names"]):
        raise ValueError(f"sort_by must be title or one of {db['property_names']}")
    rows = [_deepcopy(r) for r in db["rows"] if _match(query, r["title"], *[p["value"] for p in r["properties"]])]
    if sort_by:
        def key(r):
            v = r["title"] if sort_by == "title" else next(p["value"] for p in r["properties"] if p["name"] == sort_by)
            return (0, float(v), "") if v.isdigit() else (1, 0.0, v.lower())
        rows.sort(key=key)
    return rows[:limit]


def list_databases() -> list[Database]:
    """List databases other than tasks, such as a reading list, with their property names."""
    return [{"id": d["id"], "title": d["title"], "property_names": list(d["property_names"]), "row_count": len(d["rows"])} for d in _databases()]


@write
def create_database_row(database_id: str, title: str, properties: Optional[list[str]] = None) -> Receipt:
    """Add a row to a database; properties are texts such as "Status: Reading"."""
    db = _find(_databases(), database_id)
    row = {"id": "", "title": title, "properties": [{"name": n, "value": ""} for n in db["property_names"]]}
    _set_properties(db, row, properties or [])
    if not title.strip():
        raise ValueError("title is empty")
    row["id"] = new_id("row")
    db["rows"].append(row)
    return receipt("row", f"Added {title} to {db['title']}" + (f" ({', '.join(properties)})" if properties else ""), id=row["id"])


@write
def update_database_row(row_id: str, properties: list[str]) -> Receipt:
    """Change properties of a database row with texts such as "Status: Finished"."""
    for db in _databases():
        for row in db["rows"]:
            if row["id"] == row_id:
                _set_properties(db, row, properties)
                return receipt("row", f"Updated {row['title']} in {db['title']}: {', '.join(properties)}", id=row_id)
    raise ValueError(f"unknown row_id: {row_id}")
