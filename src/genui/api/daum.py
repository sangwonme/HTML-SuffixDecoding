"""다음: news from many Korean outlets, comments, keyword alerts and 다음 카페 (outlets and cafes are fictional)."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from ._core import NOW, TODAY, USER, Receipt, new_id, receipt, rng, state, write
from ._news import Article, Comment, add_comment, by_id, comments, drop_comment, matches, pick, toggle


class NewsItem(Article):
    press: str
    views: int


class Reaction(TypedDict):
    name: str
    count: int


class NewsDetail(NewsItem):
    text: str
    reactions: list[Reaction]
    my_reaction: Optional[str]
    comment_count: int
    is_saved: bool


class Press(TypedDict):
    name: str
    category: str
    article_count: int
    is_subscribed: bool


class TrendingKeyword(TypedDict):
    rank: int
    keyword: str
    change: Literal["up", "down", "same", "new"]
    top_headline: str


class KeywordAlert(TypedDict):
    keyword: str
    news_count: int
    latest_headline: Optional[str]


class Cafe(TypedDict):
    id: str
    name: str
    about: str
    member_count: int
    is_joined: bool


class CafePost(TypedDict):
    id: str
    cafe_id: str
    cafe_name: str
    title: str
    author: str
    posted_at: str
    views: int
    comment_count: int


class CafePostDetail(CafePost):
    text: str
    is_mine: bool


_Reaction = Literal["추천해요", "좋아요", "감동이에요", "슬퍼요", "화나요"]

# id, topic, press, time, views, title, summary, text
_NEWS = [
    ("dm1", "사회", "한빛일보", "08:30", 48200, "겨울방학 앞두고 청소년 체험 프로그램 접수 시작", "과학관과 도서관이 무료 체험 200여 개를 엽니다.",
     "겨울방학을 앞두고 전국 과학관과 도서관이 청소년 체험 프로그램 접수를 시작했다. 로봇 만들기, 천체 관측, 글쓰기 등 200여 개 강좌가 마련됐다. 대부분 무료이며 재료비만 내는 강좌도 있다. 신청은 각 기관 홈페이지에서 선착순으로 받는다. 인기 강좌는 하루 만에 마감될 수 있어 서두르는 것이 좋다."),
    ("dm2", "경제", "새아침경제", "09:20", 45100, "대형마트, 연말 먹거리 할인 확대", "과일과 정육 품목을 중심으로 최대 40% 할인합니다.",
     "대형마트들이 연말을 맞아 먹거리 할인을 확대한다. 과일과 정육, 냉동식품이 주요 대상이며 할인율은 최대 40%다. 행사는 오는 일요일까지 이어진다. 일부 품목은 회원만 할인받을 수 있어 조건을 확인해야 한다. 소비자 단체는 할인 전 가격과 단위 가격을 함께 비교하라고 조언했다."),
    ("dm3", "IT", "디지털누리", "09:05", 39800, "스마트폰 배터리, 겨울에 빨리 닳는 이유", "추운 날에는 배터리 속 화학 반응이 느려집니다.",
     "추운 날 스마트폰 배터리가 빨리 닳는 것은 고장이 아니다. 기온이 내려가면 배터리 속 화학 반응이 느려져 한 번에 꺼내 쓸 수 있는 전기가 줄어든다. 따뜻한 곳으로 옮기면 대부분 원래대로 돌아온다. 야외에서는 안주머니에 넣어 두는 것이 도움이 된다. 차가운 상태에서 바로 충전하면 배터리 수명이 짧아질 수 있다."),
    ("dm4", "문화", "온누리문화", "07:55", 33500, "동네 책방 겨울 축제, 이번 주말 열려", "작은 책방 50곳이 낭독회와 전시를 엽니다.",
     "동네 책방 50곳이 함께 여는 겨울 책 축제가 이번 주말 열린다. 책방마다 낭독회와 그림 전시, 책 교환 행사를 준비했다. 세 곳 이상 방문해 도장을 모으면 기념 책갈피를 받는다. 참가비는 없지만 낭독회는 미리 신청해야 한다. 주최 측은 작은 책방이 동네 사랑방이 되기를 바란다고 밝혔다."),
    ("dm5", "스포츠", "스포츠마당", "09:40", 31900, "빙상장 이용객 늘어…주말 예약은 필수", "공공 빙상장이 주말 입장 인원을 제한합니다.",
     "추위가 이어지면서 공공 빙상장을 찾는 시민이 늘고 있다. 운영 측은 안전을 위해 주말 회차별 입장 인원을 300명으로 제한한다. 예약은 이용일 사흘 전부터 온라인으로 할 수 있다. 헬멧은 무료로 빌려주며 장갑은 직접 준비해야 한다. 초보자를 위한 무료 강습은 매일 오전 11시에 열린다."),
    ("dm6", "사회", "시민저널", "09:10", 28700, "골목길 눈 치우기, 주민이 미리 준비한다", "주민 봉사단이 제설 도구를 나눠 씁니다.",
     "주민들이 다음 눈에 대비해 골목길 제설 준비에 나섰다. 주민 봉사단은 동네 열두 곳에 제설 도구함을 설치했다. 누구나 삽과 모래를 꺼내 쓰고 제자리에 두면 된다. 봉사단은 홀로 사는 어르신 집 앞을 먼저 치울 계획이다. 참여를 원하는 주민은 주민센터에 신청하면 된다."),
    ("dm7", "경제", "한빛일보", "08:10", 24600, "중고 거래, 안전하게 하는 네 가지 방법", "직접 만나고 안전 결제를 쓰는 것이 기본입니다.",
     "중고 거래가 늘면서 안전 수칙을 지키는 것이 중요해졌다. 전문가들은 사람이 많은 곳에서 직접 만나 물건을 확인하라고 권한다. 택배로 거래할 때는 안전 결제를 쓰는 것이 좋다. 시세보다 지나치게 싼 물건은 의심해야 한다. 대화와 결제 기록은 거래가 끝난 뒤에도 한 달가량 보관하는 것이 안전하다."),
    ("dm8", "IT", "새아침경제", "07:40", 22300, "학교에서 쓰는 AI 도구, 교사들이 직접 평가", "교사 모임이 수업용 AI 도구 비교 자료를 공개했습니다.",
     "교사 모임이 수업에 쓰는 AI 도구를 직접 써 보고 비교 자료를 공개했다. 정확성, 개인정보 보호, 사용 편의성 세 가지를 살폈다. 교사들은 글쓰기 피드백에는 도움이 되지만 사실 확인은 사람이 해야 한다고 평가했다. 학생 이름 같은 정보는 입력하지 말라는 주의도 담았다. 자료는 누구나 무료로 내려받을 수 있다."),
    ("dm9", "문화", "시민저널", "08:50", 19800, "집에서 즐기는 겨울 음악회, 온라인 무료 중계", "지역 교향악단이 토요일 저녁 공연을 중계합니다.",
     "지역 교향악단이 토요일 저녁 겨울 음악회를 온라인으로 무료 중계한다. 공연은 오후 7시에 시작해 약 80분 동안 이어진다. 겨울을 주제로 한 관현악곡과 영화 음악을 연주한다. 중계 화면에는 곡 해설이 자막으로 나온다. 공연 뒤 일주일 동안 다시 볼 수 있다."),
    ("dm10", "스포츠", "온누리문화", "08:00", 17400, "겨울 달리기, 준비운동은 두 배로", "기온이 낮을수록 몸을 천천히 풀어야 합니다.",
     "겨울 달리기는 준비운동이 중요하다. 기온이 낮으면 근육이 굳어 다치기 쉽기 때문이다. 전문가들은 실내에서 10분 이상 몸을 풀고 나가라고 권한다. 두꺼운 옷 한 벌보다 얇은 옷을 여러 겹 입는 편이 낫다. 길이 얼었다면 달리기 대신 빠르게 걷는 것이 안전하다."),
    ("dm11", "사회", "디지털누리", "07:20", 15200, "대중교통 분실물, 앱으로 찾는다", "지하철과 버스 분실물을 한 번에 검색할 수 있습니다.",
     "지하철과 버스에서 잃어버린 물건을 한 번에 찾는 서비스가 나왔다. 앱에 날짜와 물건 종류를 넣으면 비슷한 습득물이 사진과 함께 나온다. 찾은 물건은 가까운 역에서 신분증을 보여 주고 받으면 된다. 가장 많이 잃어버리는 물건은 이어폰과 지갑이다. 습득물은 일주일 뒤 유실물 센터로 옮겨진다."),
    ("dm12", "경제", "시민저널", "07:10", 13900, "난방비 아끼는 작은 습관", "실내 온도를 1도만 낮춰도 도움이 됩니다.",
     "난방비를 아끼는 방법은 생각보다 간단하다. 실내 온도를 1도만 낮춰도 에너지 사용량이 눈에 띄게 줄어든다. 창문 틈을 막고 두꺼운 커튼을 치면 열이 덜 빠져나간다. 짧은 외출 때는 난방을 끄기보다 온도를 조금 낮추는 편이 낫다. 보일러 필터는 겨울이 시작될 때 한 번 청소하는 것이 좋다."),
    ("dm13", "IT", "한빛일보", "06:50", 12500, "비밀번호, 길고 외우기 쉬운 문장으로", "복잡한 기호보다 길이가 중요합니다.",
     "안전한 비밀번호를 만들 때는 길이가 중요하다. 전문가들은 낱말 네 개 이상을 이은 문장형 비밀번호를 권한다. 같은 비밀번호를 여러 곳에 쓰는 것은 위험하다. 비밀번호 관리 앱을 쓰면 사이트마다 다르게 만들 수 있다. 중요한 계정에는 두 단계 인증도 함께 켜 두는 것이 좋다."),
    ("dm14", "문화", "디지털누리", "06:40", 11200, "손글씨 엽서 다시 인기", "문구점에서 엽서를 찾는 사람이 늘었습니다.",
     "연말을 앞두고 손글씨 엽서가 다시 인기를 끌고 있다. 문구점들은 엽서를 찾는 손님이 늘었다고 말한다. 짧은 글이라도 직접 쓰면 마음이 더 잘 전해진다는 반응이다. 손글씨 수업을 여는 작은 공방도 생겼다. 연말 전에 도착하게 하려면 이번 주 안에 부치는 것이 안전하다."),
    ("dm15", "스포츠", "시민저널", "06:30", 9800, "학교 체육관, 주말에 주민에게 열린다", "배드민턴과 탁구를 무료로 즐길 수 있습니다.",
     "학교 체육관이 주말마다 주민에게 열린다. 배드민턴과 탁구를 무료로 즐길 수 있고 장비도 빌려준다. 한 번에 두 시간까지 이용할 수 있으며 예약은 온라인으로 받는다. 실내 운동화는 직접 가져와야 한다. 운영 측은 이용자가 많으면 평일 저녁에도 문을 열 계획이다."),
]
_ROWS = [{"id": i, "title": t, "topic": c, "published_at": f"{TODAY}T{h}", "summary": s, "press": p, "views": v, "text": x}
         for i, c, p, h, v, t, s, x in _NEWS]
_PRESSES = [("한빛일보", "종합"), ("시민저널", "종합"), ("새아침경제", "경제"), ("디지털누리", "IT"), ("온누리문화", "문화"), ("스포츠마당", "스포츠")]
_TRENDS = [("겨울방학 체험", "new"), ("대형마트 할인", "up"), ("스마트폰 배터리", "up"), ("동네 책방", "same"), ("빙상장", "new"),
           ("난방비", "down"), ("중고 거래", "same"), ("비밀번호", "up"), ("손글씨", "new"), ("겨울 음악회", "down")]
_COMMENTS = [("바람따라", "유용한 정보 고맙습니다."), ("아침커피", "저도 이번 주말에 해 보려고요."), ("동네한바퀴", "우리 동네에도 있으면 좋겠네요."),
             ("느긋한곰", "직접 해 보니 생각보다 쉬웠어요."), ("파란대문", "조금 더 자세한 설명이 있으면 좋겠어요."), ("별사탕", "가족에게도 알려 줘야겠어요.")]
_CAFES = [("cf1", "공부하는 사람들", "공부 방법과 시간 관리를 나누는 카페", 18240), ("cf2", "집밥 연구소", "쉬운 집밥 요리법을 모으는 카페", 52310),
          ("cf3", "두 바퀴 산책", "자전거 초보를 위한 카페", 9120), ("cf4", "주말 보드게임", "보드게임을 소개하고 함께하는 카페", 6480)]
_CAFE_POSTS = [  # id, cafe, author, time, views, title, text
    ("cp1", "cf1", "연필두자루", "2026-12-16T08:40", 320, "집중이 안 될 때 쓰는 25분 타이머", "25분 공부하고 5분 쉬는 방법을 한 달 써 봤어요. 처음에는 25분도 길었는데 지금은 네 번까지 이어서 할 수 있어요. 쉬는 시간에 휴대전화를 보지 않는 것이 가장 중요했어요."),
    ("cp2", "cf1", "새벽공부", "2026-12-15T22:10", 510, "시험 일주일 전 계획표 공유해요", "첫 사흘은 전체를 빠르게 훑고, 다음 이틀은 틀린 문제만 봐요. 마지막 이틀은 새 문제를 풀지 않고 정리한 공책만 읽어요. 하루에 과목은 세 개를 넘기지 않아요."),
    ("cp3", "cf2", "냄비하나", "2026-12-16T09:05", 870, "묵은 김치 찜, 설탕 반 숟가락이 비결", "묵은 김치를 물에 한 번 헹군 뒤 들기름에 볶아 주세요. 물을 자작하게 붓고 설탕을 반 숟가락 넣어 약한 불에 30분 끓이면 돼요. 두부를 곁들이면 한 끼로 충분해요."),
    ("cp4", "cf2", "파송송", "2026-12-14T19:30", 640, "남은 밥으로 만드는 누룽지", "기름 없이 팬에 밥을 얇게 펴고 약한 불에 15분 구워요. 가장자리가 들리면 뒤집어서 5분 더 구우면 바삭해요. 식힌 뒤 밀폐 용기에 담으면 일주일은 먹을 수 있어요."),
    ("cp5", "cf3", "페달밟기", "2026-12-13T11:00", 410, "겨울 자전거 옷차림 정리", "얇은 옷을 여러 겹 입고 귀와 손을 꼭 가려 주세요. 출발할 때 조금 춥게 느껴지는 정도가 알맞아요. 길이 얼었거나 바람이 강하면 타지 않는 것이 좋아요."),
    ("cp6", "cf4", "주사위셋", "2026-12-15T20:15", 290, "네 명이 하기 좋은 게임 추천", "규칙 설명이 5분 안에 끝나는 게임을 먼저 고르세요. 처음 모인 사이라면 서로 힘을 합치는 협력 게임이 분위기를 풀어 줘요. 한 판은 40분 이내가 알맞아요."),
]


def _saved() -> list:
    return state("daum.saved", ["dm7"])


def _subscribed() -> list:
    return state("daum.presses", ["한빛일보"])


def _joined() -> list:
    return state("daum.cafes", ["cf1", "cf2"])


def _posts() -> list:
    return state("daum.cafe_posts", [
        {"id": i, "cafe_id": c, "cafe_name": by_id(list_cafes(), c, "cafe_id")["name"], "title": t, "author": a, "posted_at": d,
         "views": v, "text": x, "is_mine": False} for i, c, a, d, v, t, x in _CAFE_POSTS])


def _post_detail(row: dict) -> CafePostDetail:
    return {**row, "comment_count": len(comments("daum", row["id"], _COMMENTS))}


def search_news(query: str = "", topic: Optional[Literal["사회", "경제", "IT", "문화", "스포츠"]] = None,
                press: Optional[str] = None, sort: Literal["popular", "latest"] = "popular", limit: int = 5,
                subscribed_only: bool = False) -> list[NewsItem]:
    """Search today's news by Korean keyword, topic and outlet; "popular" gives the top news, subscribed_only the user's outlets."""
    rows = [r for r in _ROWS if matches(query, r["title"], r["text"]) and topic in (None, r["topic"]) and press in (None, r["press"])
            and (r["press"] in _subscribed() or not subscribed_only)]
    key = "views" if sort == "popular" else "published_at"
    return [pick(r, NewsItem) for r in sorted(rows, key=lambda r: r[key], reverse=True)][:limit]


def get_news(news_id: str) -> NewsDetail:
    """Get the full text of one news article with reader reactions and the comment count."""
    row, g = by_id(_ROWS, news_id, "news_id"), rng("daum-react", news_id)
    mine = state("daum.reactions", {}).get(news_id)
    counts = {"추천해요": g.randint(40, 300), "좋아요": g.randint(40, 300), "감동이에요": g.randint(0, 60), "슬퍼요": g.randint(0, 9), "화나요": g.randint(0, 9)}
    return {**row, "reactions": [{"name": n, "count": c + (n == mine)} for n, c in counts.items()], "my_reaction": mine,
            "comment_count": len(comments("daum", news_id, _COMMENTS)), "is_saved": news_id in _saved()}


@write
def like_news(news_id: str, reaction: Optional[_Reaction] = "추천해요") -> Receipt:
    """React to an article with one reaction; a new one replaces the old one and None removes it."""
    title, mine = by_id(_ROWS, news_id, "news_id")["title"], state("daum.reactions", {})
    if reaction is None and news_id not in mine:
        raise ValueError("no reaction to remove")
    mine[news_id] = reaction
    if reaction is None:
        del mine[news_id]
    return receipt("reaction", f"{title}: {reaction or '반응 취소'}", id=news_id)


@write
def save_news(news_id: str, saved: bool = True) -> Receipt:
    """Save an article, or remove it from the saved list with saved=False."""
    title = by_id(_ROWS, news_id, "news_id")["title"]
    toggle(_saved(), news_id, saved)
    return receipt("saved", f"{title} {'저장' if saved else '저장 해제'}", id=news_id)


def list_saved_news() -> list[NewsItem]:
    """List the user's saved articles, last saved first."""
    return [pick(by_id(_ROWS, i, "news_id"), NewsItem) for i in _saved()]


def list_presses(subscribed_only: bool = False) -> list[Press]:
    """List news outlets with today's article count and whether the user subscribes to them."""
    names = [r["press"] for r in _ROWS]
    return [{"name": n, "category": c, "article_count": names.count(n), "is_subscribed": n in _subscribed()}
            for n, c in _PRESSES if n in _subscribed() or not subscribed_only]


@write
def subscribe_press(press: str, subscribed: bool = True) -> Receipt:
    """Subscribe to a news outlet by name, or unsubscribe with subscribed=False."""
    if press not in dict(_PRESSES):
        raise ValueError(f"unknown press: {press}")
    toggle(_subscribed(), press, subscribed)
    return receipt("press", f"{press} {'구독' if subscribed else '구독 해제'}", id=press)


def list_trending_keywords(limit: int = 10) -> list[TrendingKeyword]:
    """List the search keywords trending now with the top headline for each."""
    return [{"rank": n, "keyword": k, "change": c, "top_headline": search_news(k)[0]["title"]}
            for n, (k, c) in enumerate(_TRENDS, 1)][:limit]


def list_keyword_alerts() -> list[KeywordAlert]:
    """List the user's news keyword alerts with how many of today's articles match."""
    found = [(k, search_news(k, sort="latest", limit=99)) for k in state("daum.alerts", ["방학"])]
    return [{"keyword": k, "news_count": len(r), "latest_headline": r[0]["title"] if r else None} for k, r in found]


@write
def set_keyword_alert(keyword: str, enabled: bool = True) -> Receipt:
    """Get a notification when news with a keyword appears, or stop it with enabled=False."""
    if not keyword.strip():
        raise ValueError("empty keyword")
    toggle(state("daum.alerts", ["방학"]), keyword.strip(), enabled)
    return receipt("alert", f"'{keyword.strip()}' 뉴스 알림 {'켜기' if enabled else '끄기'}", id=keyword.strip())


def list_comments(item_id: str, sort: Literal["latest", "popular"] = "latest") -> list[Comment]:
    """List comments on a news article or a cafe post."""
    if item_id not in {r["id"] for r in _ROWS}:
        by_id(_posts(), item_id, "item_id")
    rows = comments("daum", item_id, _COMMENTS)[::-1]
    return rows if sort == "latest" else sorted(rows, key=lambda c: -c["like_count"])


@write
def post_comment(item_id: str, text: str) -> Receipt:
    """Comment on a news article or on a post in a cafe the user has joined."""
    if item_id in {r["id"] for r in _ROWS}:
        title = by_id(_ROWS, item_id, "item_id")["title"]
    else:
        row = by_id(_posts(), item_id, "item_id")
        _check_member(row["cafe_id"])
        title = row["title"]
    return receipt("comment", f"{title}에 댓글: {text}", id=add_comment("daum", item_id, _COMMENTS, text))


@write
def delete_comment(comment_id: str) -> Receipt:
    """Delete one of the user's own comments on news or in a cafe."""
    return receipt("comment", f"댓글 삭제: {drop_comment('daum', comment_id)}", id=comment_id)


def list_cafes(query: str = "", joined_only: bool = False) -> list[Cafe]:
    """List 다음 카페 communities by name or subject, or only the ones the user has joined."""
    return [{"id": i, "name": n, "about": a, "member_count": m + (i in _joined()), "is_joined": i in _joined()}
            for i, n, a, m in _CAFES if matches(query, n, a) and (i in _joined() or not joined_only)]


@write
def join_cafe(cafe_id: str, joined: bool = True) -> Receipt:
    """Join a cafe, or leave it with joined=False."""
    name = by_id(list_cafes(), cafe_id, "cafe_id")["name"]
    toggle(_joined(), cafe_id, joined)
    return receipt("cafe", f"{name} 카페 {'가입' if joined else '탈퇴'}", id=cafe_id)


def _check_member(cafe_id: str) -> None:
    if not by_id(list_cafes(), cafe_id, "cafe_id")["is_joined"]:
        raise ValueError(f"join the cafe first: {cafe_id}")


def search_cafe_posts(query: str = "", cafe_id: Optional[str] = None, limit: int = 10) -> list[CafePost]:
    """Search cafe posts by keyword, newest first; without cafe_id it covers the cafes the user has joined."""
    if cafe_id is not None:
        by_id(list_cafes(), cafe_id, "cafe_id")
    ids = _joined() if cafe_id is None else [cafe_id]
    rows = [_post_detail(p) for p in _posts() if p["cafe_id"] in ids and matches(query, p["title"], p["text"])]
    return [pick(p, CafePost) for p in sorted(rows, key=lambda p: p["posted_at"], reverse=True)][:limit]


def get_cafe_post(post_id: str) -> CafePostDetail:
    """Get the full text of one cafe post."""
    return _post_detail(by_id(_posts(), post_id, "post_id"))


@write
def create_cafe_post(cafe_id: str, title: str, text: str) -> Receipt:
    """Write a post in a cafe the user has joined."""
    _check_member(cafe_id)
    if not title.strip() or not text.strip():
        raise ValueError("a post needs a title and text")
    pid, name = new_id("post"), by_id(list_cafes(), cafe_id, "cafe_id")["name"]
    _posts().append({"id": pid, "cafe_id": cafe_id, "cafe_name": name, "title": title, "author": USER["name"], "posted_at": NOW,
                     "views": 0, "text": text, "is_mine": True})
    state("daum.comments", {})[pid] = []  # a new post has no comments yet
    return receipt("post", f"{name} 카페에 글 등록: {title}", id=pid)


@write
def delete_cafe_post(post_id: str) -> Receipt:
    """Delete one of the user's own cafe posts."""
    row = by_id(_posts(), post_id, "post_id")
    if not row["is_mine"]:
        raise ValueError("only the user's own post can be deleted")
    _posts().remove(row)
    return receipt("post", f"{row['cafe_name']} 카페 글 삭제: {row['title']}", id=post_id)
