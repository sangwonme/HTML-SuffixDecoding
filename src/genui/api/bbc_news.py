"""BBC News: English news by topic, live pages, video, podcasts, followed topics, newsletters and notifications."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from ._core import TODAY, Receipt, receipt, rng, state, write
from ._news import Article, by_id, change, matches, pick, toggle


class ArticleDetail(Article):
    text: str
    reading_minutes: int
    related_topics: list[str]
    is_saved: bool


class Topic(TypedDict):
    id: str
    name: str
    article_count: int
    is_followed: bool


class LivePage(TypedDict):
    id: str
    title: str
    topic: str
    status: Literal["live", "ended"]
    updated_at: str
    summary: str


class LiveUpdate(TypedDict):
    time: str
    headline: str
    text: str


class LivePageDetail(LivePage):
    updates: list[LiveUpdate]


class Video(TypedDict):
    id: str
    title: str
    topic: str
    duration_seconds: int
    published_at: str
    summary: str
    thumbnail_url: str
    watch_url: str


class Station(TypedDict):
    id: str
    name: str
    kind: str  # "tv" | "radio"
    now_playing: str
    ends_at: str
    next_program: str
    play_url: str


class Podcast(TypedDict):
    id: str
    title: str
    topic: str
    about: str
    schedule: str
    is_subscribed: bool


class Episode(TypedDict):
    id: str
    podcast_id: str
    podcast_title: str
    title: str
    description: str
    published_at: str
    duration_minutes: int
    play_url: str


class Newsletter(TypedDict):
    id: str
    name: str
    about: str
    schedule: str
    is_subscribed: bool


class NotificationSettings(TypedDict):
    breaking_news: bool
    followed_topics: bool
    live_events: bool
    quiet_start_at: str
    quiet_end_at: str


_Section = Literal["World", "Business", "Technology", "Science", "Sport"]

# id, topic, time, title, summary, text
_NEWS = [
    ("bbc1", "World", "09:30", "Coastal nations agree shared plan to cut plastic waste", "A group of coastal countries will track and reduce plastic entering the sea.",
     "A group of coastal countries has agreed a shared plan to cut the plastic waste that reaches the sea. Each member will measure the waste carried by its largest rivers and publish the results every year. The plan also sets up a fund to help smaller ports buy collection equipment. Environmental groups welcomed the deal but said the targets should be binding. The first progress report is due next winter."),
    ("bbc2", "World", "08:55", "Mountain villages reconnected as snow-hit roads reopen", "Crews cleared the last blocked route after three days of heavy snow.",
     "Several mountain villages have been reconnected after crews cleared the last road blocked by heavy snow. Residents had been without road access for three days, although power and phone services kept working. Volunteers delivered food and medicine by snowmobile during the closure. No serious injuries were reported. Officials say drivers should still carry chains, as more snow is forecast at the weekend."),
    ("bbc3", "World", "08:20", "Night trains return to more cross-border routes", "Rail operators are adding sleeper services as demand for low-carbon travel grows.",
     "Rail operators are bringing back night trains on several cross-border routes. They say more travellers want an alternative to short flights. The new services will have private cabins as well as cheaper seats, and bikes can be carried for a small fee. Tickets go on sale in January and the first trains run in spring. Analysts warn that a shortage of sleeper carriages could limit how fast the network grows."),
    ("bbc4", "World", "07:45", "Schools around the world swap lessons in global reading week", "Thousands of classes are reading the same stories and sharing them online.",
     "Thousands of classes in more than 60 countries are taking part in a global reading week. Pupils read the same short stories, then discuss them with a partner class by video call. Organisers say the aim is to build language skills and curiosity about other places. Teachers can download the stories free of charge in 20 languages. The event ends on Friday with a live online quiz."),
    ("bbc5", "Business", "09:05", "Small shops report busier start to the festive season", "Independent retailers say local shoppers are returning to the high street.",
     "Independent shops say the festive season has started better than last year. A survey of 2,000 small retailers found that just over half had seen more customers in the past two weeks. Many owners credited late opening hours and local markets. Others said higher delivery costs were still squeezing profits. The final week before the holidays is expected to be the busiest."),
    ("bbc6", "Business", "07:20", "Repair cafes turn fixing things into a growing trade", "Community workshops are training people to mend phones, toasters and clothes.",
     "Repair cafes, where volunteers help people mend broken items, are turning into real businesses. Some now offer paid training and sell refurbished goods. Supporters say the workshops save families money and keep electronics out of landfill. The most common repairs are lamps, phones and coats. Organisers say the hardest part is finding spare parts at a fair price."),
    ("bbc7", "Technology", "08:40", "Smaller AI models bring assistants to older phones", "Engineers say compact models can answer questions without an internet connection.",
     "Engineers are shrinking artificial intelligence models so that they can run on older phones. The compact versions answer simple questions without sending data to a server. Developers say this makes them faster and more private. The trade-off is accuracy, since small models make more mistakes on long or complex tasks. Experts advise users to double-check important answers."),
    ("bbc8", "Technology", "06:50", "Students build low-cost sensor that warns of icy paths", "The device costs less than a school lunch and runs for a month on one battery.",
     "A team of students has built a low-cost sensor that warns walkers about icy paths. It measures ground temperature and moisture, then turns on a small blue light when ice is likely. Each device costs less than a school lunch and runs for a month on one battery. The team tested 12 sensors around its campus. It now plans to publish the design so that other schools can copy it."),
    ("bbc9", "Science", "08:05", "Seabird numbers recover on restored island", "Nesting pairs have doubled since native plants were brought back.",
     "Seabirds are returning to a small island where native plants have been restored. Researchers counted twice as many nesting pairs this year as five years ago. The plants hold the soil together, which makes burrows safer for chicks. Scientists say the result shows that simple, patient work can help wildlife recover. They will now study whether insects and lizards are coming back too."),
    ("bbc10", "Science", "06:30", "How a short walk after lunch may help you focus", "A small study links ten minutes of walking with better attention.",
     "A short walk after lunch may help people concentrate, according to a small study. Volunteers who walked for ten minutes did slightly better on attention tests than those who stayed seated. The effect lasted for about an hour. The researchers stress that only 80 people took part, so the result needs to be repeated. They say the advice is still easy and free to try."),
    ("bbc11", "Sport", "09:15", "Community runners complete 100-day relay for charity", "More than 900 amateur runners passed a single baton across the country.",
     "More than 900 amateur runners have completed a 100-day charity relay. They carried a single baton through towns, parks and beaches, running day and night. The youngest runner was 12 and the oldest was 81. The money raised will pay for sports equipment in local schools. Organisers hope to repeat the event with a longer route next year."),
    ("bbc12", "Sport", "07:00", "Women's amateur football leagues see record sign-ups", "Organisers are adding evening matches to meet demand.",
     "Women's amateur football leagues have reported a record number of new players. Organisers say many are adults returning to the game after years away. Evening matches and beginner sessions have been added to meet demand. The biggest problem is a lack of floodlit pitches. Local councils are being asked to open school grounds after hours."),
]
_TOPICS = {  # followable topics -> (name, article ids)
    "climate": ("Climate and environment", ["bbc1", "bbc3", "bbc6"]),
    "travel": ("Travel", ["bbc2", "bbc3"]),
    "education": ("Education", ["bbc4", "bbc8"]),
    "money": ("Money and shopping", ["bbc5", "bbc6"]),
    "ai": ("Artificial intelligence", ["bbc7"]),
    "wildlife": ("Wildlife", ["bbc1", "bbc9"]),
    "health": ("Health and wellbeing", ["bbc10", "bbc11"]),
    "football": ("Football", ["bbc12"]),
}
_ROWS = [{"id": i, "title": t, "topic": c, "published_at": f"{TODAY}T{h}", "summary": s, "text": x}
         for i, c, h, t, s, x in _NEWS]
_LIVE = [
    {"id": "live1", "title": "Global reading week: classes share their favourite stories", "topic": "World", "status": "live",
     "updated_at": f"{TODAY}T09:50", "summary": "Pupils in more than 60 countries are reading together.", "updates": [
         {"time": "09:50", "headline": "Quiz questions announced", "text": "Organisers say Friday's online quiz will have 20 questions, all based on this week's stories."},
         {"time": "09:20", "headline": "A story about a lighthouse leads the vote", "text": "Nearly a third of classes have picked it as their favourite so far."},
         {"time": "08:45", "headline": "First video calls begin", "text": "Partner classes are comparing the endings they would have written."}]},
    {"id": "live2", "title": "Winter travel: road and rail updates", "topic": "World", "status": "live",
     "updated_at": f"{TODAY}T09:40", "summary": "Mountain roads are reopening after three days of snow.", "updates": [
         {"time": "09:40", "headline": "Buses running again", "text": "Village bus services have restarted with a reduced timetable."},
         {"time": "08:55", "headline": "Last blocked road reopens", "text": "Crews have cleared the final route. Drivers are asked to carry chains."},
         {"time": "07:30", "headline": "Trains on time", "text": "Rail operators report no weather delays this morning."}]},
    {"id": "live3", "title": "100-day charity relay: the final day", "topic": "Sport", "status": "ended",
     "updated_at": f"{TODAY}T09:05", "summary": "The last runner has crossed the finish line.", "updates": [
         {"time": "09:05", "headline": "The baton is home", "text": "The final runner crosses the line after 100 days on the road."},
         {"time": "08:30", "headline": "Crowds line the last mile", "text": "Families and school bands are cheering the runners on."},
         {"time": "07:15", "headline": "Final leg begins", "text": "Twelve runners set off together at sunrise."}]},
]
_VIDEOS = [  # id, topic, seconds, time, title, summary
    ("vid1", "World", 94, "09:20", "Watch: the snow plough that reopened a mountain road", "A driver shows how the last stretch was cleared."),
    ("vid2", "Science", 187, "08:10", "Inside the island where seabirds are returning", "Rangers explain how native plants made the difference."),
    ("vid3", "Technology", 142, "08:00", "Can a small AI model fit on an old phone?", "We test three everyday questions with no internet."),
    ("vid4", "Business", 121, "07:40", "A day in a repair cafe", "Volunteers mend a lamp, a toaster and a much-loved coat."),
    ("vid5", "Sport", 76, "09:10", "The final steps of a 100-day relay", "The youngest and oldest runners finish side by side."),
    ("vid6", "World", 158, "06:40", "How river nets stop plastic before it reaches the sea", "A simple barrier collects waste without harming fish."),
    ("vid7", "Science", 203, "06:10", "Why does ice crack in warm water?", "A kitchen experiment explained in three minutes."),
]
_STATIONS = [
    ("st1", "BBC News Channel", "tv", "World News Bulletin", "10:30", "Business Briefing"),
    ("st2", "BBC World Service", "radio", "Newsroom Morning", "11:00", "The Science Hour"),
    ("st3", "BBC Radio News", "radio", "Headlines and Weather", "10:15", "Listeners' Questions"),
]
_PODCASTS = [  # id, title, topic, about, schedule, [(date, minutes, title, description)]
    ("pod1", "The Daily Explainer", "World", "One big question answered in 15 minutes", "Every weekday", [
        ("2026-12-16", 15, "Why are night trains coming back?", "What sleeper services offer that short flights do not."),
        ("2026-12-15", 14, "Who cleans up the sea?", "How countries share the cost of collecting plastic waste."),
        ("2026-12-14", 16, "Do we still need cash?", "Why some shops and shoppers prefer notes and coins.")]),
    ("pod2", "Tomorrow's Tools", "Technology", "New technology, explained without jargon", "Every Tuesday", [
        ("2026-12-15", 28, "Small AI, big promises", "What compact models can and cannot do on your phone."),
        ("2026-12-08", 31, "The battery that likes the cold", "Researchers try new materials for winter-proof batteries.")]),
    ("pod3", "Planet Notebook", "Science", "Field recordings and stories from nature", "Every Thursday", [
        ("2026-12-10", 24, "The island that birds forgot", "How planting shrubs brought a colony back."),
        ("2026-12-03", 26, "Listening to a forest at night", "What microphones reveal after dark.")]),
    ("pod4", "Money in Minutes", "Business", "Everyday money questions answered", "Every Monday", [
        ("2026-12-14", 11, "How to read a unit price", "The small number on the label that saves you money."),
        ("2026-12-07", 12, "Repair or replace?", "A simple rule for broken gadgets.")]),
]
_NEWSLETTERS = [
    ("nl1", "News Briefing", "The main stories in five minutes", "Every morning"),
    ("nl2", "Tech Decoded", "What new technology means for you", "Mondays and Fridays"),
    ("nl3", "Future Earth", "Climate news and practical ideas", "Tuesdays"),
    ("nl4", "The Upbeat", "Good news from the week", "Saturdays"),
]
_SETTINGS: NotificationSettings = {"breaking_news": True, "followed_topics": False, "live_events": False,
                                   "quiet_start_at": "22:00", "quiet_end_at": "07:00"}


def _topic_names(article_id: str) -> list[str]:
    return [name for name, ids in _TOPICS.values() if article_id in ids]


def _followed() -> list:
    return state("bbc_news.followed", ["climate", "ai"])


def search_news(query: str = "", topic: Optional[_Section] = None, limit: int = 10,
                sort: Literal["latest", "most_read"] = "latest") -> list[Article]:
    """Search today's BBC headlines by English keyword and section; sort by newest or most read."""
    rows = [r for r in _ROWS if matches(query, r["title"], r["text"], *_topic_names(r["id"])) and topic in (None, r["topic"])]
    key = (lambda r: r["published_at"]) if sort == "latest" else (lambda r: rng("bbc-reads", r["id"]).random())
    return [pick(r, Article) for r in sorted(rows, key=key, reverse=True)][:limit]


def get_article(article_id: str) -> ArticleDetail:
    """Get the full English text of one article, its topics and whether it is saved."""
    r = by_id(_ROWS, article_id, "article_id")
    return {**r, "reading_minutes": max(1, round(len(r["text"].split()) / 200)), "related_topics": _topic_names(article_id),
            "is_saved": article_id in state("bbc_news.saved", ["bbc10"])}


def list_related_articles(article_id: str, limit: int = 3) -> list[Article]:
    """List other articles on the same topics, then from the same section."""
    r = by_id(_ROWS, article_id, "article_id")
    mine = set(_topic_names(article_id))
    near = [(-len(mine & set(_topic_names(o["id"]))), o["topic"] != r["topic"], o) for o in _ROWS if o["id"] != article_id]
    near = sorted((n for n in near if n[0] or not n[1]), key=lambda n: n[:2])
    return [pick(o, Article) for *_, o in near][:limit]


@write
def save_article(article_id: str, saved: bool = True) -> Receipt:
    """Save an article for later, or remove it from the saved list with saved=False."""
    title = by_id(_ROWS, article_id, "article_id")["title"]
    toggle(state("bbc_news.saved", ["bbc10"]), article_id, saved)
    return receipt("saved", f"{'Saved' if saved else 'Removed from saved'}: {title}", id=article_id)


def list_saved_articles() -> list[Article]:
    """List the user's saved articles, last saved first."""
    return [pick(by_id(_ROWS, i, "article_id"), Article) for i in state("bbc_news.saved", ["bbc10"])]


def list_topics(followed_only: bool = False) -> list[Topic]:
    """List topics the user can follow in My News."""
    return [{"id": i, "name": n, "article_count": len(ids), "is_followed": i in _followed()}
            for i, (n, ids) in _TOPICS.items() if i in _followed() or not followed_only]


@write
def follow_topic(topic_id: str, followed: bool = True) -> Receipt:
    """Follow a topic in My News, or unfollow it with followed=False."""
    if topic_id not in _TOPICS:
        raise ValueError(f"unknown topic_id: {topic_id}")
    toggle(_followed(), topic_id, followed)
    return receipt("topic", f"{'Following' if followed else 'Unfollowed'} {_TOPICS[topic_id][0]}", id=topic_id)


def list_my_news(limit: int = 10) -> list[Article]:
    """List the newest articles from the topics the user follows (My News)."""
    ids = {i for t in _followed() for i in _TOPICS[t][1]}
    return [a for a in search_news(limit=len(_ROWS)) if a["id"] in ids][:limit]


def list_live_pages(live_only: bool = False) -> list[LivePage]:
    """List pages with rolling live coverage, newest update first."""
    return [pick(p, LivePage) for p in _LIVE if p["status"] == "live" or not live_only]


def get_live_page(live_page_id: str) -> LivePageDetail:
    """Get one live page with its timed updates, newest first."""
    return by_id(_LIVE, live_page_id, "live_page_id")


def list_videos(query: str = "", topic: Optional[_Section] = None) -> list[Video]:
    """List news videos by keyword and section, newest first."""
    rows = sorted((v for v in _VIDEOS if matches(query, v[4], v[5]) and topic in (None, v[1])), key=lambda v: v[3], reverse=True)
    return [{"id": i, "title": t, "topic": c, "duration_seconds": d, "published_at": f"{TODAY}T{h}", "summary": s,
             "thumbnail_url": f"/img/{i}/320/180", "watch_url": f"bbcnews://video/{i}"} for i, c, d, h, t, s in rows]


def list_live_stations(kind: Optional[Literal["tv", "radio"]] = None) -> list[Station]:
    """List BBC TV and radio stations with what is on now and a live link."""
    return [{"id": i, "name": n, "kind": k, "now_playing": p, "ends_at": e, "next_program": x, "play_url": f"bbcnews://live/{i}"}
            for i, n, k, p, e, x in _STATIONS if kind in (None, k)]


def list_podcasts(query: str = "", subscribed_only: bool = False) -> list[Podcast]:
    """List podcasts by keyword, or only the ones the user subscribes to."""
    subs = state("bbc_news.podcasts", ["pod1"])
    return [{"id": i, "title": t, "topic": c, "about": a, "schedule": s, "is_subscribed": i in subs}
            for i, t, c, a, s, _ in _PODCASTS if matches(query, t, c, a) and (i in subs or not subscribed_only)]


def list_podcast_episodes(podcast_id: Optional[str] = None, limit: int = 5) -> list[Episode]:
    """List episodes of one podcast, or of all subscribed podcasts without podcast_id, newest first."""
    shows = {p["id"] for p in (list_podcasts(subscribed_only=True) if podcast_id is None else list_podcasts())}
    if podcast_id is not None:
        shows &= {podcast_id}
        if not shows:
            raise ValueError(f"unknown podcast_id: {podcast_id}")
    rows = [{"id": f"{i}-{d}", "podcast_id": i, "podcast_title": t, "title": et, "description": x, "published_at": f"{d}T06:00",
             "duration_minutes": m, "play_url": f"bbcnews://podcast/{i}-{d}"}
            for i, t, *_, eps in _PODCASTS if i in shows for d, m, et, x in eps]
    return sorted(rows, key=lambda e: e["published_at"], reverse=True)[:limit]


@write
def subscribe_podcast(podcast_id: str, subscribed: bool = True) -> Receipt:
    """Subscribe to a podcast, or unsubscribe with subscribed=False."""
    title = by_id(list_podcasts(), podcast_id, "podcast_id")["title"]
    toggle(state("bbc_news.podcasts", ["pod1"]), podcast_id, subscribed)
    return receipt("podcast", f"{'Subscribed to' if subscribed else 'Unsubscribed from'} {title}", id=podcast_id)


def list_newsletters() -> list[Newsletter]:
    """List BBC email newsletters and whether the user gets them."""
    subs = state("bbc_news.newsletters", ["nl1"])
    return [{"id": i, "name": n, "about": a, "schedule": s, "is_subscribed": i in subs} for i, n, a, s in _NEWSLETTERS]


@write
def subscribe_newsletter(newsletter_id: str, subscribed: bool = True) -> Receipt:
    """Sign up for an email newsletter, or stop it with subscribed=False."""
    name = by_id(list_newsletters(), newsletter_id, "newsletter_id")["name"]
    toggle(state("bbc_news.newsletters", ["nl1"]), newsletter_id, subscribed)
    return receipt("newsletter", f"{'Signed up for' if subscribed else 'Stopped'} {name}", id=newsletter_id)


def get_notification_settings() -> NotificationSettings:
    """Get push notification settings and quiet hours."""
    return dict(state("bbc_news.notifications", _SETTINGS))


@write
def update_notification_settings(breaking_news: Optional[bool] = None, followed_topics: Optional[bool] = None,
                                 live_events: Optional[bool] = None, quiet_start_at: Optional[str] = None,
                                 quiet_end_at: Optional[str] = None) -> Receipt:
    """Change push notification settings; only the given ones change."""
    s = state("bbc_news.notifications", _SETTINGS)
    change(s, breaking_news=breaking_news, followed_topics=followed_topics, live_events=live_events,
           quiet_start_at=quiet_start_at, quiet_end_at=quiet_end_at)
    onoff = {True: "on", False: "off"}
    return receipt("notifications", f"Breaking news {onoff[s['breaking_news']]}, followed topics {onoff[s['followed_topics']]}, "
                   f"live events {onoff[s['live_events']]}, quiet from {s['quiet_start_at']} to {s['quiet_end_at']}")
