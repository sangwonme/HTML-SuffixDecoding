"""PressReader: newspaper and magazine issues, article search, downloads and saved collections (the titles are fictional)."""
from __future__ import annotations

from datetime import date as _date, timedelta
from typing import Literal, Optional, TypedDict

from ._core import NOW, TODAY, Receipt, receipt, state, write
from ._news import by_id, matches, pick, toggle


class Issue(TypedDict):
    id: str
    title: str
    kind: str            # "newspaper" | "magazine"
    language: str        # "ko" | "en"
    issue_date: str
    cover_image: str
    cover_headline: str
    pages: int


class IssueArticle(TypedDict):
    id: str
    page: int
    headline: str
    text: str


class IssueDetail(Issue):
    articles: list[IssueArticle]
    is_downloaded: bool


class Publication(TypedDict):
    id: str
    title: str
    kind: str
    language: str
    frequency: str
    about: str
    latest_issue_id: str
    is_followed: bool
    auto_download: bool


class Article(TypedDict):
    id: str
    headline: str
    publication: str
    issue_id: str
    issue_date: str
    page: int
    language: str
    first_sentence: str


class ArticleDetail(Article):
    text: str
    listen_url: str  # plays the article aloud in the app
    saved_in: Optional[str]


class SavedArticle(Article):
    collection: str


class Collection(TypedDict):
    name: str
    article_count: int


class Download(Issue):
    downloaded_at: str
    size_mb: int


_Kind = Literal["newspaper", "magazine"]
_Language = Literal["ko", "en"]

# id, title, kind, language, days between issues, pages, subject words for search, about
_TITLES = [
    ("hanbit", "한빛일보", "newspaper", "ko", 1, 32, "종합 일간지 daily news", "생활과 지역 소식을 전하는 종합 일간지"),
    ("saeachim", "새아침경제", "newspaper", "ko", 1, 28, "경제 일간지 daily economy business", "생활 경제를 쉽게 풀어 주는 경제 일간지"),
    ("courier", "The Morning Courier", "newspaper", "en", 1, 40, "영자 신문 daily news english", "A general daily with city and lifestyle news"),
    ("harbour", "Harbour Times", "newspaper", "en", 1, 24, "영자 신문 daily news english", "A compact daily from a harbour city"),
    ("science", "과학산책", "magazine", "ko", 7, 64, "과학 주간지 weekly science", "집에서도 해 볼 수 있는 과학 이야기"),
    ("kitchen", "Simple Kitchen", "magazine", "en", 7, 72, "요리 주간지 weekly food cooking", "Weeknight recipes with few ingredients"),
    ("trail", "길 위에서", "magazine", "ko", 14, 88, "여행 잡지 travel", "천천히 걷는 국내 여행 잡지"),
]
_ARTICLES = {
    "hanbit": [
        ("도심 공원 산책로, 밤에도 밝아진다", "도심 공원 산책로에 새 조명이 설치된다. 사람이 지나갈 때만 밝아지는 방식이라 전기 사용량은 기존의 절반 수준이다. 공사는 구간을 나누어 진행해 산책로를 완전히 막지 않는다. 주민들은 저녁 운동이 한결 편해질 것으로 기대했다. 공사는 내년 2월 마무리된다."),
        ("겨울철 실내 공기, 하루 세 번 환기하세요", "추운 날에도 실내 환기는 필요하다. 전문가들은 하루 세 번, 10분씩 창문을 열라고 권한다. 마주 보는 창을 함께 열면 공기가 더 빨리 바뀐다. 요리한 뒤에는 바로 환기하는 것이 좋다. 실내 습도는 40~60%를 유지하면 목과 피부가 덜 건조하다."),
        ("동네 도서관, 악기도 빌려준다", "동네 도서관이 우쿨렐레와 키보드를 빌려주기 시작했다. 회원증만 있으면 2주 동안 무료로 쓸 수 있다. 초보자를 위한 동영상 강의도 함께 제공한다. 개관 첫 주에 준비한 악기 30대가 모두 대여됐다. 도서관은 내년에 악기를 두 배로 늘릴 계획이다."),
        ("학교 앞 안전한 길, 학생이 직접 그렸다", "학생들이 학교 주변을 걸으며 안전 지도를 만들었다. 어두운 골목과 차가 많은 건널목을 표시하고 개선할 점을 적었다. 지도는 주민센터에 전달돼 건널목 두 곳에 신호등이 생겼다. 학생들은 계절마다 지도를 새로 고칠 예정이다. 이웃 학교도 같은 활동을 준비하고 있다."),
        ("버려진 우산의 변신", "고장 난 우산이 장바구니와 비옷으로 다시 태어난다. 주민 공방은 우산 천을 모아 튼튼한 가방을 만든다. 우산 하나로 작은 가방 두 개가 나온다. 수업은 매주 수요일 저녁에 열리고 재료비는 5천 원이다. 완성품 일부는 이웃에게 나눈다."),
        ("겨울 화분 관리, 물은 절반만", "겨울에는 화분에 주는 물을 줄여야 한다. 식물이 천천히 자라 물을 적게 쓰기 때문이다. 흙 속으로 손가락 한 마디를 넣어 말랐을 때만 물을 준다. 차가운 창가에서 조금 떨어진 곳이 좋다. 잎에 쌓인 먼지는 젖은 천으로 닦아 준다."),
    ],
    "saeachim": [
        ("작은 가게들의 공동 배송 실험", "작은 가게들이 물건을 함께 배송하는 실험을 시작했다. 가게마다 따로 부르던 차량을 한 대로 묶어 비용을 30%가량 줄였다. 배송 시간은 하루 두 번으로 정해져 있다. 급한 주문을 처리하기 어렵다는 점은 풀어야 할 문제다. 참여 가게는 석 달 동안 결과를 지켜본 뒤 계속할지 정한다."),
        ("장보기 전에 단위 가격부터 보세요", "같은 물건도 포장 크기에 따라 실제 가격이 다르다. 가격표에 작게 적힌 단위 가격을 보면 100g당 얼마인지 비교할 수 있다. 큰 포장이 언제나 싼 것은 아니다. 한 조사에서는 다섯 제품 중 하나가 작은 포장일 때 더 저렴했다. 살 물건을 미리 적어 가면 충동구매도 줄일 수 있다."),
        ("첫 용돈 기록장, 세 칸이면 충분", "용돈 관리는 간단한 기록에서 시작한다. 전문가들은 쓴 돈, 남은 돈, 사고 싶은 것 세 칸만 적으라고 권한다. 일주일에 한 번 기록을 돌아보면 불필요한 지출이 보인다. 사고 싶은 물건은 사흘 뒤에 다시 생각해 본다. 한 달을 채우면 저축할 금액을 정하기 쉬워진다."),
        ("빈 가게를 나눠 쓰는 사람들", "빈 가게 하나를 요일별로 나눠 쓰는 방식이 퍼지고 있다. 월요일에는 빵집, 화요일에는 꽃집이 문을 여는 식이다. 임대료를 나누니 처음 장사하는 사람의 부담이 작다. 손님은 매일 다른 가게를 만나는 재미가 있다. 다만 물건을 보관할 공간이 부족한 것이 숙제다."),
        ("안 쓰는 구독, 한 달에 한 번 점검하자", "매달 나가는 구독료를 모르는 사람이 많다. 카드 명세서에서 같은 날 반복되는 금액을 찾으면 쉽게 확인할 수 있다. 석 달 동안 쓰지 않았다면 해지하는 편이 낫다. 필요할 때 다시 가입해도 대부분 기록은 남아 있다. 점검일을 달력에 적어 두면 잊지 않는다."),
        ("고쳐 쓰는 전자제품, 수리점이 북적", "새로 사는 대신 고쳐 쓰는 사람이 늘면서 수리점이 바빠졌다. 가장 많이 맡기는 물건은 선풍기와 이어폰이다. 수리비가 새 제품 값의 절반을 넘으면 교체를 권하기도 한다. 부품을 구하기 어려운 제품은 여전히 많다. 업계는 부품을 오래 보관하는 제도가 필요하다고 말한다."),
    ],
    "courier": [
        ("Library opens seed exchange for home gardeners", "A city library has opened a seed exchange where visitors can take and leave seeds for free. Each packet carries a short note on when to plant and how much to water. Staff say herbs and tomatoes are the most popular. The library will run monthly workshops for beginners. Organisers hope the project brings neighbours together."),
        ("Why slow mornings can make a better day", "Waking up just 15 minutes earlier can make mornings calmer, say sleep experts. They suggest preparing clothes and bags the night before. Daylight and a glass of water help the body wake up. Checking messages can wait until after breakfast. The key is to keep the same routine at weekends."),
        ("Bus drivers learn to say hello in ten languages", "Bus drivers have been learning to greet passengers in ten languages. The idea came from a driver who wanted visitors to feel welcome. Short cards beside the wheel show how to say hello and thank you. Passengers have started teaching drivers new phrases. The company plans to share the cards with other cities."),
        ("The school that grows its own lunch", "Pupils at a primary school now grow part of their own lunch. Carrots, beans and salad leaves come from beds built by parents. Classes take turns to water the plants and record the weather. Teachers say children try more vegetables when they have grown them. Leftovers go to the compost bin behind the gym."),
        ("Night-time street cleaners get quieter machines", "Street cleaners have switched to electric machines that are far quieter than the old ones. Residents had complained about being woken before dawn. The new models also use less water. Each one runs for six hours on a single charge. The whole fleet will be replaced within two years."),
        ("How to pack a lighter bag", "A lighter bag starts with laying everything out before you pack. Put back anything you are taking just in case. Choose clothes that work together in at least two outfits. Keep liquids small and shoes to two pairs. Weigh the bag at home so there are no surprises at the station."),
    ],
    "harbour": [
        ("Ferry crews test quieter engines", "Ferry crews are testing quieter engines on a busy harbour route. Early measurements suggest that noise under water has fallen by a third. Scientists hope this will help dolphins and other animals that rely on sound. Passengers have noticed less vibration too. The trial will last six months before a decision is made."),
        ("Old tram depot to become a covered market", "An unused tram depot is to become a covered market with space for 60 stalls. The original roof and brick walls will be kept. Rents will be lower for first-time traders during the first year. Some residents are worried about traffic, so organisers plan a bike park instead of a car park. The market should open next autumn."),
        ("Volunteers count starfish at low tide", "More than a hundred volunteers spent a morning counting starfish on the shore. The yearly survey shows how healthy the rock pools are. This year's total was slightly higher than last year's. Each group covered a ten-metre square and took photos. Results will be shared with local schools."),
        ("Lighthouse opens its doors to overnight guests", "A restored lighthouse is welcoming its first overnight guests. Visitors climb 142 steps to a small room with a view of the bay. The lamp is now automatic, but the old logbooks are on display. Money from bookings pays for repairs. Stays are limited to two nights so more people can visit."),
        ("Fish market starts a cooking hour", "The fish market now gives a free cooking lesson every Saturday. Traders show how to choose, clean and cook whatever is in season. The first session sold out in a day. Recipes use no more than six ingredients. Organisers want shoppers to try species they have never bought before."),
        ("Swimmers enjoy the cold, with care", "Cold-water swimming groups are growing along the coast. Regulars say the short dips lift their mood. Safety teams advise beginners to enter slowly and stay near the shore. Swimmers should never go alone and should warm up gradually afterwards. People with heart conditions should ask a doctor first."),
    ],
    "science": [
        ("별 보기 좋은 계절, 준비물은 간단하다", "겨울은 공기가 맑아 별을 보기 좋은 계절이다. 처음이라면 망원경보다 쌍안경이 쓰기 쉽다. 불빛이 적은 곳에서 20분쯤 눈을 어둠에 적응시키면 더 많은 별이 보인다. 별자리 앱은 화면을 붉은색으로 바꾸어 쓰는 것이 좋다. 따뜻한 음료와 두꺼운 양말도 꼭 챙기자."),
        ("얼음은 왜 물에 뜰까", "대부분의 물질은 얼면 부피가 줄지만 물은 반대로 늘어난다. 물 분자가 육각형 구조로 늘어서며 빈틈이 생기기 때문이다. 그래서 같은 무게라도 얼음이 더 크고 가볍게 뜬다. 호수가 위에서부터 얼어 물고기가 겨울을 날 수 있는 것도 이 덕분이다. 컵에 물을 가득 채워 얼려 보면 직접 확인할 수 있다."),
        ("종이비행기로 배우는 날개의 원리", "종이비행기는 날개 모양에 따라 나는 방식이 달라진다. 날개가 넓으면 천천히 오래 날고, 좁으면 빠르게 멀리 간다. 앞쪽에 클립을 끼우면 무게 중심이 앞으로 옮겨져 덜 흔들린다. 한 번에 하나만 바꾸며 다섯 번씩 날려 보자. 평균을 내면 어떤 변화가 효과 있는지 알 수 있다."),
        ("식물도 시간을 안다", "많은 식물은 밤낮의 길이를 느끼고 꽃 피울 때를 정한다. 잎에 있는 단백질이 빛을 받는 시간을 재기 때문이다. 가로등 가까이에 있는 나무는 단풍이 늦게 들기도 한다. 집에서는 콩나물을 밝은 곳과 어두운 곳에 나누어 키워 비교할 수 있다. 일주일이면 색과 길이가 뚜렷하게 달라진다."),
    ],
    "kitchen": [
        ("One pot, three dinners", "A single pot of beans can become three different dinners. On the first night, serve them with rice and greens. Add stock and vegetables the next day to make soup. Whatever is left can be mashed, spiced and folded into flatbreads. Cooked beans keep for four days in the fridge and freeze well."),
        ("Bread with no kneading", "Good bread needs time more than effort. Mix flour, water, salt and a pinch of yeast, then leave the dough overnight. The long rest builds structure, so there is no need to knead. Bake it in a covered pot for 30 minutes and uncovered for 15 more. Let the loaf cool for an hour before slicing."),
        ("The five-minute sauce to know by heart", "One simple sauce can rescue almost any dinner. Stir together yoghurt, lemon juice, garlic, salt and olive oil. Spoon it over roast vegetables, eggs or grilled fish. Swap the lemon for lime and add chilli to change the mood. It keeps for three days in a sealed jar."),
        ("Cooking rice without a rice cooker", "Perfect rice needs only a pan with a tight lid. Rinse the grains until the water runs clear, then add one and a quarter cups of water for each cup of rice. Bring it to a boil, cover and cook on the lowest heat for 12 minutes. Turn off the heat and wait ten minutes more. Do not lift the lid before then."),
    ],
    "trail": [
        ("기차로 떠나는 하루 여행", "기차 여행은 운전 부담이 없어 하루 일정으로 알맞다. 오전에 출발해 시장에서 점심을 먹고 강변을 걷는 코스가 인기다. 역에서 자전거를 빌리면 더 넓게 둘러볼 수 있다. 주말 표는 일찍 매진되니 미리 예약하는 편이 좋다. 돌아오는 열차는 여유 있게 고르자."),
        ("눈 내린 숲길, 천천히 걷는 법", "눈 덮인 숲길은 평소보다 시간이 1.5배 걸린다. 해가 짧으니 오후 3시 전에는 내려오는 일정이 안전하다. 등산화에 덧신는 아이젠과 여벌 장갑을 챙긴다. 땀이 식으면 금방 추워지므로 얇은 옷을 겹쳐 입는다. 출발 전에 가족에게 경로를 알려 두자."),
        ("작은 항구의 아침 시장", "작은 항구의 아침 시장은 해가 뜨기 전에 시작된다. 갓 들어온 생선과 따끈한 어묵 국물이 손님을 맞는다. 상인에게 조리법을 물으면 친절하게 알려 준다. 현금과 장바구니를 챙기면 편하다. 시장 구경 뒤에는 방파제를 따라 30분쯤 걸어 보자."),
        ("한옥에서 보내는 조용한 하룻밤", "한옥 숙소에서는 저녁이 일찍 찾아온다. 온돌방에 앉아 차를 마시면 바람 소리가 또렷하게 들린다. 방음이 약하므로 밤에는 목소리를 낮춰야 한다. 아침에는 마당을 쓸고 주인이 차린 죽을 맛볼 수 있다. 겨울에는 두꺼운 양말이 꼭 필요하다."),
    ],
}


def _title(publication_id: str) -> tuple:
    row = next((p for p in _TITLES if p[0] == publication_id), None)
    if row is None:
        raise ValueError(f"unknown publication_id: {publication_id}")
    return row


def _issue(pub: tuple, date: str) -> IssueDetail:
    """The newest issue of a title on or before a date."""
    key, title, kind, language, every, pages, _, _ = pub
    day = _date.fromisoformat(date)
    day -= timedelta(days=day.toordinal() % every)
    pool, n, iid = _ARTICLES[key], day.toordinal() // every, f"{key}-{day}"
    chosen = [pool[(n + k) % len(pool)] for k in (0, 2, 3)]  # ponytail: stories repeat after 4-6 issues; add articles if users notice
    return {"id": iid, "title": title, "kind": kind, "language": language, "issue_date": str(day),
            "cover_image": f"/img/covers/{iid}.jpg", "cover_headline": chosen[0][0], "pages": pages,
            "articles": [{"id": f"{iid}-p{p}", "page": p, "headline": h, "text": t} for p, (h, t) in zip((1, 4, 9), chosen)],
            "is_downloaded": iid in {d["issue_id"] for d in _downloads()}}


def _article(article_id: str) -> tuple[Article, str]:
    """An article without and with its text."""
    issue = get_issue(article_id.rpartition("-p")[0])
    a = by_id(issue["articles"], article_id, "article_id")
    return {"id": article_id, "headline": a["headline"], "publication": issue["title"], "issue_id": issue["id"], "page": a["page"],
            "issue_date": issue["issue_date"], "language": issue["language"], "first_sentence": a["text"].split(". ")[0].rstrip(".") + "."}, a["text"]


def _followed() -> list:
    return state("pressreader.followed", ["hanbit", "science"])


def _downloads() -> list:
    return state("pressreader.downloads", [{"issue_id": "trail-2026-12-06", "downloaded_at": "2026-12-12T20:10"}])


def _saved() -> list:
    return state("pressreader.saved", [{"id": "kitchen-2026-12-13-p1", "collection": "Recipes"}])


def _collections() -> list:
    return state("pressreader.collections", ["Read later", "Recipes"])


def search_issues(query: str = "", date: str = TODAY, kind: Optional[_Kind] = None, language: Optional[_Language] = None,
                  followed_only: bool = False) -> list[Issue]:
    """Search newspaper and magazine issues available on a date by title or subject, kind and language."""
    if _date.fromisoformat(date) > _date.fromisoformat(TODAY):
        return []
    return [pick(_issue(p, date), Issue) for p in _TITLES
            if matches(query, p[1], p[6]) and kind in (None, p[2]) and language in (None, p[3])
            and (p[0] in _followed() or not followed_only)]


def get_issue(issue_id: str) -> IssueDetail:
    """Open one issue to read its articles."""
    key, _, day = issue_id.partition("-")
    pub = next((p for p in _TITLES if p[0] == key), None)
    try:
        issue = _issue(pub, day) if pub and day <= TODAY else None
    except ValueError:
        issue = None
    if issue is None or issue["id"] != issue_id:
        raise ValueError(f"unknown issue_id: {issue_id}")
    return issue


def search_publications(query: str = "", kind: Optional[_Kind] = None, language: Optional[_Language] = None,
                        followed_only: bool = False) -> list[Publication]:
    """Search newspaper and magazine titles by name or subject, or list the ones the user follows."""
    auto, every = state("pressreader.auto", []), {1: "daily", 7: "weekly", 14: "every two weeks"}
    return [{"id": i, "title": t, "kind": k, "language": lang, "frequency": every[e], "about": about,
             "latest_issue_id": _issue(_title(i), TODAY)["id"], "is_followed": i in _followed(), "auto_download": i in auto}
            for i, t, k, lang, e, _, words, about in _TITLES
            if matches(query, t, words, about) and kind in (None, k) and language in (None, lang) and (i in _followed() or not followed_only)]


@write
def follow_publication(publication_id: str, followed: bool = True) -> Receipt:
    """Follow a newspaper or magazine, or unfollow it with followed=False."""
    title = _title(publication_id)[1]
    toggle(_followed(), publication_id, followed)
    return receipt("publication", f"{'Following' if followed else 'Unfollowed'} {title}", id=publication_id)


@write
def set_auto_download(publication_id: str, enabled: bool = True) -> Receipt:
    """Download every new issue of a title automatically, or stop with enabled=False."""
    title = _title(publication_id)[1]
    toggle(state("pressreader.auto", []), publication_id, enabled)
    return receipt("auto_download", f"Automatic download {'on' if enabled else 'off'}: {title}", id=publication_id)


def list_past_issues(publication_id: str, limit: int = 5) -> list[Issue]:
    """List the latest and earlier issues of one title, newest first."""
    pub, today = _title(publication_id), _date.fromisoformat(TODAY)
    return [pick(_issue(pub, str(today - timedelta(days=pub[4] * n))), Issue) for n in range(min(limit, 12))]


def search_articles(query: str = "", date: str = TODAY, language: Optional[_Language] = None,
                    kind: Optional[_Kind] = None, limit: int = 10) -> list[Article]:
    """Search articles by keyword across all issues available on a date."""
    return [_article(a["id"])[0] for i in search_issues(date=date, language=language, kind=kind)
            for a in get_issue(i["id"])["articles"] if matches(query, a["headline"], a["text"])][:limit]


def get_article(article_id: str) -> ArticleDetail:
    """Get the full text of one article with a link to listen to it."""
    article, text = _article(article_id)
    return {**article, "text": text, "listen_url": f"pressreader://listen/{article_id}",
            "saved_in": next((s["collection"] for s in _saved() if s["id"] == article_id), None)}


def list_downloads() -> list[Download]:
    """List issues downloaded for offline reading, newest first."""
    return [{**pick(get_issue(d["issue_id"]), Issue), "downloaded_at": d["downloaded_at"],
             "size_mb": get_issue(d["issue_id"])["pages"] * 2} for d in _downloads()]


@write
def add_download(issue_id: str) -> Receipt:
    """Download an issue to read offline."""
    issue = get_issue(issue_id)
    if issue["is_downloaded"]:
        raise ValueError(f"already downloaded: {issue_id}")
    _downloads().insert(0, {"issue_id": issue_id, "downloaded_at": NOW})
    return receipt("download", f"Downloaded {issue['title']} {issue['issue_date']} ({issue['pages'] * 2} MB)", id=issue_id)


@write
def remove_download(issue_id: str) -> Receipt:
    """Delete a downloaded issue from the device."""
    row = next((d for d in _downloads() if d["issue_id"] == issue_id), None)
    if row is None:
        raise ValueError(f"not downloaded: {issue_id}")
    _downloads().remove(row)
    return receipt("download", f"Removed download: {get_issue(issue_id)['title']} {issue_id[-10:]}", id=issue_id)


@write
def save_article(article_id: str, collection: str = "Read later") -> Receipt:
    """Save an article to a collection; saving it again moves it."""
    headline = _article(article_id)[0]["headline"]
    if collection not in _collections():
        raise ValueError(f"unknown collection: {collection}")
    _saved()[:] = [{"id": article_id, "collection": collection}] + [s for s in _saved() if s["id"] != article_id]
    return receipt("saved", f"Saved to {collection}: {headline}", id=article_id)


@write
def unsave_article(article_id: str) -> Receipt:
    """Remove an article from the user's collections."""
    _saved().remove(by_id(_saved(), article_id, "saved article_id"))
    return receipt("saved", f"Removed from saved: {_article(article_id)[0]['headline']}", id=article_id)


def list_saved_articles(collection: Optional[str] = None) -> list[SavedArticle]:
    """List saved articles, last saved first, optionally from one collection."""
    return [{**_article(s["id"])[0], "collection": s["collection"]} for s in _saved() if collection in (None, s["collection"])]


def list_collections() -> list[Collection]:
    """List the user's collections with the number of saved articles."""
    return [{"name": c, "article_count": sum(s["collection"] == c for s in _saved())} for c in _collections()]


@write
def create_collection(name: str) -> Receipt:
    """Create a collection for saved articles."""
    if not name.strip() or name in _collections():
        raise ValueError(f"empty or existing collection name: {name}")
    _collections().append(name)
    return receipt("collection", f"Created collection {name}", id=name)


@write
def delete_collection(name: str) -> Receipt:
    """Delete a collection; its articles move to Read later."""
    if name == "Read later" or name not in _collections():
        raise ValueError(f"cannot delete collection: {name}")
    _collections().remove(name)
    for s in _saved():
        if s["collection"] == name:
            s["collection"] = "Read later"
    return receipt("collection", f"Deleted collection {name}", id=name)
