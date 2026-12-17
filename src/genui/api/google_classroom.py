"""Google Classroom (student view): courses, announcements, materials, assignments, submissions, grades and comments."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from ._core import CONTACTS, NOW, USER, Receipt, new_id, receipt, state, write
from ._scenario import find


class Course(TypedDict):
    id: str
    name: str
    teacher: str
    room: str
    next_class: Optional[str]  # "YYYY-MM-DDTHH:MM"; None in archived courses
    archived: bool


class CourseDetail(Course):
    description: str
    schedule: list[str]
    meet_url: str
    student_count: int
    open_assignments: int


class Announcement(TypedDict):
    id: str
    course_id: str
    course: str
    author: str
    text: str
    posted_at: str


class Assignment(TypedDict):
    id: str
    course_id: str
    course: str
    title: str
    due_date: str
    due_time: str
    points: int
    status: Literal["assigned", "turned_in", "missing", "graded"]


class Material(TypedDict):
    title: str
    type: str
    url: str
    content: str


class CourseMaterial(Material):
    id: str
    course: str
    topic: str


class AssignmentDetail(Assignment):
    teacher: str
    instructions: str
    requirements: list[str]
    materials: list[Material]


class Attachment(TypedDict):
    id: str
    title: str
    url: str


class Submission(TypedDict):
    assignment_id: str
    title: str
    status: Literal["assigned", "turned_in", "missing", "graded"]
    attachments: list[Attachment]
    turned_in_at: Optional[str]
    late: bool
    grade: Optional[int]
    points: int
    feedback: Optional[str]


class Grade(TypedDict):
    assignment_id: str
    course: str
    title: str
    grade: int
    points: int
    percent: int
    feedback: str


class Comment(TypedDict):
    id: str
    post_id: str
    author: str
    text: str
    visibility: Literal["class", "private"]
    posted_at: str


class Person(TypedDict):
    name: str
    role: Literal["teacher", "student"]


def _m(title: str, type: str, content: str) -> Material:
    return {"title": title, "type": type, "url": "https://example.com/classroom/" + title.lower().replace(" ", "-"), "content": content}


_KEYS = ["id", "course", "title", "due_date", "due_time", "points", "status", "teacher", "instructions", "requirements", "materials"]
_ASSIGNMENTS = [dict(zip(_KEYS, r)) for r in [
    ("a1", "Science", "Science presentation", "2026-12-25", "23:59", 100, "assigned", "Science teacher",
     "Give a 5-minute presentation that tests one hypothesis with published evidence. Explain the hypothesis, compare the evidence, and say how sure you are.",
     ["State one clear hypothesis", "Compare at least 3 research papers", "Include one paper that does not fully support the hypothesis",
      "Make 6 to 8 slides", "List all sources on the last slide", "Practice to stay within 5 minutes"],
     [_m("Presentation guidelines", "document", "Suggested order: question, hypothesis, evidence, limits, conclusion, sources. Use one main idea per slide."),
      _m("Grading rubric", "document", "Evidence 40, explanation 30, slides 15, delivery 15."),
      _m("My topic proposal", "document", "Topic: sleep and memory. Hypothesis: teenagers who sleep at least 8 hours remember more the next day than teenagers who sleep less. Approved by the teacher.")]),
    ("a2", "Math", "Quadratic functions worksheet", "2026-12-18", "23:59", 20, "assigned", "Math teacher",
     "Solve problems 1 to 12 and show your work.", ["Solve 12 problems", "Show each step"],
     [_m("Quadratic functions worksheet", "pdf", "12 problems on vertex form, roots and graphs.")]),
    ("a3", "English", "Book review draft", "2026-12-21", "18:00", 30, "assigned", "English teacher",
     "Write a first draft of a review of a book you chose.", ["Write 400 to 500 words", "Quote the book twice"],
     [_m("Review example", "document", "A sample review with an opening, two arguments and a recommendation.")]),
    ("a4", "Science", "Lab report: plant growth", "2026-12-11", "23:59", 50, "turned_in", "Science teacher",
     "Report the results of the two-week plant growth lab.", ["Include a data table", "Explain two sources of error"],
     [_m("Lab report template", "document", "Sections: aim, method, results, discussion.")]),
    ("a5", "History", "Map activity", "2026-12-14", "23:59", 10, "missing", "History teacher",
     "Label the trade routes on the map.", ["Label 8 routes"], [_m("Blank map", "pdf", "A map with 8 unlabeled routes.")]),
    ("a6", "Math", "Functions quiz", "2026-12-09", "15:00", 20, "graded", "Math teacher",
     "A 20-minute quiz on linear and quadratic functions.", ["Answer 10 questions"],
     [_m("Functions quiz review", "pdf", "Practice questions on slope, vertex and roots.")]),
    ("a7", "English", "Vocabulary journal", "2026-12-04", "23:59", 20, "graded", "English teacher",
     "Write one sentence for each new word from unit 6.", ["Write 15 sentences"],
     [_m("Unit 6 word list", "document", "15 words with short definitions.")]),
    ("a8", "Robotics Club", "Robot name poll", "2027-01-08", "17:00", 0, "assigned", "Robotics coach",
     "Suggest one name for the club robot.", ["Suggest 1 name"],
     [_m("Robot photos", "link", "Photos of the club robot from three sides.")]),
]]

_COURSES = [dict(zip(["id", "name", "teacher", "room", "next_class", "archived", "description", "schedule", "code"], r)) for r in [
    ("c1", "Science", "Science teacher", "Lab 2", "2026-12-17T10:00", False, "Experiments, data and scientific writing.", ["Tue 13:00-13:50", "Thu 10:00-10:50"], "sci7k2p"),
    ("c2", "Math", "Math teacher", "Room 204", "2026-12-16T11:00", False, "Functions and their graphs.", ["Mon 09:00-09:50", "Wed 11:00-11:50", "Fri 09:00-09:50"], "mth4q8d"),
    ("c3", "English", "English teacher", "Room 301", "2026-12-17T14:00", False, "Reading, writing and vocabulary.", ["Mon 14:00-14:50", "Thu 14:00-14:50"], "eng9w3x"),
    ("c4", "History", "History teacher", "Room 105", "2026-12-18T11:00", False, "Trade and travel in the ancient world.", ["Tue 09:00-09:50", "Fri 11:00-11:50"], "his2m6t"),
    ("c5", "Robotics Club", "Robotics coach", "Maker room", "2026-12-18T16:00", False, "Build and program one robot together.", ["Fri 16:00-17:30"], "rbt5n1c"),
    ("c6", "Art (spring)", "Art teacher", "Studio", None, True, "Drawing and color, spring semester.", [], "art8z4v"),
]]
_ENROLLED = ["c1", "c2", "c3", "c4", "c6"]  # the club can be joined with its code
_CLASSMATES = {"c1": CONTACTS[:3], "c2": CONTACTS[2:], "c3": CONTACTS, "c4": CONTACTS[:2], "c5": CONTACTS[3:], "c6": CONTACTS[1:3]}
_ANNOUNCEMENTS = [dict(zip(["id", "course_id", "author", "text", "posted_at"], r)) for r in [
    ("n1", "c1", "Science teacher", "Presentations are due on December 25. I added the grading rubric to the assignment.", "2026-12-15T16:20"),
    ("n2", "c2", "Math teacher", "Friday's class starts with a short review of roots. Bring the worksheet.", "2026-12-15T09:55"),
    ("n3", "c3", "English teacher", "The library has extra copies of the books on our list.", "2026-12-14T15:10"),
    ("n4", "c4", "History teacher", "You can still turn in the map activity this week for partial credit.", "2026-12-15T10:05"),
    ("n5", "c1", "Science teacher", "Lab reports will be returned before winter break.", "2026-12-12T11:30"),
    ("n6", "c5", "Robotics coach", "We test the new wheels this Friday. Wear closed shoes.", "2026-12-14T17:45"),
]]
_MATERIALS = [{"id": f"mt{n}", "course_id": c, "topic": topic, **_m(title, type, content)} for n, (c, topic, title, type, content) in enumerate([
    ("c1", "Research skills", "How to read a research paper", "document", "Read the abstract first, then the figures, then the conclusion. Note the number of participants and the limits."),
    ("c1", "Research skills", "Correlation and causation", "slides", "Two things can rise together without one causing the other. Only an experiment with random groups can test a cause."),
    ("c1", "Plants", "Plant growth lab photos", "link", "Photos of the seedlings on days 1, 7 and 14."),
    ("c2", "Quadratic functions", "Vertex form notes", "pdf", "y = a(x - h)^2 + k has its vertex at (h, k)."),
    ("c3", "Writing", "How to write a review", "document", "Open with your opinion, give two reasons with quotes, and end with who should read the book."),
    ("c4", "Trade routes", "Trade route reading", "pdf", "A two-page reading on the goods carried by land and by sea."),
    ("c5", "Getting started", "Motor control basics", "slides", "A motor needs a direction and a speed. Start slowly and test one wheel at a time."),
], 1)]
_SUBMISSIONS = {  # assignment id -> what differs from an empty submission
    "a4": {"attachments": [{"id": "f1", "title": "Plant growth lab report", "url": "https://example.com/files/plant-growth-lab-report"}], "turned_in_at": "2026-12-11T20:14"},
    "a6": {"turned_in_at": "2026-12-09T14:50", "grade": 18, "feedback": "Good work. Check the sign in question 7."},
    "a7": {"attachments": [{"id": "f2", "title": "Unit 6 vocabulary journal", "url": "https://example.com/files/unit-6-vocabulary-journal"}],
           "turned_in_at": "2026-12-04T21:32", "grade": 17, "feedback": "Clear sentences. Three words are missing."},
}
_COMMENTS = [dict(zip(["id", "post_id", "author", "text", "visibility", "posted_at"], r)) for r in [
    ("k1", "a1", "Caitlin", "Can we use a chart from a paper if we cite it?", "class", "2026-12-15T17:02"),
    ("k2", "a1", "Science teacher", "Yes. Put the source under the chart.", "class", "2026-12-15T17:30"),
    ("k3", "a1", "Science teacher", "Your topic is approved. Remember to include a paper that disagrees.", "private", "2026-12-14T13:15"),
    ("k4", "n2", "Geonwoo", "Is it problems 1 to 12?", "class", "2026-12-15T12:40"),
]]


def _courses() -> list[str]:
    return state("google_classroom.enrolled", _ENROLLED)


def _course(course_id: str) -> dict:
    """An enrolled course."""
    c = find(_COURSES, course_id)
    if course_id not in _courses():
        raise ValueError(f"not enrolled in {c['name']}")
    return c


def _chosen(course_id: Optional[str]) -> dict:
    """id -> name of one course, or of all current courses."""
    return {c["id"]: c["name"] for c in ([_course(course_id)] if course_id else map(_course, _courses())) if course_id or not c["archived"]}


def _submission(assignment_id: str) -> dict:
    """The stored submission; its status is the only one that later reads use."""
    a, rows = find(_ASSIGNMENTS, assignment_id), state("google_classroom.submissions", {})
    if assignment_id not in rows:
        seed = _SUBMISSIONS.get(assignment_id, {})
        rows[assignment_id] = {"status": a["status"], "attachments": list(seed.get("attachments", [])),
                               **{k: seed.get(k) for k in ("turned_in_at", "grade", "feedback")}}
    return rows[assignment_id]


def _assignment(assignment_id: str) -> dict:
    a = find(_ASSIGNMENTS, assignment_id)
    course = next(c["id"] for c in _COURSES if c["name"] == a["course"])
    _course(course)
    return {**a, "course_id": course, "status": _submission(assignment_id)["status"]}


def _open_submission(assignment_id: str) -> dict:
    """A submission that can still be changed."""
    _assignment(assignment_id)
    s = _submission(assignment_id)
    if s["status"] not in ("assigned", "missing"):
        raise ValueError(f"assignment is already {s['status']}")
    return s


def list_courses(archived: bool = False) -> list[Course]:
    """List the user's current courses, or the archived ones."""
    return [{k: c[k] for k in Course.__annotations__} for c in map(_course, _courses()) if c["archived"] == archived]


def get_course(course_id: str) -> CourseDetail:
    """Get a course with its weekly schedule, video class link, class size and number of open assignments."""
    c = _course(course_id)
    open_ = sum(a["status"] in ("assigned", "missing") for a in list_assignments(course_id=course_id))
    return {**{k: c[k] for k in (*Course.__annotations__, "description", "schedule")}, "meet_url": f"https://example.com/meet/{course_id}",
            "student_count": len(list_people(course_id, role="student")), "open_assignments": open_}


@write
def join_course(class_code: str) -> Receipt:
    """Join a course with the class code from the teacher."""
    c = next((c for c in _COURSES if c["code"] == class_code.strip().lower()), None)
    if c is None or c["id"] in _courses():
        raise ValueError(f"unknown code, or already in this course: {class_code}")
    _courses().append(c["id"])
    return receipt("course", f"Joined {c['name']} ({c['teacher']})", id=c["id"])


@write
def leave_course(course_id: str) -> Receipt:
    """Unenroll from a course."""
    name = _course(course_id)["name"]
    _courses().remove(course_id)
    return receipt("course", f"Left {name}", id=course_id)


def list_people(course_id: str, role: Optional[Literal["teacher", "student"]] = None) -> list[Person]:
    """List the teacher and classmates of a course."""
    c = _course(course_id)
    people = [{"name": c["teacher"], "role": "teacher"}] + [{"name": n, "role": "student"} for n in (USER["name"], *_CLASSMATES[course_id])]
    return [p for p in people if role in (None, p["role"])]


def list_announcements(course_id: Optional[str] = None, limit: int = 10) -> list[Announcement]:
    """List teacher announcements from one course or all current courses, newest first."""
    names = _chosen(course_id)
    rows = [{**n, "course": names[n["course_id"]]} for n in _ANNOUNCEMENTS if n["course_id"] in names]
    return sorted(rows, key=lambda n: n["posted_at"], reverse=True)[:max(limit, 0)]


def list_course_materials(course_id: Optional[str] = None, query: str = "") -> list[CourseMaterial]:
    """List class materials that are not part of an assignment, with their topic and text."""
    names = _chosen(course_id)
    return [{"course": names[m["course_id"]], **{k: v for k, v in m.items() if k != "course_id"}} for m in _MATERIALS
            if m["course_id"] in names and query.lower() in f"{m['topic']} {m['title']} {m['content']}".lower()]


def list_assignments(query: str = "", status: Optional[Literal["assigned", "turned_in", "missing", "graded"]] = None,
                     due_before: Optional[str] = None, course_id: Optional[str] = None) -> list[Assignment]:
    """List assignments by due date, filtered by title or course, status and latest due date."""
    names = _chosen(course_id)
    rows = [_assignment(a["id"]) for a in _ASSIGNMENTS if a["course"] in names.values()]
    found = [{k: a[k] for k in Assignment.__annotations__} for a in rows
             if query.lower() in f"{a['course']} {a['title']}".lower() and status in (None, a["status"])
             and (due_before is None or a["due_date"] <= due_before)]
    return sorted(found, key=lambda a: a["due_date"])


def get_assignment(assignment_id: str) -> AssignmentDetail:
    """Get an assignment with its instructions, requirements and the text of its materials."""
    return _assignment(assignment_id)


def get_submission(assignment_id: str) -> Submission:
    """Get the user's work for an assignment: attachments, turn-in time, grade and feedback."""
    a, s = _assignment(assignment_id), _submission(assignment_id)
    return {"assignment_id": assignment_id, "title": a["title"], "points": a["points"],
            "late": (s["turned_in_at"] or NOW) > f"{a['due_date']}T{a['due_time']}", **s}


@write
def add_attachment(assignment_id: str, title: str, url: str) -> Receipt:
    """Attach a link, such as a Google Drive file, to work that is not turned in yet."""
    s = _open_submission(assignment_id)
    if not title.strip() or not url.startswith("https://"):
        raise ValueError("an attachment needs a title and an https link")
    fid = new_id("file")
    s["attachments"].append({"id": fid, "title": title, "url": url})
    return receipt("file", f"Attached {title} to {find(_ASSIGNMENTS, assignment_id)['title']}", id=fid)


@write
def remove_attachment(assignment_id: str, attachment_id: str) -> Receipt:
    """Remove an attachment from work that is not turned in yet."""
    s = _open_submission(assignment_id)
    f = find(s["attachments"], attachment_id)
    s["attachments"].remove(f)
    return receipt("file", f"Removed {f['title']}", id=attachment_id)


@write
def complete_assignment(assignment_id: str) -> Receipt:
    """Turn in an assignment with its attachments, or mark it as done if it has none."""
    _open_submission(assignment_id).update(status="turned_in", turned_in_at=NOW)
    a = find(_ASSIGNMENTS, assignment_id)
    return receipt("submission", f"{a['course']}: {a['title']} turned in", id=assignment_id)


@write
def cancel_submission(assignment_id: str) -> Receipt:
    """Unsubmit turned-in work so that it can be changed; graded work cannot be unsubmitted."""
    a, s = _assignment(assignment_id), _submission(assignment_id)
    if s["status"] != "turned_in":
        raise ValueError(f"assignment is {s['status']}")
    s.update(status="missing" if f"{a['due_date']}T{a['due_time']}" < NOW else "assigned", turned_in_at=None)
    return receipt("submission", f"{a['course']}: {a['title']} unsubmitted", id=assignment_id)


def list_grades(course_id: Optional[str] = None) -> list[Grade]:
    """List graded work with points, percent and teacher feedback, newest due date first."""
    rows = [(a, _submission(a["id"])) for a in list_assignments(status="graded", course_id=course_id)]
    return [{"assignment_id": a["id"], "course": a["course"], "title": a["title"], "grade": s["grade"], "points": a["points"],
             "percent": round(100 * s["grade"] / a["points"]), "feedback": s["feedback"]} for a, s in rows[::-1]]


def _comments() -> list[Comment]:
    return state("google_classroom.comments", _COMMENTS)


def _post_title(post_id: str) -> str:
    """Title of an assignment or course of an announcement the user can see."""
    if post_id in {n["id"] for n in _ANNOUNCEMENTS}:
        return _course(find(_ANNOUNCEMENTS, post_id)["course_id"])["name"] + " announcement"
    return _assignment(post_id)["title"]


def list_comments(post_id: str, visibility: Optional[Literal["class", "private"]] = None) -> list[Comment]:
    """List class comments and private teacher comments on an assignment or announcement, oldest first."""
    _post_title(post_id)
    return [k for k in _comments() if k["post_id"] == post_id and visibility in (None, k["visibility"])]


@write
def post_comment(post_id: str, text: str, visibility: Literal["class", "private"] = "class") -> Receipt:
    """Comment on an assignment or announcement for the class, or on an assignment privately to the teacher."""
    title = _post_title(post_id)
    if not text.strip() or (visibility == "private" and title.endswith("announcement")):
        raise ValueError("a comment needs text, and private comments are only for assignments")
    kid = new_id("comment")
    _comments().append({"id": kid, "post_id": post_id, "author": USER["name"], "text": text, "visibility": visibility, "posted_at": NOW})
    return receipt("comment", f"{title}, {visibility} comment: {text}", id=kid)


@write
def delete_comment(comment_id: str) -> Receipt:
    """Delete one of the user's own comments."""
    k = find(_comments(), comment_id)
    if k["author"] != USER["name"]:
        raise ValueError("only your own comments can be deleted")
    _comments().remove(k)
    return receipt("comment", f"Deleted: {k['text']}", id=comment_id)
