"""Google: web, images, videos, news, dictionary, shopping, finance, travel, saved pages, alerts and search history."""
from __future__ import annotations

import re
from datetime import datetime as _datetime, timedelta as _timedelta
from typing import Literal, Optional, TypedDict
from urllib.parse import quote as _quote

from ._core import TODAY, Receipt, new_id, receipt, rng, state, write
from ._productivity import check_dates as _check_dates, find as _find, match as _match, utc_offset as _utc_offset


class YearValue(TypedDict):
    year: int
    value: float


class Fact(TypedDict):
    subject: str
    attribute: str
    value: float
    unit: str
    year: int
    history: list[YearValue]  # oldest first, up to the returned year
    source_name: str
    source_url: str


class WebResult(TypedDict):
    title: str
    url: str
    source_name: str
    snippet: str
    published_date: str


class Image(TypedDict):
    title: str
    image_url: str
    source_name: str
    source_url: str
    width: int
    height: int


class Video(TypedDict):
    title: str
    channel: str
    duration_minutes: int
    views: int
    published_date: str
    url: str
    image_url: str


class News(TypedDict):
    title: str
    topic: str
    source_name: str
    published_date: str
    summary: str
    url: str


class Definition(TypedDict):
    word: str
    pronunciation: str
    part_of_speech: str
    meaning: str
    korean: str
    example: str
    synonyms: list[str]


class Product(TypedDict):
    name: str
    store: str
    price: int
    shipping_fee: int
    rating: float
    review_count: int
    image_url: str
    url: str


class DayPrice(TypedDict):
    date: str
    price: float


class StockQuote(TypedDict):
    symbol: str
    name: str
    price: float
    currency: str  # "KRW", "USD" or "points"
    change: float
    change_percent: float
    as_of: str
    history: list[DayPrice]  # last closing prices, oldest first


class Flight(TypedDict):
    id: str
    airline: str
    origin: str
    destination: str
    departure_date: str
    departure_time: str
    arrival_date: str  # local date and time at the destination
    arrival_time: str
    duration_minutes: int
    stops: int
    price: int


class Hotel(TypedDict):
    name: str
    city: str
    rating: float
    review_count: int
    price_per_night: int
    total_price: int
    nights: int
    free_cancellation: bool
    image_url: str


class Trend(TypedDict):
    rank: int
    query: str
    searches: int
    category: str


class Suggestion(TypedDict):
    query: str


class HistoryItem(TypedDict):
    id: str
    query: str
    searched_at: str


class SavedPage(TypedDict):
    id: str
    title: str
    url: str
    collection: str
    saved_date: str


class Alert(TypedDict):
    id: str
    query: str
    frequency: Literal["as_it_happens", "daily", "weekly"]
    created_date: str


# Dummy, rounded values. (subject, Korean name, population per year 2022-2026, area km2, source name, source url)
_PLACES = [
    ("Seoul", "서울", [9428000, 9386000, 9332000, 9299000, 9270000], 605.2, "Seoul Open Data Plaza", "https://data.seoul.go.kr"),
    ("Busan", "부산", [3318000, 3293000, 3267000, 3242000, 3217000], 771.3, "KOSIS", "https://kosis.kr"),
    ("Incheon", "인천", [2967000, 2998000, 3021000, 3051000, 3075000], 1069.4, "KOSIS", "https://kosis.kr"),
    ("Daegu", "대구", [2364000, 2375000, 2364000, 2355000, 2346000], 1499.5, "KOSIS", "https://kosis.kr"),
    ("Daejeon", "대전", [1446000, 1442000, 1439000, 1440000, 1441000], 539.8, "KOSIS", "https://kosis.kr"),
    ("Jeju", "제주", [678000, 675000, 670000, 666000, 662000], 1850.3, "KOSIS", "https://kosis.kr"),
    ("South Korea", "한국", [51439000, 51325000, 51217000, 51110000, 51000000], 100449.0, "KOSIS", "https://kosis.kr"),
    ("Tokyo", "도쿄", [14040000, 14090000, 14180000, 14200000, 14220000], 2194.0, "Tokyo Metropolitan Government", "https://www.metro.tokyo.lg.jp"),
]
_YEARS = range(2022, 2027)
# (subject, other names, attribute, other words, value, unit)
_MEASURES = [("Mount Everest", "everest,에베레스트", "Height", "tall,high,높이", 8849, "m"), ("Hallasan", "한라산", "Height", "tall,high,높이", 1947, "m"),
             ("Namsan", "남산", "Height", "tall,high,높이", 270, "m"), ("Lotte World Tower", "롯데월드타워,롯데타워", "Height", "tall,high,높이", 555, "m"),
             ("Han River", "한강", "Length", "long,길이", 494, "km"), ("Nile", "나일강", "Length", "long,길이", 6650, "km"),
             ("Moon", "달", "Distance from Earth", "far,거리", 384400, "km"), ("Sun", "태양", "Distance from Earth", "far,거리", 149600000, "km"),
             ("Light", "빛", "Speed", "fast,속도,속력", 299792458, "m/s"), ("Sound", "소리", "Speed in air", "fast,속도,속력", 343, "m/s")]
_SITES = [("Wikipedia", "https://en.wikipedia.org/w/index.php?search=", "{q} - overview", "Background, key terms and references about {q}."),
          ("YouTube", "https://www.youtube.com/results?search_query=", "{q} explained in 5 minutes", "A short video introduction to {q}."),
          ("Reddit", "https://www.reddit.com/search/?q=", "Questions about {q}", "People share tips and answer common questions about {q}."),
          ("Naver Blog", "https://search.naver.com/search.naver?query=", "{q} 정리", "{q}에 대해 알아두면 좋은 내용을 정리했습니다."),
          ("Example Guide", "https://guide.example/search?q=", "A beginner's guide to {q}", "What to know first, with a checklist and useful links on {q}.")]
_NEWS = [  # title, topic, date, summary
    ("City libraries extend evening hours during winter", "Local", "2026-12-16", "Twelve libraries stay open until 22:00 on weekdays until the end of February."),
    ("More schools teach students to check AI answers", "Technology", "2026-12-16", "Teachers ask students to compare an AI answer with two other sources."),
    ("Cold weekend expected in central areas", "Weather", "2026-12-15", "Morning temperatures may fall below -5°C, with light snow in some areas."),
    ("New study looks at sleep and learning in teenagers", "Science", "2026-12-15", "Researchers compared test results after short and long nights of sleep."),
    ("Small shops report steady holiday sales", "Business", "2026-12-14", "Owners say gifts under 30,000 won are the most popular."),
    ("Electric bus routes grow to 40 in the capital area", "Local", "2026-12-13", "Riders can see the battery buses in their transit apps."),
    ("Amateur basketball league opens registration", "Sports", "2026-12-12", "Teams of five to ten players can sign up until January 10."),
    ("Telescope team shares new images of a distant galaxy", "Science", "2026-12-11", "The images show areas where new stars form."),
    ("Phone makers promise seven years of updates", "Technology", "2026-12-10", "Longer support may reduce electronic waste."),
    ("Museum opens a free exhibition on old maps", "Culture", "2026-12-09", "Visitors can see 60 maps until the end of March."),
]
_WORDS = {  # word: pronunciation, part of speech, meaning, Korean, example, synonyms
    "hypothesis": ("/haɪˈpɒθəsɪs/", "noun", "an idea that explains something and can be tested", "가설", "The data support our hypothesis.", "theory, assumption"),
    "evidence": ("/ˈevɪdəns/", "noun", "facts that show whether something is true", "증거", "There is strong evidence for this result.", "proof, data"),
    "consolidate": ("/kənˈsɒlɪdeɪt/", "verb", "to make something stronger or join things into one", "굳히다, 통합하다", "Sleep helps the brain consolidate memories.", "strengthen, combine"),
    "ubiquitous": ("/juːˈbɪkwɪtəs/", "adjective", "found everywhere", "어디에나 있는", "Smartphones are ubiquitous today.", "everywhere, common"),
    "resilient": ("/rɪˈzɪliənt/", "adjective", "able to recover quickly after difficulty", "회복력 있는", "Children are often resilient.", "strong, tough"),
    "ambiguous": ("/æmˈbɪɡjuəs/", "adjective", "having more than one possible meaning", "애매모호한", "The question was ambiguous.", "unclear, vague"),
    "mitigate": ("/ˈmɪtɪɡeɪt/", "verb", "to make something less harmful", "완화하다", "Trees mitigate summer heat.", "reduce, ease"),
    "diligent": ("/ˈdɪlɪdʒənt/", "adjective", "working carefully and steadily", "근면한", "She is a diligent student.", "hard-working, careful"),
    "serendipity": ("/ˌserənˈdɪpəti/", "noun", "finding good things by chance", "뜻밖의 행운", "They met by pure serendipity.", "luck, chance"),
    "procrastinate": ("/prəˈkræstɪneɪt/", "verb", "to delay something you should do", "미루다", "I procrastinate before exams.", "delay, put off"),
    "empathy": ("/ˈempəθi/", "noun", "understanding how another person feels", "공감", "Good doctors show empathy.", "understanding, compassion"),
    "inevitable": ("/ɪnˈevɪtəbl/", "adjective", "certain to happen", "피할 수 없는", "Change is inevitable.", "unavoidable, certain"),
    "photosynthesis": ("/ˌfəʊtəʊˈsɪnθəsɪs/", "noun", "the way plants use light to make food", "광합성", "Photosynthesis needs light and water.", ""),
    "algorithm": ("/ˈælɡərɪðəm/", "noun", "a set of steps for solving a problem", "알고리즘", "The algorithm sorts the numbers.", "procedure, method"),
    "sustainable": ("/səˈsteɪnəbl/", "adjective", "able to continue without harming the environment", "지속 가능한", "We need sustainable energy.", "lasting, green"),
    "concise": ("/kənˈsaɪs/", "adjective", "short and clear", "간결한", "Write a concise summary.", "brief, short"),
    "persuade": ("/pəˈsweɪd/", "verb", "to make someone agree to do something", "설득하다", "He persuaded us to join.", "convince, urge"),
    "reliable": ("/rɪˈlaɪəbl/", "adjective", "able to be trusted", "믿을 수 있는", "Use a reliable source.", "dependable, trustworthy"),
    "abundant": ("/əˈbʌndənt/", "adjective", "existing in large amounts", "풍부한", "Water is abundant here.", "plentiful, rich"),
    "perspective": ("/pəˈspektɪv/", "noun", "a way of thinking about something", "관점", "Try to see my perspective.", "viewpoint, angle"),
}
_PRICES = [("laptop notebook 노트북 컴퓨터", 690000, 1900000), ("phone 휴대폰 스마트폰 tablet 태블릿", 350000, 1400000), ("monitor 모니터 tv chair 의자 desk 책상", 120000, 450000),
           ("headphone earbuds earphone 이어폰 헤드폰 speaker 스피커 keyboard 키보드", 29000, 320000), ("shoes sneakers 신발 운동화 jacket 자켓 coat 코트 패딩", 49000, 220000),
           ("book 책 pen 펜 sock 양말 mug 머그", 5000, 25000), ("gift 선물 backpack bag 가방 basketball 농구공 watch 시계", 19000, 120000)]
_STOCKS = {"KOSPI": ("KOSPI", 2735.0, "points"), "NASDAQ": ("NASDAQ Composite", 21480.0, "points"), "005930": ("Samsung Electronics", 71800, "KRW"),
           "035420": ("NAVER", 214500, "KRW"), "035720": ("Kakao", 52300, "KRW"), "005380": ("Hyundai Motor", 241000, "KRW"),
           "AAPL": ("Apple", 238.4, "USD"), "MSFT": ("Microsoft", 452.1, "USD"), "GOOGL": ("Alphabet (Google)", 191.6, "USD")}  # dummy prices
_STOCK_NAMES = {"삼성전자": "005930", "samsung": "005930", "네이버": "035420", "카카오": "035720", "현대차": "005380", "hyundai": "005380", "애플": "AAPL",
                "마이크로소프트": "MSFT", "구글": "GOOGL", "google": "GOOGL", "코스피": "KOSPI", "나스닥": "NASDAQ"}
_ROUTES = {"Jeju": (70, 55000), "Busan": (60, 60000), "Tokyo": (140, 190000), "Osaka": (110, 170000), "Fukuoka": (85, 140000), "Taipei": (155, 210000),
           "Hong Kong": (230, 230000), "Bangkok": (350, 320000), "Danang": (290, 260000), "Singapore": (380, 380000), "Sydney": (610, 780000),
           "Los Angeles": (660, 890000), "New York": (850, 1150000), "London": (840, 1050000), "Paris": (850, 1080000)}  # from Seoul: minutes, won
_TRENDS = {"South Korea": [("크리스마스 선물 추천", "쇼핑"), ("첫눈", "날씨"), ("겨울방학 일정", "교육"), ("연말정산", "생활"), ("스케이트장", "여가"), ("붕어빵 가게", "음식"), ("독감 예방접종", "건강")],
           "United States": [("holiday cookies", "Food"), ("snow forecast", "Weather"), ("gift ideas", "Shopping"), ("winter break", "Education"), ("flight delays", "Travel"), ("flu shot", "Health")],
           "Japan": [("初詣", "Travel"), ("クリスマスケーキ", "Food"), ("年賀状", "Life"), ("雪 予報", "Weather"), ("福袋", "Shopping")]}


def _slug(text: str) -> str:
    return _quote(re.sub(r"\s+", "-", text.strip().lower()), safe="-")


def _image(kind: str, text: str, n: int) -> str:
    return f"/img/google_search/{kind}/{_slug(text)}-{n}.jpg"


def _need(query: str) -> str:
    if not query.strip():
        raise ValueError("query is empty")
    return query.strip()


def _day(*key, year: int = 2026) -> str:
    r = rng("day", *key)
    return f"{year}-{r.randint(1, 11):02d}-{r.randint(1, 28):02d}"


def search_facts(query: str) -> list[Fact]:
    """Search verified figures with a source: population (2022-2026) or area of Korean cities, South Korea and Tokyo, and heights, lengths, distances and speeds."""
    q = query.lower()
    years = [int(y) for y in re.findall(r"\b(?:19|20)\d\d", q)]
    year = years[0] if years else _YEARS[-1]
    both = not re.search("population|인구|area|size|면적", q)
    out = []
    for name, korean, people, area, source, url in _PLACES:
        if (name.lower() not in q and korean not in q) or year not in _YEARS:
            continue
        common = {"subject": name, "year": year, "source_name": source, "source_url": url}
        history = [{"year": y, "value": v} for y, v in zip(_YEARS, people) if y <= year]
        if both or re.search("population|인구", q):
            out.append({**common, "attribute": "Population", "value": history[-1]["value"], "unit": "people", "history": history})
        if both or re.search("area|size|면적", q):
            out.append({**common, "attribute": "Area", "value": area, "unit": "km2", "history": [{"year": year, "value": area}]})
    for name, others, attribute, words, value, unit in _MEASURES:
        named = re.search(rf"\b{name.lower()}\b", q) or any(o in q for o in others.split(","))
        if named and any(w in q for w in [attribute.split()[0].lower(), *words.split(",")]):
            out.append({"subject": name, "attribute": attribute, "value": value, "unit": unit, "year": _YEARS[-1],
                        "history": [{"year": _YEARS[-1], "value": value}], "source_name": "Wikipedia",
                        "source_url": f"https://en.wikipedia.org/wiki/{name.replace(' ', '_')}"})
    return out


def search_web(query: str, max_results: int = 5) -> list[WebResult]:
    """Search web pages for any topic, best match first."""
    _need(query)
    rows = [{"title": f"{f['subject']} {f['attribute'].lower()} {f['year']}", "url": f["source_url"], "source_name": f["source_name"],
             "snippet": f"{f['attribute']} of {f['subject']} in {f['year']}: {f['value']:,} {f['unit']}.",
             "published_date": min(f"{f['year']}-12-01", TODAY)} for f in search_facts(query)]
    sites = rng("web", query).sample(_SITES, len(_SITES))
    rows += [{"title": t.format(q=query), "url": url + _quote(query), "source_name": s, "snippet": text.format(q=query),
              "published_date": f"2026-{rng(query, s).randint(1, 11):02d}-{rng(s, query).randint(1, 28):02d}"}
             for s, url, t, text in sites]
    return rows[:max(max_results, 0)]


def search_images(query: str, orientation: Literal["any", "landscape", "portrait", "square"] = "any", limit: int = 6) -> list[Image]:
    """Search images for any topic, optionally in one orientation."""
    _need(query)
    sizes = {"landscape": (1600, 900), "portrait": (900, 1350), "square": (1200, 1200)}
    out = []
    for n in range(1, min(max(limit, 0), 12) + 1):
        kind = orientation if orientation != "any" else list(sizes)[n % 3]
        site = ["Wikimedia Commons", "Example Photos", "Photo Library"][n % 3]
        out.append({"title": f"{query} {n}", "image_url": _image("images", query, n), "source_name": site,
                    "source_url": f"https://photos.example/{_slug(query)}/{n}", "width": sizes[kind][0], "height": sizes[kind][1]})
    return out


def search_videos(query: str, max_minutes: Optional[int] = None, sort: Literal["relevance", "newest", "views"] = "relevance", limit: int = 6) -> list[Video]:
    """Search videos for any topic, optionally short ones only."""
    _need(query)
    rows = []
    for n, (title, channel, low, high) in enumerate([("{q} explained", "Simple Science", 4, 9), ("{q}: step by step", "How-To Studio", 8, 20),
                                                     ("{q} in 60 seconds", "Minute Class", 1, 1), ("The full guide to {q}", "Deep Dive", 25, 70),
                                                     ("{q} 쉽게 배우기", "하루공부", 6, 15), ("5 tips for {q}", "Daily Tips", 3, 8)], 1):
        r = rng("video", query, n)
        rows.append({"title": title.format(q=query), "channel": channel, "duration_minutes": r.randint(low, high), "views": r.randint(12, 9800) * 100,
                     "published_date": _day("video", query, n), "url": f"https://www.youtube.com/results?search_query={_quote(title.format(q=query))}",
                     "image_url": _image("videos", query, n)})
    rows = [v for v in rows if max_minutes is None or v["duration_minutes"] <= max_minutes]
    if sort != "relevance":
        rows.sort(key=lambda v: v["published_date"] if sort == "newest" else v["views"], reverse=True)
    return rows[:limit]


def search_news(query: str = "", topic: Optional[Literal["Local", "Technology", "Science", "Business", "Weather", "Sports", "Culture"]] = None,
                date_from: Optional[str] = None, limit: int = 6) -> list[News]:
    """Search news by words, topic and earliest date, newest first; no words gives the top stories."""
    _check_dates(date_from)
    return [{"title": t, "topic": k, "source_name": ["City Daily", "Morning Post", "Open News"][n % 3], "published_date": d, "summary": s,
             "url": f"https://news.example/{n + 1}"} for n, (t, k, d, s) in enumerate(_NEWS)
            if _match(query, t, s, k) and topic in (None, k) and (date_from or "") <= d][:limit]


def get_definition(word: str) -> Definition:
    """Get the dictionary meaning, pronunciation, Korean meaning and an example of an English word."""
    key = word.strip().lower()
    if key not in _WORDS:
        raise ValueError(f"no dictionary entry: {word}")
    sound, kind, meaning, korean, example, synonyms = _WORDS[key]
    return {"word": key, "pronunciation": sound, "part_of_speech": kind, "meaning": meaning, "korean": korean, "example": example,
            "synonyms": [s for s in synonyms.split(", ") if s]}


def search_products(query: str, max_price: Optional[int] = None, sort: Literal["relevance", "price", "rating"] = "relevance", limit: int = 6) -> list[Product]:
    """Search products for sale in several stores, with the price in won and the shipping fee."""
    words = _need(query).lower()
    low, high = next(((lo, hi) for names, lo, hi in _PRICES if any(n in words for n in names.split())), (9000, 60000))
    rows = []
    for n, (model, store, level) in enumerate([("Basic", "Value Mart", 0.1), ("Plus", "Online Plaza", 0.4), ("Pro", "Brand Store", 0.7),
                                              ("Lite", "Today Shop", 0), ("Classic", "City Store", 0.25), ("Max", "Brand Store", 0.9)], 1):
        r = rng("product", words, n)
        price = round((low + (high - low) * (level + r.uniform(0, 0.1))) / 100) * 100
        rows.append({"name": f"{query} {model}", "store": store, "price": price, "shipping_fee": 0 if price >= 30000 else 3000,
                     "rating": round(r.uniform(3.8, 4.9), 1), "review_count": r.randint(8, 2400), "image_url": _image("products", query, n),
                     "url": f"https://shop.example/{_slug(query)}/{n}"})
    rows = [p for p in rows if max_price is None or p["price"] <= max_price]
    if sort != "relevance":
        rows.sort(key=lambda p: p["price"] if sort == "price" else -p["rating"])
    return rows[:limit]


def get_stock_quote(symbol: str) -> StockQuote:
    """Get the latest price and five closing prices of a stock or index by symbol or name, e.g. AAPL, 삼성전자, KOSPI."""
    key = symbol.strip()
    key = _STOCK_NAMES.get(key.lower()) or next((s for s, v in _STOCKS.items() if key.upper() == s or key.lower() == v[0].lower()), None)
    if key is None:
        raise ValueError(f"unknown symbol: {symbol}")
    name, base, currency = _STOCKS[key]
    digits = 0 if currency == "KRW" else 2
    days = ["2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14", "2026-12-15"]
    history = [{"date": d, "price": round(base * (1 + rng("stock", key, d).uniform(-0.02, 0.02)) / (100 if not digits else 1), digits) * (100 if not digits else 1)}
               for d in days]
    last, before = history[-1]["price"], history[-2]["price"]
    return {"symbol": key, "name": name, "price": last, "currency": currency, "change": round(last - before, 2),
            "change_percent": round((last - before) / before * 100, 2), "as_of": days[-1], "history": history}


def search_flights(destination: str, date: str, origin: str = "Seoul", nonstop_only: bool = False,
                   sort: Literal["price", "departure", "duration"] = "price", limit: int = 6) -> list[Flight]:
    """Search one-way flights between Seoul and 15 cities such as Jeju, Tokyo or New York, with prices in won."""
    _check_dates(date)
    a, b = (next((c for c in ["Seoul", *_ROUTES] if c.lower() == x.strip().lower()), None) for x in (origin, destination))
    if not a or not b or a == b or "Seoul" not in (a, b) or date < TODAY:
        raise ValueError(f"no flights {origin} to {destination} on {date}; one end is Seoul, the other one of {', '.join(_ROUTES)}")
    minutes, won = _ROUTES[b if a == "Seoul" else a]
    shift, out = _utc_offset(b, date) - _utc_offset(a, date), []
    for n, airline in enumerate(["Blue Air", "Han Wings", "Pacific Sky", "Seoul Express", "Blue Air", "Han Wings"], 1):
        r = rng("flight", a, b, date, n)
        stops = 1 if minutes > 300 and n % 3 == 0 else 0
        length = minutes + r.randint(0, 3) * 5 + stops * r.randint(20, 40) * 5
        start = _datetime.fromisoformat(f"{date}T{6 + n * 2:02d}:{r.randint(0, 11) * 5:02d}")
        end = start + _timedelta(minutes=length + shift)
        out.append({"id": f"{a[:3].lower()}-{b[:3].lower()}-{date}-{n}", "airline": airline, "origin": a, "destination": b, "departure_date": date,
                    "departure_time": f"{start:%H:%M}", "arrival_date": f"{end:%Y-%m-%d}", "arrival_time": f"{end:%H:%M}", "duration_minutes": length,
                    "stops": stops, "price": round(won * r.uniform(0.8, 1.5) * (0.85 if stops else 1) / 100) * 100})
    key = {"price": "price", "departure": "departure_time", "duration": "duration_minutes"}[sort]
    return sorted((f for f in out if not (nonstop_only and f["stops"])), key=lambda f: f[key])[:limit]


def search_hotels(city: str, check_in: str, check_out: str, guests: int = 2, max_price_per_night: Optional[int] = None,
                  sort: Literal["price", "rating"] = "rating", limit: int = 6) -> list[Hotel]:
    """Search hotels in a city for a stay, with the price in won per night and in total for all guests."""
    nights = (_datetime.fromisoformat(check_out) - _datetime.fromisoformat(check_in)).days
    if check_in < TODAY or not 1 <= nights <= 30 or not 1 <= guests <= 10:
        raise ValueError("check_out must be 1 to 30 nights after a coming check_in, for 1 to 10 guests")
    out = []
    for n, (name, base) in enumerate([("Station Hotel", 98000), ("Garden Stay", 135000), ("Riverside Hotel", 182000), ("Backpacker House", 46000),
                                      ("Grand Plaza", 265000), ("Old Town Guesthouse", 72000)], 1):
        r = rng("hotel", city.lower(), check_in, n)
        price = round(base * r.uniform(0.85, 1.25) * ((guests + 1) // 2) / 1000) * 1000  # one room for two guests
        if max_price_per_night is None or price <= max_price_per_night:
            out.append({"name": f"{city} {name}", "city": city, "rating": round(r.uniform(3.7, 4.8), 1), "review_count": r.randint(60, 3200),
                        "price_per_night": price, "total_price": price * nights, "nights": nights, "free_cancellation": r.random() < 0.6,
                        "image_url": _image("hotels", f"{city} {name}", 1)})
    return sorted(out, key=lambda h: h["price_per_night"] if sort == "price" else -h["rating"])[:limit]


def list_trending_searches(country: Literal["South Korea", "United States", "Japan"] = "South Korea", limit: int = 10) -> list[Trend]:
    """List today's most searched topics in a country."""
    counts = sorted((rng("trend", country, q).randint(20, 500) * 1000 for q, _ in _TRENDS[country]), reverse=True)
    return [{"rank": n, "query": q, "searches": c, "category": k} for n, ((q, k), c) in enumerate(zip(_TRENDS[country], counts), 1)][:limit]


def list_suggestions(query: str, limit: int = 8) -> list[Suggestion]:
    """List searches that complete or extend a query, like the search box does; earlier searches come first."""
    q = _need(query)
    past = [h["query"] for h in _history() if h["query"].lower().startswith(q.lower())]
    korean = re.search("[가-힣]", q)
    words = ["뜻", "추천", "가격", "방법", "후기", "순위"] if korean else ["meaning", "near me", "price", "how to", "examples", "vs", "for beginners"]
    return [{"query": x} for x in dict.fromkeys(past + [f"{q} {w}" for w in words])][:limit]


def _history() -> list[HistoryItem]:
    return state("google_search.history", [{"id": f"h{n}", "query": q, "searched_at": t} for n, (q, t) in enumerate([
        ("sleep and memory studies", "2026-12-15T20:31"), ("how to make a bar chart in slides", "2026-12-15T19:58"), ("city parks health benefits", "2026-12-13T16:20"),
        ("basketball shoes", "2026-12-12T21:04"), ("gift ideas for friends", "2026-12-11T18:45"), ("gangneung train", "2026-12-10T13:10"),
        ("quadratic formula", "2026-12-09T17:22")], 1)])


def list_search_history(query: str = "", date_from: Optional[str] = None, limit: int = 12) -> list[HistoryItem]:
    """List the user's past searches by words and earliest date, newest first."""
    _check_dates(date_from)
    return [dict(h) for h in _history() if _match(query, h["query"]) and (date_from or "") <= h["searched_at"]][:limit]


@write
def delete_search_history(history_id: Optional[str] = None) -> Receipt:
    """Delete one past search, or the whole history without an id."""
    rows = _history()
    if history_id is None:
        n = len(rows)
        rows.clear()
        return receipt("history", f"Deleted all {n} past searches")
    h = _find(rows, history_id)
    rows.remove(h)
    return receipt("history", f"Deleted the search {h['query']}", id=history_id)


def _saved() -> list[SavedPage]:
    return state("google_search.saved", [
        {"id": "sv1", "title": "How sleep helps learning", "url": "https://guide.example/sleep", "collection": "Science presentation", "saved_date": "2026-12-14"},
        {"id": "sv2", "title": "10 slide design tips", "url": "https://guide.example/slides", "collection": "Science presentation", "saved_date": "2026-12-12"},
        {"id": "sv3", "title": "One day in Gangneung", "url": "https://guide.example/gangneung", "collection": "Travel", "saved_date": "2026-12-10"}])


def list_saved_pages(collection: Optional[str] = None, query: str = "") -> list[SavedPage]:
    """List saved pages, optionally in one collection or matching words, newest first."""
    return [dict(p) for p in _saved() if collection in (None, p["collection"]) and _match(query, p["title"], p["url"])]


@write
def save_page(title: str, url: str, collection: str = "Favorites") -> Receipt:
    """Save a search result to a collection; a new collection name creates it."""
    if not url.startswith(("https://", "http://")) or url in [p["url"] for p in _saved()]:
        raise ValueError(f"not a web address, or already saved: {url}")
    pid = new_id("saved")
    _saved().insert(0, {"id": pid, "title": title, "url": url, "collection": collection, "saved_date": TODAY})
    return receipt("saved", f"Saved {title} to {collection}", id=pid)


@write
def unsave_page(saved_id: str) -> Receipt:
    """Remove a saved page."""
    p = _find(_saved(), saved_id)
    _saved().remove(p)
    return receipt("saved", f"Removed {p['title']} from {p['collection']}", id=saved_id)


def _alerts() -> list[Alert]:
    return state("google_search.alerts", [{"id": "al1", "query": "sleep research teenagers", "frequency": "weekly", "created_date": "2026-11-30"}])


def list_alerts() -> list[Alert]:
    """List the user's email alerts for new search results."""
    return [dict(a) for a in _alerts()]


@write
def create_alert(query: str, frequency: Literal["as_it_happens", "daily", "weekly"] = "daily") -> Receipt:
    """Get an email when new results for a query appear."""
    if _need(query).lower() in [a["query"].lower() for a in _alerts()]:
        raise ValueError(f"an alert for {query} already exists")
    aid = new_id("alert")
    _alerts().append({"id": aid, "query": query.strip(), "frequency": frequency, "created_date": TODAY})
    return receipt("alert", f"Alert for {query} ({frequency.replace('_', ' ')})", id=aid)


@write
def delete_alert(alert_id: str) -> Receipt:
    """Delete an alert."""
    a = _find(_alerts(), alert_id)
    _alerts().remove(a)
    return receipt("alert", f"Deleted the alert for {a['query']}", id=alert_id)
