"""Google Drive: files, folders, sharing, comments, versions and storage."""
from __future__ import annotations

from copy import deepcopy as _deepcopy
from typing import Literal, Optional, TypedDict

from ._core import NOW, TODAY, Receipt, new_id, receipt, rng, state, write
from ._productivity import ME, changes as _changes, find as _find, match as _match, person as _person, pick as _pick

FileType = Literal["document", "spreadsheet", "presentation", "pdf", "image"]
Role = Literal["viewer", "commenter", "editor"]
_RANK = ["viewer", "commenter", "editor", "owner"]


class File(TypedDict):
    id: str
    name: str
    type: FileType
    folder: str  # path, "" is My Drive
    owner: str
    modified_date: str
    modified_time: str
    url: str
    starred: bool


class Access(TypedDict):
    person: str
    role: Role


class FileContent(File):
    text: str
    size_kb: int
    my_role: Literal["viewer", "commenter", "editor", "owner"]
    shared_with: list[Access]
    link_access: Literal["restricted", "viewer", "commenter", "editor"]
    in_trash: bool


class Folder(TypedDict):
    path: str
    file_count: int


class CommentReply(TypedDict):
    author: str
    text: str
    date: str


class Comment(TypedDict):
    id: str
    file_id: str
    author: str
    date: str
    text: str
    resolved: bool
    replies: list[CommentReply]


class Version(TypedDict):
    id: str
    date: str
    time: str
    editor: str
    text: str
    is_current: bool


class Storage(TypedDict):
    total_gb: float
    used_gb: float
    drive_gb: float
    gmail_gb: float
    photos_gb: float
    file_count: int
    trash_count: int


_ESSAY = ("City parks make neighborhoods healthier. They give people a free place to exercise, lower summer heat, and help "
          "neighbors meet. This essay argues that every district should have a park within a ten-minute walk.")
# (id, name, type, folder, owner, modified date, time, starred, my role, shared with, text)
_FILES = [
    ("f1", "English Essay - City Parks (final draft)", "document", "School/English", ME, "2026-12-15", "21:40", True, "owner", {"Professor Han": "commenter"}, _ESSAY),
    ("f2", "Science Presentation", "presentation", "School/Science", "Caitlin", "2026-12-16", "08:40", True, "editor", {"Jaeseung": "editor", "Geonwoo": "editor", ME: "editor"},
     "Slide 1: How does sleep affect memory in teenagers? Slide 2: Method. Slide 3: Result chart. Slide 4: Conclusion (to do)."),
    ("f3", "Sleep and Memory Data", "spreadsheet", "School/Science", ME, "2026-12-14", "19:12", False, "owner", {"Caitlin": "editor"},
     "Sleep (hours), Words remembered (of 20)\n5, 9\n6, 11\n7, 14\n8, 15"),
    ("f4", "Essay outline", "document", "School/English", ME, "2026-12-02", "18:05", False, "owner", {},
     "1. Introduction 2. Health benefits 3. Cooler summers 4. Community 5. Conclusion"),
    ("f5", "History Essay - Trade Routes", "document", "School/History", ME, "2026-11-20", "22:17", False, "owner", {},
     "Trade routes carried goods, but also ideas, languages and recipes between distant cities."),
    ("f6", "Essay grading guide", "pdf", "School/English", "Professor Han", "2026-11-03", "09:30", False, "viewer", {ME: "viewer"},
     "Argument 40%, evidence 30%, structure 20%, grammar 10%."),
    ("f7", "Winter trip budget", "spreadsheet", "Personal", "Jaeseung", "2026-12-10", "13:26", False, "editor", {ME: "editor", "Geonwoo": "viewer"},
     "Item, KRW\nTrain, 110000\nHotel, 180000\nFood, 120000"),
    ("f8", "Basketball team photo", "image", "Personal", "Geonwoo", "2026-12-09", "19:20", False, "viewer", {ME: "viewer"}, ""),
    ("f9", "Math formulas", "pdf", "School", ME, "2026-10-12", "16:02", False, "owner", {}, "Quadratic formula, vertex form, trigonometric ratios."),
]
_VERSIONS = {"f1": [("2026-12-10", "20:15", "City parks are good for people. This essay explains why."),
                    ("2026-12-13", "17:48", "City parks make neighborhoods healthier. They give people a free place to exercise and help neighbors meet.")]}
_COMMENTS = [("c1", "f1", "Professor Han", "2026-12-15", "Please add one more source to section 2."),
             ("c2", "f1", "Professor Han", "2026-12-15", "The introduction can be shorter."),
             ("c3", "f2", "Jaeseung", "2026-12-16", "Should the result chart show the number of students?"),
             ("c4", "f3", "Caitlin", "2026-12-14", "I checked the 7-hour row and it is correct.")]


def _files() -> list[dict]:
    return state("google_drive.files", [
        {"id": i, "name": n, "type": t, "folder": d, "owner": o, "modified_date": md, "modified_time": mt, "starred": st,
         "url": f"https://drive.google.com/file/d/{i}/view", "text": x, "size_kb": rng("size", i).randint(40, 2400), "my_role": role,
         "shared_with": [{"person": p, "role": r} for p, r in who.items()], "link_access": "restricted", "in_trash": False,
         "versions": [{"id": f"{i}-v{k}", "date": vd, "time": vt, "editor": o, "text": vx}
                      for k, (vd, vt, vx) in enumerate([*_VERSIONS.get(i, []), (md, mt, x)], 1)]}
        for i, n, t, d, o, md, mt, st, role, who, x in _FILES])


def _folders() -> list[str]:
    return state("google_drive.folders", ["", "Personal", "School", "School/English", "School/History", "School/Science"])


def _comments() -> list[Comment]:
    return state("google_drive.comments", [{"id": i, "file_id": f, "author": a, "date": d, "text": t, "resolved": False, "replies": []}
                                           for i, f, a, d, t in _COMMENTS])


def _file(file_id: str, need: str = "viewer") -> dict:
    """The file if the user's role allows the action and it is not in the trash."""
    f = _find(_files(), file_id)
    if f["in_trash"]:
        raise ValueError(f"{f['name']} is in the trash")
    if _RANK.index(f["my_role"]) < _RANK.index(need):
        raise ValueError(f"the user is only {f['my_role']} of {f['name']}")
    return f


def _check_folder(path: str) -> str:
    if path not in _folders():
        raise ValueError(f"unknown folder: {path}")
    return path


def _save_text(f: dict, text: str) -> None:
    f.update(text=text, modified_date=TODAY, modified_time=NOW[11:])
    f["versions"].append({"id": f"{f['id']}-v{len(f['versions']) + 1}", "date": TODAY, "time": NOW[11:], "editor": ME, "text": text})


def _add(name: str, file_type: str, folder: str, text: str) -> dict:
    if not name.strip():
        raise ValueError("name is empty")
    fid = new_id("file")
    f = {"id": fid, "name": name, "type": file_type, "folder": _check_folder(folder), "owner": ME, "starred": False,
         "url": f"https://drive.google.com/file/d/{fid}/view", "size_kb": 1 + len(text.encode()) // 1024, "my_role": "owner",
         "shared_with": [], "link_access": "restricted", "in_trash": False, "versions": []}
    _save_text(f, text)
    _files().append(f)
    return f


def search_files(query: str = "", file_type: Optional[FileType] = None, owner: str = "",
                 sort_by: Literal["modified", "name"] = "modified", folder: Optional[str] = None, starred_only: bool = False,
                 in_trash: bool = False, limit: int = 12) -> list[File]:
    """Search files by words in the name, folder or text, by type, owner, folder path, star or trash; newest first by default."""
    if folder:
        _check_folder(folder)
    rows = [_pick(f, File) for f in _files()
            if _match(query, f["name"], f["folder"], f["text"]) and _match(owner, f["owner"]) and file_type in (None, f["type"])
            and (folder is None or f"{f['folder']}/".startswith(f"{folder}/" if folder else "")) and f["in_trash"] == in_trash
            and (f["starred"] or not starred_only)]
    if sort_by == "name":
        return sorted(rows, key=lambda f: f["name"].lower())[:limit]
    return sorted(rows, key=lambda f: (f["modified_date"], f["modified_time"]), reverse=True)[:limit]


def get_file(file_id: str) -> FileContent:
    """Get one file with its text, size, sharing and the user's role."""
    return _deepcopy(_pick(_find(_files(), file_id), FileContent))


def list_folders() -> list[Folder]:
    """List folder paths and the number of files directly in each; "" is My Drive."""
    return [{"path": p, "file_count": sum(f["folder"] == p and not f["in_trash"] for f in _files())} for p in sorted(_folders())]


@write
def create_folder(name: str, parent: str = "") -> Receipt:
    """Create a folder; its path is the id."""
    path = f"{_check_folder(parent)}/{name}".strip("/")
    if not name.strip() or "/" in name or path in _folders():
        raise ValueError(f"cannot create the folder: {path}")
    _folders().append(path)
    return receipt("folder", f"Created the folder {path}", id=path)


@write
def create_file(name: str, file_type: Literal["document", "spreadsheet", "presentation"] = "document", folder: str = "", text: str = "") -> Receipt:
    """Create a Google document, spreadsheet (comma-separated text) or presentation."""
    f = _add(name, file_type, folder, text)
    return receipt("file", f"Created the {file_type} {name} in {folder or 'My Drive'}", id=f["id"])


@write
def create_file_copy(file_id: str, name: Optional[str] = None) -> Receipt:
    """Make a private copy of a file in the same folder."""
    old = _file(file_id)
    f = _add(name or f"Copy of {old['name']}", old["type"], old["folder"], old["text"])
    return receipt("file", f"Copied {old['name']} as {f['name']}", id=f["id"])


@write
def update_file(file_id: str, name: Optional[str] = None, text: Optional[str] = None, starred: Optional[bool] = None) -> Receipt:
    """Rename a file, replace its text (the old text stays in the version history) or star it."""
    f = _file(file_id, "editor" if name or text is not None else "viewer")
    if text is not None and f["type"] in ("pdf", "image"):
        raise ValueError(f"a {f['type']} cannot be edited")
    summary = f"Updated {f['name']}: {_changes(name=name, text=text, starred=starred)}"
    if text is not None:
        _save_text(f, text)
    f.update({k: v for k, v in (("name", name), ("starred", starred)) if v is not None})
    return receipt("file", summary, id=file_id)


@write
def move_file(file_id: str, folder: str) -> Receipt:
    """Move a file to a folder path; "" is My Drive."""
    f = _file(file_id, "editor")
    f["folder"] = _check_folder(folder)
    return receipt("file", f"Moved {f['name']} to {folder or 'My Drive'}", id=file_id)


@write
def delete_file(file_id: str) -> Receipt:
    """Move the user's own file to the trash, or delete it forever if it is already there."""
    f = _find(_files(), file_id)
    if f["owner"] != ME:
        raise ValueError(f"only {f['owner']} can delete {f['name']}")
    if f["in_trash"]:
        _files().remove(f)
        return receipt("file", f"Deleted {f['name']} forever", id=file_id)
    f["in_trash"] = True
    return receipt("file", f"Moved {f['name']} to the trash (deleted forever after 30 days)", id=file_id)


@write
def restore_file(file_id: str) -> Receipt:
    """Restore a file from the trash to its folder."""
    f = _find(_files(), file_id)
    if not f["in_trash"]:
        raise ValueError(f"{f['name']} is not in the trash")
    f["in_trash"] = False
    return receipt("file", f"Restored {f['name']} to {f['folder'] or 'My Drive'}", id=file_id)


@write
def share_file(file_id: str, person: str, role: Role = "viewer") -> Receipt:
    """Share a file with a contact name or an email address, or change the role they have."""
    f, name = _file(file_id, "editor"), _person(person)[0]
    if name == f["owner"]:
        raise ValueError(f"{name} owns the file")
    f["shared_with"] = [a for a in f["shared_with"] if a["person"] != name] + [{"person": name, "role": role}]
    return receipt("file", f"Shared {f['name']} with {name} as {role}", id=file_id)


@write
def remove_file_access(file_id: str, person: str) -> Receipt:
    """Stop sharing a file with a person."""
    f, name = _file(file_id, "editor"), _person(person)[0]
    if name not in [a["person"] for a in f["shared_with"]]:
        raise ValueError(f"{f['name']} is not shared with {name}")
    f["shared_with"] = [a for a in f["shared_with"] if a["person"] != name]
    return receipt("file", f"{name} can no longer open {f['name']}", id=file_id)


@write
def set_link_access(file_id: str, access: Literal["restricted", "viewer", "commenter", "editor"]) -> Receipt:
    """Set what anyone with the link can do; restricted allows only the people it is shared with."""
    f = _file(file_id, "editor")
    f["link_access"] = access
    return receipt("file", f"Link to {f['name']}: {access} ({f['url']})", id=file_id)


def list_comments(file_id: str, include_resolved: bool = False) -> list[Comment]:
    """List the comments on a file with their replies."""
    _find(_files(), file_id)
    return _deepcopy([c for c in _comments() if c["file_id"] == file_id and (include_resolved or not c["resolved"])])


@write
def add_comment(file_id: str, text: str) -> Receipt:
    """Comment on a file."""
    f, cid = _file(file_id, "commenter"), new_id("comment")
    _comments().append({"id": cid, "file_id": file_id, "author": ME, "date": TODAY, "text": text, "resolved": False, "replies": []})
    return receipt("comment", f"Commented on {f['name']}: {text}", id=cid)


@write
def reply_comment(comment_id: str, text: str = "", resolve: bool = False) -> Receipt:
    """Reply to a comment, resolve it, or both."""
    c = _find(_comments(), comment_id)
    _file(c["file_id"], "commenter")
    if c["resolved"] or not (text.strip() or resolve):
        raise ValueError("the comment is resolved, or there is nothing to do")
    if text.strip():
        c["replies"].append({"author": ME, "text": text, "date": TODAY})
    c["resolved"] = resolve
    done = " and ".join((["resolved the comment"] if resolve else []) + ([f"replied to {c['author']}: {text}"] if text.strip() else []))
    return receipt("comment", done[0].upper() + done[1:], id=comment_id)


def list_versions(file_id: str, limit: int = 10) -> list[Version]:
    """List the saved versions of a file with their text, newest first."""
    rows = _find(_files(), file_id)["versions"]
    return [{**v, "is_current": v is rows[-1]} for v in rows[::-1][:limit]]


@write
def use_version(file_id: str, version_id: str) -> Receipt:
    """Restore the text of an older version as the newest version."""
    f = _file(file_id, "editor")
    v = _find(f["versions"], version_id)
    if v is f["versions"][-1]:
        raise ValueError("this is the current version")
    _save_text(f, v["text"])
    return receipt("version", f"Restored {f['name']} to the version of {v['date']} {v['time']}", id=f["versions"][-1]["id"])


def get_storage() -> Storage:
    """Get the used and total Google storage and the number of files and trashed files."""
    drive = round(6.8 + sum(f["size_kb"] for f in _files()) / 1e6, 2)
    return {"total_gb": 15.0, "used_gb": round(drive + 1.9 + 3.4, 2), "drive_gb": drive, "gmail_gb": 1.9, "photos_gb": 3.4,
            "file_count": sum(not f["in_trash"] for f in _files()), "trash_count": sum(f["in_trash"] for f in _files())}
