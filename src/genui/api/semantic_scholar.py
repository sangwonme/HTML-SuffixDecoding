"""Semantic Scholar: paper search, details, citations, authors, recommendations, library and alerts. All papers, authors and venues are invented."""
from __future__ import annotations

import re
from typing import Literal, Optional, TypedDict

from ._core import TODAY, Receipt, new_id, receipt, state, write
from ._scenario import find


class Paper(TypedDict):
    id: str
    title: str
    authors: list[str]
    year: int
    venue: str
    field: str
    citations: int
    open_access: bool
    url: str


class PaperDetail(Paper):
    abstract: str
    study_type: str
    participants: int
    key_findings: list[str]
    limitations: str
    reference_ids: list[str]


class Snippet(TypedDict):
    paper_id: str
    paper_title: str
    year: int
    section: Literal["abstract", "key findings", "limitations"]
    text: str


class CitationText(TypedDict):
    paper_id: str
    style: Literal["APA", "MLA", "BibTeX"]
    text: str


class Author(TypedDict):
    id: str
    name: str
    affiliation: str
    paper_count: int
    citations: int
    h_index: int


class AuthorDetail(Author):
    fields: list[str]
    coauthors: list[str]
    most_cited_paper: str


class Folder(TypedDict):
    name: str
    paper_count: int


class Alert(TypedDict):
    id: str
    type: Literal["topic", "author", "citations"]
    target: str  # search words, author id or paper id
    label: str
    created_on: str


_FIELDS = {"p1": "Psychology", "p2": "Education", "p3": "Psychology", "p4": "Psychology", "p5": "Health", "p6": "Education", "p7": "Biology",
           "p8": "Environmental Science", "p9": "Education", "p10": "Health", "p11": "Computer Science", "p12": "Computer Science",
           "p13": "Environmental Science", "p14": "Engineering", "p15": "Health", "p16": "Psychology"}
_REFERENCES = {"p1": ["p2", "p4"], "p2": ["p6"], "p3": ["p1", "p2", "p4"], "p5": ["p2"], "p8": ["p7"], "p9": ["p4", "p6"], "p10": ["p5"], "p11": ["p9"],
               "p12": ["p9", "p11"], "p14": ["p13"], "p15": ["p4"], "p16": ["p1", "p2", "p3", "p5", "p9"]}  # paper -> earlier papers it cites
_KEYS = ["id", "title", "authors", "year", "venue", "citations", "open_access", "study_type", "participants", "abstract", "key_findings", "limitations"]
_PAPERS = [dict(zip(_KEYS, r), url=f"https://example.com/papers/{r[0]}", field=_FIELDS[r[0]], reference_ids=_REFERENCES.get(r[0], [])) for r in [
    ("p1", "Eight Hours or Six: Sleep Length and Next-Day Memory in Teenagers", ["Nora Samplewell", "Theo Placeholder"], 2023, "Imaginary Journal of Sleep", 84, True, "Randomized experiment", 120,
     "Teenagers were randomly given 8 hours or 6 hours in bed for one week and took a word memory test each morning. The 8-hour group remembered more words.",
     ["The 8-hour group recalled 18% more words", "The gap grew from day 1 to day 5"], "One week only; one school."),
    ("p2", "Sleep Habits and Memory Scores Across One School Year", ["Iris Mockford", "Owen Testerman"], 2021, "Fictional Review of Adolescent Learning", 142, True, "Observational study", 640,
     "Students wore sleep trackers for a school year. Longer average sleep went together with higher memory scores, after adjusting for study time.",
     ["Each extra hour of sleep went with a 4-point higher memory score (out of 100)", "The link was weaker above 9 hours"], "Cannot show that sleep caused the higher scores."),
    ("p3", "Regular Bedtimes May Matter More Than Long Sleep for Teenage Memory", ["Lena Dummyson"], 2024, "Imaginary Journal of Sleep", 31, False, "Observational study", 210,
     "This study compared sleep length and bedtime regularity as predictors of memory in teenagers. Regularity predicted memory better than length.",
     ["Sleep length alone had no clear effect on memory", "Students with regular bedtimes scored 9% higher"], "Sleep length was self-reported."),
    ("p4", "Short Naps After Class and Word Recall", ["Theo Placeholder", "Maya Exampleton"], 2020, "Pretend Letters in Memory Research", 67, True, "Randomized experiment", 72,
     "Students either napped for 30 minutes or rested quietly after learning a word list. Nappers had better recall that evening.",
     ["Nappers recalled 11% more words", "The benefit was gone after one week"], "Small sample of adults aged 18 to 22."),
    ("p5", "Evening Phone Use and Sleep Quality in High School Students", ["Maya Exampleton", "Iris Mockford"], 2022, "Fictional Review of Adolescent Learning", 98, True, "Observational study", 415,
     "Students recorded evening phone use and sleep. More phone use in the last hour before bed went with shorter sleep.",
     ["Heavy users slept 42 minutes less per night", "Phone use before 9 p.m. had no clear link to sleep"], "Phone use was self-reported."),
    ("p6", "Aerobic Exercise and Attention in the Classroom", ["Omar Fictionberg"], 2019, "Pretend Letters in Memory Research", 120, True, "Randomized experiment", 180,
     "Classes did 20 minutes of aerobic exercise or a seated activity before a lesson. Attention was higher after exercise.",
     ["Attention scores rose 7% after exercise", "The effect lasted about 50 minutes"], "Only attention was tested, not grades."),
    ("p7", "Blue Light and Lettuce Growth in Indoor Farms", ["Hana Inventley", "Omar Fictionberg"], 2022, "Make-Believe Plant Science", 45, True, "Laboratory experiment", 0,
     "Lettuce was grown under four light colors for 30 days. Plants under mixed red and blue light grew the most.",
     ["Mixed light gave 22% more leaf mass than white light", "Blue light alone gave shorter plants"], "One lettuce variety."),
    ("p8", "Measuring Microplastics in City Streams with Low-Cost Filters", ["Hana Inventley"], 2023, "Invented Journal of Environmental Methods", 53, False, "Field study", 0,
     "A low-cost filter was used to count microplastics in water from 12 city streams before and after rain.",
     ["Counts were 3 times higher after rain", "The filter caught 85% of test particles"], "Particles under 0.1 mm were not counted."),
    ("p9", "Spaced Practice Beats Cramming for Science Vocabulary", ["Iris Mockford", "Lena Dummyson"], 2021, "Fictional Review of Adolescent Learning", 156, True, "Randomized experiment", 150,
     "Students learned science words in one long session or in five short sessions. The short sessions led to better recall three weeks later.",
     ["Spaced learners recalled 24% more words after three weeks", "Both groups did equally well on the first day"], "Only vocabulary was tested."),
    ("p10", "A One-Week Social Media Break and Mood in High School Students", ["Maya Exampleton"], 2024, "Pretend Journal of Youth Wellbeing", 38, True, "Randomized experiment", 240,
     "Students either stopped using social media for a week or kept their habits. The break group reported a slightly better mood.",
     ["Mood scores rose by 5 points out of 100", "The effect faded two weeks later"], "Students knew which group they were in."),
    ("p11", "Small Language Models for Reading Practice on Phones", ["Ravi Notarealname", "Sora Madeupson"], 2025, "Proceedings of the Invented Conference on Learning Technology", 27, True, "Field study", 96,
     "A small language model ran on students' phones and asked questions about short texts. Students practiced more often with it than with printed questions.",
     ["Students practiced 2.1 times as many days per week", "Answers appeared in under 2 seconds on most phones"], "Reading scores were not compared."),
    ("p12", "Can AI Feedback Improve Student Essays?", ["Sora Madeupson", "Iris Mockford"], 2025, "Fictional Review of Adolescent Learning", 44, False, "Randomized experiment", 310,
     "Students revised an essay after feedback from a teacher, an AI system or both. The group with both kinds of feedback improved the most.",
     ["Both kinds together raised scores by 12%", "AI feedback alone raised scores by 6%"], "One essay task in one language."),
    ("p13", "Cool Roofs and Classroom Temperature During Heat Waves", ["Hana Inventley", "Ravi Notarealname"], 2022, "Invented Journal of Environmental Methods", 61, True, "Field study", 0,
     "Climate change brings more heat waves. White roof paint was tested on 10 schools during one summer. Classrooms under painted roofs stayed cooler.",
     ["Painted roofs lowered afternoon temperature by 2.3 degrees", "The effect was small on cloudy days"], "One summer in one city."),
    ("p14", "Giving Old Phone Batteries a Second Life in Home Solar Storage", ["Ravi Notarealname"], 2023, "Invented Journal of Environmental Methods", 49, True, "Laboratory experiment", 0,
     "Used phone batteries were joined into small packs and charged by a solar panel for 300 cycles. Most packs kept enough capacity for night lighting.",
     ["Packs kept 81% of their capacity after 300 cycles", "One in nine batteries had to be replaced"], "Tested only at room temperature."),
    ("p15", "Afternoon Caffeine and Bedtime in Young Adults", ["Theo Placeholder"], 2022, "Imaginary Journal of Sleep", 73, True, "Randomized experiment", 64,
     "Young adults drank coffee with or without caffeine at 4 p.m. Caffeine delayed sleep that night.",
     ["Caffeine delayed sleep by 34 minutes", "Regular coffee drinkers were affected less"], "One dose size and one time of day."),
    ("p16", "Sleep and Learning in Adolescents: A Review of 30 Studies", ["Nora Samplewell", "Lena Dummyson"], 2025, "Imaginary Journal of Sleep", 19, True, "Review", 0,
     "This review compares 30 studies of sleep and school learning in adolescents. Most experiments found a benefit of longer sleep, but observational studies disagreed.",
     ["9 of 11 experiments found better learning after longer sleep", "Only half of the 19 observational studies agreed"], "Studies measured sleep in different ways."),
]]
_AUTHORS = {f"au{n}": (name, place) for n, (name, place) in enumerate([
    ("Nora Samplewell", "Imaginary University"), ("Theo Placeholder", "Imaginary University"), ("Iris Mockford", "Fictional College of Education"),
    ("Owen Testerman", "Fictional College of Education"), ("Lena Dummyson", "Pretend Institute of Psychology"), ("Maya Exampleton", "Pretend Institute of Psychology"),
    ("Omar Fictionberg", "Make-Believe University"), ("Hana Inventley", "Make-Believe University"), ("Ravi Notarealname", "Invented Institute of Technology"),
    ("Sora Madeupson", "Invented Institute of Technology")], 1)}
_STOPWORDS = {"the", "and", "for", "with", "does", "how", "what", "effect", "effects", "study", "studies", "paper", "papers", "about", "are", "that",
              "of", "in", "on", "to", "is", "do", "an", "my", "me", "by", "or", "it", "from", "can", "find", "which"}
_LIBRARY = {"Reading list": ["p9", "p6"], "Science presentation": ["p2"]}
_ALERTS: list[Alert] = [{"id": "al1", "type": "topic", "target": "sleep", "label": "Topic: sleep", "created_on": "2026-12-10"}]


def _words(text: str) -> list[str]:
    """Search words without a plural s."""
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"\w{2,}", text.lower()) if w not in _STOPWORDS]


def _has(word: str, text: str) -> bool:
    """Whether a word of the text starts with the search word."""
    return re.search(rf"\b{word}", text.lower()) is not None


def _short(papers: list[dict]) -> list[Paper]:
    return [{k: p[k] for k in Paper.__annotations__} for p in papers]


def _by(sort: str):
    return lambda p: (-p[sort], p["id"])


def _library() -> dict:
    return state("semantic_scholar.library", _LIBRARY)


def _folder(name: str) -> list[str]:
    if name not in _library():
        raise ValueError(f"unknown folder: {name}")
    return _library()[name]


def _author(author_id: str) -> Author:
    if author_id not in _AUTHORS:
        raise ValueError(f"unknown id: {author_id}")
    name, place = _AUTHORS[author_id]
    cited = sorted((p["citations"] for p in _PAPERS if name in p["authors"]), reverse=True)
    return {"id": author_id, "name": name, "affiliation": place, "paper_count": len(cited), "citations": sum(cited),
            "h_index": sum(c >= n for n, c in enumerate(cited, 1))}


def search_papers(query: str, year_from: Optional[int] = None, open_access_only: bool = False,
                  sort: Literal["relevance", "citations", "year"] = "relevance", limit: int = 5,
                  field: Optional[Literal["Psychology", "Education", "Health", "Biology", "Environmental Science", "Computer Science", "Engineering"]] = None) -> list[Paper]:
    """Search papers by English keywords in the title, abstract, authors and venue."""
    words = _words(query)
    scored = []
    for p in _PAPERS:
        title, body = p["title"], " ".join([p["abstract"], p["venue"], *p["authors"]])
        score = sum(2 * _has(w, title) + _has(w, body) for w in words)
        if score and (year_from is None or p["year"] >= year_from) and (p["open_access"] or not open_access_only) and field in (None, p["field"]):
            scored.append((score, p))
    scored.sort(key=lambda sp: sp[0] if sort == "relevance" else sp[1][sort], reverse=True)
    return _short([p for _, p in scored[:max(limit, 0)]])


def get_paper(paper_id: str) -> PaperDetail:
    """Get a paper with its abstract, study type, participants, key findings, limitations and references."""
    return dict(find(_PAPERS, paper_id))


def list_citations(paper_id: str, sort: Literal["citations", "year"] = "citations") -> list[Paper]:
    """List later papers in the database that cite a paper, most cited or newest first."""
    find(_PAPERS, paper_id)
    return _short(sorted((p for p in _PAPERS if paper_id in p["reference_ids"]), key=_by(sort)))


def list_references(paper_id: str) -> list[Paper]:
    """List earlier papers in the database that a paper cites."""
    return _short([find(_PAPERS, i) for i in find(_PAPERS, paper_id)["reference_ids"]])


def list_recommended_papers(paper_ids: list[str], limit: int = 5) -> list[Paper]:
    """Recommend papers similar to the given ones, by field, authors, title words and citations."""
    given, scored, generic = [find(_PAPERS, i) for i in paper_ids], [], {"one", "high", "school", "student", "year", "phone"}
    for p in _PAPERS:
        score = sum(2 * (p["field"] == g["field"]) + len(set(p["authors"]) & set(g["authors"])) + 2 * len((set(_words(p["title"])) & set(_words(g["title"]))) - generic)
                    + 2 * (p["id"] in g["reference_ids"] or g["id"] in p["reference_ids"]) for g in given)
        if score > 2 and p["id"] not in paper_ids:
            scored.append((score, p))
    scored.sort(key=lambda sp: -sp[0])
    return _short([p for _, p in scored[:max(limit, 0)]])


def search_snippets(query: str, paper_ids: Optional[list[str]] = None, limit: int = 5) -> list[Snippet]:
    """Find sentences in papers that match the query, for quoting as evidence; paper_ids limits the search to those papers."""
    words, rows = _words(query), []
    for p in _PAPERS if paper_ids is None else [find(_PAPERS, i) for i in paper_ids]:
        parts = [("abstract", s) for s in re.split(r"(?<=[a-z]\.) (?=[A-Z])", p["abstract"])]
        for section, text in parts + [("key findings", f) for f in p["key_findings"]] + [("limitations", p["limitations"])]:
            score = sum(_has(w, text) for w in words)
            if score:
                rows.append((score, {"paper_id": p["id"], "paper_title": p["title"], "year": p["year"], "section": section, "text": text}))
    rows.sort(key=lambda r: -r[0])
    return [r for _, r in rows[:max(limit, 0)]]


def get_citation(paper_id: str, style: Literal["APA", "MLA", "BibTeX"] = "APA") -> CitationText:
    """Get a ready-to-paste citation of a paper in APA, MLA or BibTeX style."""
    p = find(_PAPERS, paper_id)
    names = [n.rsplit(" ", 1) for n in p["authors"]]  # [first, last]
    stop = "" if p["title"].endswith("?") else "."
    if style == "APA":
        text = f"{', & '.join(f'{last}, {first[0]}.' for first, last in names)} ({p['year']}). {p['title']}{stop} {p['venue']}."
    elif style == "MLA":
        others = "".join(f", and {first} {last}" for first, last in names[1:])
        text = f"{names[0][1]}, {names[0][0]}{others}. \"{p['title']}{stop}\" {p['venue']}, {p['year']}."
    else:
        text = (f"@article{{{names[0][1].lower()}{p['year']}, title={{{p['title']}}}, author={{{' and '.join(f'{last}, {first}' for first, last in names)}}}, "
                f"journal={{{p['venue']}}}, year={{{p['year']}}}}}")
    return {"paper_id": paper_id, "style": style, "text": text}


def search_authors(query: str) -> list[Author]:
    """Search authors by name or affiliation, most cited first."""
    rows = [_author(i) for i, (name, place) in _AUTHORS.items() if query.lower() in f"{name} {place}".lower()]
    return sorted(rows, key=lambda a: -a["citations"])


def get_author(author_id: str) -> AuthorDetail:
    """Get an author's research fields, coauthors and most cited paper."""
    a = _author(author_id)
    papers = sorted((p for p in _PAPERS if a["name"] in p["authors"]), key=_by("citations"))
    return {**a, "fields": sorted({p["field"] for p in papers}), "coauthors": sorted({n for p in papers for n in p["authors"]} - {a["name"]}),
            "most_cited_paper": papers[0]["title"]}


def list_author_papers(author_id: str, sort: Literal["citations", "year"] = "year") -> list[Paper]:
    """List an author's papers, newest or most cited first."""
    name = _author(author_id)["name"]
    return _short(sorted((p for p in _PAPERS if name in p["authors"]), key=_by(sort)))


def list_library_folders() -> list[Folder]:
    """List the folders in the user's library."""
    return [{"name": n, "paper_count": len(ids)} for n, ids in _library().items()]


@write
def create_library_folder(name: str) -> Receipt:
    """Create an empty library folder; its name is its id."""
    name = name.strip()
    if not name or name in _library():
        raise ValueError(f"folder name is empty or already used: {name}")
    _library()[name] = []
    return receipt("folder", f"Created folder {name}", id=name)


@write
def delete_library_folder(name: str) -> Receipt:
    """Delete a library folder and remove its papers from the library."""
    count = len(_folder(name))
    del _library()[name]
    return receipt("folder", f"Deleted folder {name} ({count} papers)", id=name)


def list_library_papers(folder: Optional[str] = None) -> list[Paper]:
    """List saved papers in one library folder, or in all folders."""
    ids = _folder(folder) if folder else dict.fromkeys(i for f in _library().values() for i in f)
    return _short([find(_PAPERS, i) for i in ids])


@write
def save_paper(paper_id: str, folder: str = "Reading list", saved: bool = True) -> Receipt:
    """Save a paper to a library folder, or remove it from that folder with saved=False."""
    title, ids = find(_PAPERS, paper_id)["title"], _folder(folder)
    if saved == (paper_id in ids):
        raise ValueError(f"{paper_id} is {'already' if saved else 'not'} in {folder}")
    ids.insert(0, paper_id) if saved else ids.remove(paper_id)
    return receipt("saved", f"{'Saved to' if saved else 'Removed from'} {folder}: {title}", id=paper_id)


def list_alerts() -> list[Alert]:
    """List the user's email alerts for new papers."""
    return list(state("semantic_scholar.alerts", _ALERTS))


@write
def create_alert(type: Literal["topic", "author", "citations"], target: str) -> Receipt:
    """Get an email about new papers on a topic (search words), by an author (author id) or citing a paper (paper id)."""
    if not target.strip() or (type, target) in {(a["type"], a["target"]) for a in list_alerts()}:
        raise ValueError("the target is empty or already has an alert")
    label = {"topic": lambda: f"Topic: {target}", "author": lambda: f"New papers by {_author(target)['name']}",
             "citations": lambda: f"New citations of {find(_PAPERS, target)['title']}"}[type]()
    aid = new_id("alert")
    state("semantic_scholar.alerts", _ALERTS).append({"id": aid, "type": type, "target": target, "label": label, "created_on": TODAY})
    return receipt("alert", f"Alert created. {label}", id=aid)


@write
def delete_alert(alert_id: str) -> Receipt:
    """Delete an email alert."""
    rows = state("semantic_scholar.alerts", _ALERTS)
    a = find(rows, alert_id)
    rows.remove(a)
    return receipt("alert", f"Alert deleted. {a['label']}", id=alert_id)
