"""뉴닉: current issues explained as questions and answers, the daily newsletter, comments, polls and followed topics."""
from __future__ import annotations

from datetime import date as _date, timedelta
from typing import Literal, Optional, TypedDict

from ._core import TODAY, Receipt, receipt, rng, state, write
from ._news import Article, Comment, add_comment, by_id, change, comments, drop_comment, matches, pick, toggle


class Section(TypedDict):
    question: str
    answer: str


class IssueDetail(Article):
    sections: list[Section]
    like_count: int
    comment_count: int
    is_liked: bool
    is_saved: bool


class Brief(TypedDict):
    title: str
    text: str


class Letter(TypedDict):
    date: str
    title: str
    issues: list[Article]
    briefs: list[Brief]


class Topic(TypedDict):
    name: str
    issue_count: int
    is_followed: bool


class PollOption(TypedDict):
    name: str
    votes: int
    percent: int


class Poll(TypedDict):
    issue_id: str
    question: str
    options: list[PollOption]
    total_votes: int
    my_vote: Optional[str]


class ReadIssue(Article):
    read_at: str


class LetterSettings(TypedDict):
    email_on: bool
    push_on: bool
    push_at: str


_Topic = Literal["교육", "환경", "경제", "기술", "문화", "국제", "건강"]

# id, topic, published_at, title, summary, search keywords, sections
_ISSUES = [
    ("nn1", "교육", "2026-12-16T06:00", "새 학기부터 바뀌는 학교 수업, 뭐가 달라져?", "내년 3월부터 학생이 듣고 싶은 과목을 더 많이 고르는 새 학교 정책이 시작돼요.", "school policy education 고등학교 선택 과목",
     [("무슨 일이야?", "내년 3월부터 고등학교에서 학생이 직접 고르는 선택 과목이 늘어나요. 지금은 학교가 정한 시간표를 대부분 똑같이 듣지만, 앞으로는 1학년 2학기부터 관심과 진로에 맞춰 과목을 고를 수 있어요. 한 학기에 고를 수 있는 과목은 최대 3개예요."),
      ("우리 학교에 없는 과목은?", "가까운 학교끼리 함께 여는 공동 수업이나 온라인 수업으로 들을 수 있어요. 온라인 수업도 출석과 과제를 똑같이 확인하고, 학교에서 들은 수업과 같은 학점으로 인정해요."),
      ("평가는 어떻게 바뀌어?", "선택 과목은 친구들과 등수를 비교하는 대신 정해진 목표에 얼마나 도달했는지를 봐요. 시험 한 번의 비중은 최대 40%로 줄고, 발표와 보고서 같은 과정 평가가 늘어나요. 출석률이 3분의 2보다 낮으면 보충 수업을 들어야 해요."),
      ("좋은 점과 걱정되는 점은?", "찬성하는 쪽은 좋아하는 분야를 깊게 배울 수 있다고 말해요. 걱정하는 쪽은 작은 학교는 교사가 부족해 과목 수가 적을 수 있고, 일찍 진로를 정해야 한다는 부담이 생긴다고 지적해요. 교육 당국은 순회 교사와 진로 상담 시간을 늘리겠다고 했어요."),
      ("그래서 언제 뭘 해야 해?", "1월에 학교별 과목 안내서가 나오고, 2월 첫째 주에 온라인으로 신청해요. 개학 뒤 2주 안에는 한 번 바꿀 수 있어요.")]),
    ("nn2", "교육", "2026-12-14T06:00", "학교 온라인 수업, 어디까지 왔을까?", "다른 학교 수업을 화면으로 함께 듣는 공동 수업이 늘고 있어요.", "school online class education 온라인 공동 수업",
     [("무슨 일이야?", "여러 학교 학생이 한 수업을 온라인으로 함께 듣는 공동 수업이 늘고 있어요. 교사 한 명이 실시간으로 가르치고, 학생은 자기 학교 컴퓨터실에서 참여해요."),
      ("왜 하는 거야?", "학생이 적은 학교에서는 과목을 여러 개 열기 어려워요. 함께 들으면 천문학이나 제2외국어처럼 신청자가 적은 과목도 열 수 있어요."),
      ("아쉬운 점은?", "실험이나 실습은 화면만으로 배우기 어려워요. 그래서 한 학기에 두 번은 직접 만나 수업하는 방식이 함께 쓰이고 있어요.")]),
    ("nn3", "교육", "2026-12-10T06:00", "우리 동네 학교가 달라져요: 방과후 교실 확대", "저녁 7시까지 운영하는 방과후 교실이 늘어나요.", "school after-school education 돌봄 방과후",
     [("무슨 일이야?", "저녁 7시까지 문을 여는 방과후 교실이 새 학기부터 늘어나요. 운동, 코딩, 악기처럼 학생이 고르는 활동이 중심이에요."),
      ("누가 이용해?", "처음에는 저학년부터 신청을 받고, 자리가 남으면 다른 학년도 이용할 수 있어요. 간식비를 뺀 수업료는 무료예요."),
      ("남은 숙제는?", "강사를 구하기 어려운 지역이 있고, 늦게 집에 가는 학생의 안전도 챙겨야 해요. 학교는 귀가 버스를 함께 준비하고 있어요.")]),
    ("nn4", "환경", "2026-12-15T06:00", "일회용 컵 보증금, 왜 다시 이야기할까?", "컵을 돌려주면 돈을 돌려받는 제도를 넓히자는 이야기가 나와요.", "environment plastic cup recycling 재활용",
     [("무슨 일이야?", "음료를 살 때 컵값 300원을 더 내고, 컵을 돌려주면 돌려받는 제도를 더 많은 지역으로 넓히자는 이야기가 나오고 있어요."),
      ("효과가 있어?", "시범 운영한 곳에서는 컵 10개 중 6개가 돌아왔어요. 깨끗하게 모인 컵은 다시 재료로 쓰기 쉬워요."),
      ("반대 의견은?", "작은 가게는 컵을 보관할 공간과 일손이 부족하다고 말해요. 그래서 가게 밖에 무인 회수기를 놓는 방법이 대안으로 나왔어요.")]),
    ("nn5", "경제", "2026-12-12T06:00", "간식 가격은 그대로인데 양이 줄었다고?", "가격 대신 양을 줄이는 '슈링크플레이션'을 알아봐요.", "economy price shrinkflation inflation 물가",
     [("무슨 일이야?", "가격은 그대로 두고 양을 줄이는 것을 슈링크플레이션이라고 불러요. 재료값이 오르면 기업은 가격을 올리는 대신 양을 줄이기도 해요."),
      ("왜 문제야?", "포장이 비슷해서 소비자가 알아차리기 어려워요. 100g당 가격으로 따지면 실제로는 값이 오른 셈이에요."),
      ("어떻게 확인해?", "가격표 아래에 작게 적힌 단위 가격을 비교해 보세요. 양이 바뀌면 포장에 석 달 동안 알리도록 하는 규칙도 있어요.")]),
    ("nn6", "기술", "2026-12-11T06:00", "AI가 쓴 글, 표시해야 할까?", "AI로 만든 글과 그림에 표시를 붙이자는 논의가 활발해요.", "technology ai label 인공지능",
     [("무슨 일이야?", "AI로 만든 글, 그림, 영상에 표시를 붙이자는 논의가 활발해요. 진짜와 만든 것을 구별하기 어려워졌기 때문이에요."),
      ("어떻게 표시해?", "눈에 보이는 문구를 넣는 방법과, 파일 안에 보이지 않는 표시를 넣는 방법이 있어요. 둘을 함께 쓰자는 의견이 많아요."),
      ("쟁점은?", "맞춤법만 고친 글도 표시해야 하는지처럼 기준을 정하기가 어려워요. 표시를 지우는 일을 막는 것도 숙제예요.")]),
    ("nn7", "문화", "2026-12-09T06:00", "다시 종이책을 찾는 사람들", "화면에서 잠시 벗어나려고 종이책을 드는 사람이 늘었어요.", "culture book reading 독서 책",
     [("무슨 일이야?", "조용히 모여 각자 책을 읽는 독서 모임이 곳곳에서 열리고 있어요. 대화 없이 한 시간 읽고 헤어지는 방식이 특히 인기예요."),
      ("왜 인기야?", "알림에서 벗어나 집중하고 싶다는 사람이 많아요. 함께 읽으면 혼자일 때보다 오래 읽게 된다는 후기도 있어요."),
      ("어떻게 시작해?", "동네 책방이나 도서관 게시판에서 모임을 찾을 수 있어요. 처음에는 하루 10분, 얇은 책부터 시작해도 충분해요.")]),
    ("nn8", "국제", "2026-12-08T06:00", "바다 쓰레기, 여러 나라가 함께 치운다고?", "바닷가 나라들이 쓰레기 양을 함께 재고 줄이기로 했어요.", "world ocean plastic 해양 플라스틱",
     [("무슨 일이야?", "바닷가에 있는 여러 나라가 강에서 바다로 나가는 쓰레기를 함께 재고 줄이기로 했어요. 매년 결과도 공개해요."),
      ("왜 같이 해?", "쓰레기는 물길을 따라 국경을 넘어요. 한 나라만 치워서는 금방 다시 쌓여요."),
      ("남은 문제는?", "비용을 어떻게 나눌지, 약속을 어기면 어떻게 할지가 아직 정해지지 않았어요.")]),
    ("nn9", "건강", "2026-12-07T06:00", "잠을 몰아서 자도 괜찮을까?", "주말에 몰아 자는 잠의 좋은 점과 나쁜 점을 정리했어요.", "health sleep 수면",
     [("무슨 일이야?", "평일에 못 잔 잠을 주말에 몰아 자는 사람이 많아요. 조금 더 자는 것은 피로를 푸는 데 도움이 돼요."),
      ("얼마나 더 자도 돼?", "전문가들은 평소보다 두 시간 넘게 늦게 일어나지 말라고 권해요. 몸의 시계가 밀리면 월요일이 더 힘들어져요."),
      ("더 좋은 방법은?", "매일 같은 시간에 일어나고, 낮잠은 20분 안으로 자는 것이 좋아요.")]),
]
_ROWS = [{"id": i, "title": t, "topic": c, "published_at": d, "summary": s, "keywords": k,
          "sections": [{"question": q, "answer": a} for q, a in x]} for i, c, d, t, s, k, x in _ISSUES]
_ROWS.sort(key=lambda r: r["published_at"], reverse=True)
_BRIEFS = [
    ("도서관에서 공구도 빌려요", "드릴과 사다리를 빌려주는 동네 도서관이 생겼어요."),
    ("겨울 빛 축제 시작", "바닷가 산책로가 저녁마다 조명으로 빛나요."),
    ("딸기가 싸졌어요", "수확량이 늘면서 딸기값이 지난달보다 내렸어요."),
    ("버스 안내판이 커져요", "정류장 안내판 글씨가 두 배로 커져요."),
    ("학교 체육관 주말 개방", "배드민턴과 탁구를 무료로 즐길 수 있어요."),
    ("밤하늘 보기 좋은 주", "달빛이 약해 별을 보기 좋은 날이 이어져요."),
    ("중고 자전거 수리 지원", "버려진 자전거를 고쳐 필요한 이웃에게 나눠요."),
]
_POLLS = {  # issue id -> (question, two options)
    "nn1": ("선택 과목이 늘어나는 것, 어떻게 생각해요?", ("기대돼요", "걱정돼요")),
    "nn2": ("다른 학교 수업을 온라인으로 듣고 싶어요?", ("듣고 싶어요", "직접 만나는 게 좋아요")),
    "nn3": ("방과후 교실, 저녁 7시까지가 알맞을까요?", ("알맞아요", "너무 늦어요")),
    "nn4": ("컵 보증금 300원, 낼 생각이 있나요?", ("낼 수 있어요", "번거로워요")),
    "nn5": ("단위 가격을 확인하고 사나요?", ("확인해요", "잘 안 봐요")),
    "nn6": ("AI가 쓴 글에 꼭 표시해야 할까요?", ("꼭 해야 해요", "경우에 따라 달라요")),
    "nn7": ("종이책과 전자책, 어느 쪽이 좋아요?", ("종이책", "전자책")),
    "nn8": ("바다 쓰레기 비용은 어떻게 나눠야 할까요?", ("똑같이", "많이 버린 만큼")),
    "nn9": ("주말에 잠을 몰아서 자나요?", ("몰아서 자요", "평소처럼 자요")),
}
_COMMENTS = [("새벽고슴이", "설명이 쉬워서 한 번에 이해됐어요!"), ("궁금한여우", "반대 의견도 같이 알려 줘서 좋아요."),
             ("하루한장", "친구들이랑 이야기해 볼 주제네요."), ("초록모자", "다음에는 해외 사례도 궁금해요."),
             ("느린산책", "저는 아직 잘 모르겠어요. 더 지켜볼래요."), ("노란우산", "주변에도 공유했어요.")]
_HISTORY = [("nn2", "2026-12-15T08:05"), ("nn4", "2026-12-15T07:58"), ("nn5", "2026-12-13T21:10"), ("nn6", "2026-12-11T08:12")]
_SETTINGS: LetterSettings = {"email_on": True, "push_on": False, "push_at": "08:00"}


def _followed() -> list:
    return state("newneek.followed", ["교육", "환경"])


def search_issues(query: str = "", topic: Optional[_Topic] = None, followed_only: bool = False,
                  sort: Literal["latest", "popular"] = "latest") -> list[Article]:
    """Search explained issues by keyword (Korean or English) and topic; followed_only keeps topics the user follows."""
    rows = [r for r in _ROWS if matches(query, r["title"], r["summary"], r["keywords"]) and topic in (None, r["topic"])
            and (r["topic"] in _followed() or not followed_only)]
    if sort == "popular":
        rows.sort(key=lambda r: _likes(r["id"]), reverse=True)
    return [pick(r, Article) for r in rows]


def _likes(issue_id: str) -> int:
    return rng("newneek-likes", issue_id).randint(80, 900) + (issue_id in state("newneek.liked", []))


def get_issue(issue_id: str) -> IssueDetail:
    """Get the full explanation of one issue as question-and-answer sections, with like and comment counts."""
    return {**pick(by_id(_ROWS, issue_id, "issue_id"), Article), "sections": by_id(_ROWS, issue_id, "issue_id")["sections"],
            "like_count": _likes(issue_id), "comment_count": len(comments("newneek", issue_id, _COMMENTS)),
            "is_liked": issue_id in state("newneek.liked", []), "is_saved": issue_id in state("newneek.saved", ["nn6"])}


def list_related_issues(issue_id: str, limit: int = 3) -> list[Article]:
    """List other issues related to one issue, same topic first."""
    topic = by_id(_ROWS, issue_id, "issue_id")["topic"]
    others = [r for r in _ROWS if r["id"] != issue_id]
    return [pick(r, Article) for r in sorted(others, key=lambda r: r["topic"] != topic)][:limit]


def get_newsletter(date: str = TODAY) -> Letter:
    """Get the weekday morning newsletter: main issues and short news; a weekend date gives Friday's letter."""
    day = _date.fromisoformat(date)
    day -= timedelta(days=max(0, day.weekday() - 4))
    issues = [pick(r, Article) for r in _ROWS if r["published_at"][:10] <= str(day)][:2]
    if not issues or str(day) > TODAY:
        raise ValueError(f"no newsletter for {date}")
    n = day.toordinal()
    return {"date": str(day), "title": f"{day.month}월 {day.day}일 뉴닉: {issues[0]['title']}", "issues": issues,
            "briefs": [dict(zip(("title", "text"), _BRIEFS[(n * 3 + k) % 7])) for k in range(3)]}


@write
def like_issue(issue_id: str, liked: bool = True) -> Receipt:
    """Like an issue, or take the like back with liked=False."""
    title = by_id(_ROWS, issue_id, "issue_id")["title"]
    toggle(state("newneek.liked", []), issue_id, liked)
    return receipt("like", f"{title} 좋아요{'' if liked else ' 취소'}", id=issue_id)


@write
def save_issue(issue_id: str, saved: bool = True) -> Receipt:
    """Save an issue to read later, or remove it from the saved list with saved=False."""
    title = by_id(_ROWS, issue_id, "issue_id")["title"]
    toggle(state("newneek.saved", ["nn6"]), issue_id, saved)
    return receipt("saved", f"{title} {'저장' if saved else '저장 해제'}", id=issue_id)


def list_saved_issues() -> list[Article]:
    """List the user's saved issues, last saved first."""
    return [pick(by_id(_ROWS, i, "issue_id"), Article) for i in state("newneek.saved", ["nn6"])]


def list_reading_history(limit: int = 10) -> list[ReadIssue]:
    """List issues the user has read and when, newest first."""
    return [{**pick(by_id(_ROWS, i, "issue_id"), Article), "read_at": t} for i, t in _HISTORY][:limit]


def list_comments(issue_id: str, sort: Literal["latest", "popular"] = "latest") -> list[Comment]:
    """List reader comments on an issue."""
    by_id(_ROWS, issue_id, "issue_id")
    rows = comments("newneek", issue_id, _COMMENTS)[::-1]
    return rows if sort == "latest" else sorted(rows, key=lambda c: -c["like_count"])


@write
def post_comment(issue_id: str, text: str) -> Receipt:
    """Comment on an issue."""
    title = by_id(_ROWS, issue_id, "issue_id")["title"]
    return receipt("comment", f"{title}에 댓글: {text}", id=add_comment("newneek", issue_id, _COMMENTS, text))


@write
def delete_comment(comment_id: str) -> Receipt:
    """Delete one of the user's own comments."""
    return receipt("comment", f"댓글 삭제: {drop_comment('newneek', comment_id)}", id=comment_id)


def get_poll(issue_id: str) -> Poll:
    """Get the reader poll of an issue with the current votes."""
    by_id(_ROWS, issue_id, "issue_id")
    question, names = _POLLS[issue_id]
    mine, g = state("newneek.votes", {}).get(issue_id), rng("newneek-poll", issue_id)
    votes = [g.randint(200, 1500) + (n == mine) for n in names]
    first = round(100 * votes[0] / sum(votes))
    return {"issue_id": issue_id, "question": question, "total_votes": sum(votes), "my_vote": mine,
            "options": [{"name": n, "votes": v, "percent": p} for n, v, p in zip(names, votes, (first, 100 - first))]}


@write
def post_vote(issue_id: str, option: str) -> Receipt:
    """Vote in an issue's poll with the name of one option; a new vote replaces the old one."""
    if option not in [o["name"] for o in get_poll(issue_id)["options"]]:
        raise ValueError(f"unknown option: {option}")
    state("newneek.votes", {})[issue_id] = option
    return receipt("vote", f"{_POLLS[issue_id][0]} {option}에 투표", id=issue_id)


def list_topics() -> list[Topic]:
    """List topics with the number of issues and whether the user follows them."""
    names = [r["topic"] for r in _ROWS]
    return [{"name": n, "issue_count": names.count(n), "is_followed": n in _followed()} for n in dict.fromkeys(names)]


@write
def follow_topic(topic: _Topic, followed: bool = True) -> Receipt:
    """Follow a topic, or unfollow it with followed=False."""
    if topic not in {r["topic"] for r in _ROWS}:
        raise ValueError(f"unknown topic: {topic}")
    toggle(_followed(), topic, followed)
    return receipt("topic", f"{topic} 주제 {'팔로우' if followed else '팔로우 취소'}", id=topic)


def get_newsletter_settings() -> LetterSettings:
    """Get how the user receives the daily newsletter: email, push and push time."""
    return dict(state("newneek.letter", _SETTINGS))


@write
def update_newsletter_settings(email_on: Optional[bool] = None, push_on: Optional[bool] = None,
                               push_at: Optional[str] = None) -> Receipt:
    """Turn the newsletter email or push on or off, or change the push time; only the given ones change."""
    s = state("newneek.letter", _SETTINGS)
    change(s, email_on=email_on, push_on=push_on, push_at=push_at)
    return receipt("newsletter", f"뉴스레터 이메일 {'켬' if s['email_on'] else '끔'}, 푸시 {'켬' if s['push_on'] else '끔'} ({s['push_at']})")
