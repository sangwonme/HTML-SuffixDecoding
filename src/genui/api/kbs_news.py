"""KBS 뉴스: breaking and latest news, live channels, programs, disaster alerts, alert settings and news tips."""
from __future__ import annotations

from datetime import date as _date, timedelta
from typing import Literal, Optional, TypedDict

from ._core import NOW, TODAY, Receipt, new_id, receipt, rng, state, write
from ._news import Article, by_id, change, matches, pick, toggle


class NewsItem(Article):
    is_breaking: bool
    region: str
    views: int
    watch_url: str  # opens the video in the KBS 뉴스 app


class NewsDetail(NewsItem):
    text: str
    is_saved: bool


class Broadcast(TypedDict):
    channel_id: str
    channel_name: str
    date: str
    start_time: str
    end_time: str
    title: str
    program_id: Optional[str]  # set for news programs


class LiveChannel(TypedDict):
    id: str
    name: str
    kind: str  # "TV" | "라디오"
    now: Broadcast
    next: Broadcast
    watch_url: str


class Program(TypedDict):
    id: str
    name: str
    channel_name: str
    airs_on: str
    start_time: str
    description: str
    reminder_on: bool


class Episode(TypedDict):
    id: str
    program_id: str
    title: str
    date: str
    duration_minutes: int
    watch_url: str


class Segment(TypedDict):
    start: str  # "MM:SS" into the episode
    title: str
    summary: str


class EpisodeDetail(Episode):
    segments: list[Segment]


class DisasterAlert(TypedDict):
    id: str
    region: str
    kind: str
    level: str  # "주의보" | "안내"
    message: str
    what_to_do: str
    issued_at: str
    valid_until: str


class AlertSettings(TypedDict):
    breaking: bool
    disaster: bool
    disaster_region: str
    topics: list[str]
    quiet_start_at: str
    quiet_end_at: str


class NewsTip(TypedDict):
    id: str
    title: str
    text: str
    location: str
    is_anonymous: bool
    status: Literal["접수", "확인 중", "방송됨", "취소"]
    sent_at: str


_Topic = Literal["사회", "경제", "국제", "문화", "스포츠", "날씨"]
_Region = Literal["전국", "서울", "경기", "강원", "부산", "대전", "광주", "제주"]

# id, breaking, topic, time, title, summary, text
_NEWS = [
    ("kb1", True, "날씨", "09:48", "강원 산지 오후부터 눈…고갯길 미끄럼 주의", "오후 3시쯤부터 강원 산지에 5~8cm의 눈이 예상됩니다.",
     "오늘 오후 3시쯤부터 강원 산지에 눈이 내리기 시작하겠습니다. 예상 적설량은 5~8cm이며 밤 9시 무렵 대부분 그치겠습니다. 기온이 영하로 떨어지면서 고갯길과 다리 위에는 살얼음이 생길 수 있습니다. 각 지자체는 주요 도로에 제설 차량을 미리 배치했습니다. 이 지역을 지날 때는 월동 장비를 챙기고 차간 거리를 평소보다 넉넉히 두는 것이 좋습니다. 서울은 대체로 맑겠습니다."),
    ("kb2", True, "사회", "09:35", "도심 지하철 일부 구간 신호 점검…열차 최대 10분 지연", "신호 장치 점검으로 일부 열차가 늦어지고 있습니다.",
     "오늘 오전 도심을 지나는 지하철 일부 구간에서 신호 장치 점검이 진행되고 있습니다. 이 때문에 양방향 열차가 최대 10분가량 늦어지고 있습니다. 운영사는 안전을 위해 열차 속도를 낮춰 운행하고 있으며 다친 사람은 없다고 밝혔습니다. 점검은 오전 11시쯤 끝날 예정입니다. 급한 승객은 버스나 다른 노선을 이용하면 됩니다. 지연 증명서는 역무실과 홈페이지에서 받을 수 있습니다."),
    ("kb3", True, "경제", "09:10", "전통시장 겨울 할인 행사 오늘 시작…최대 30% 환급", "전국 전통시장에서 농축수산물을 사면 상품권으로 돌려받습니다.",
     "전국 전통시장에서 겨울 할인 행사가 오늘 시작됐습니다. 행사 매장에서 국산 농축수산물을 사면 구매 금액의 최대 30%를 상품권으로 돌려받을 수 있습니다. 1인당 환급 한도는 2만 원입니다. 영수증과 신분증을 가지고 시장 안 환급 창구를 찾으면 됩니다. 행사는 이번 주 일요일까지 이어지며 준비된 예산이 떨어지면 일찍 끝날 수 있습니다."),
    ("kb4", False, "사회", "08:40", "동네 도서관, 시험 기간 밤 11시까지 문 연다", "공공도서관들이 청소년을 위해 열람실 운영 시간을 늘렸습니다.",
     "겨울 시험 기간을 맞아 여러 공공도서관이 열람실을 밤 11시까지 운영합니다. 평소보다 두 시간 늘어난 것입니다. 늦은 시간 귀가하는 학생을 위해 입구에 안전 도우미도 배치됩니다. 좌석은 도서관 앱에서 하루 한 번 예약할 수 있습니다. 연장 운영은 다음 주 금요일까지입니다."),
    ("kb5", False, "국제", "08:15", "여러 나라 연구진, 바다 쓰레기 지도 함께 만든다", "위성 사진과 선박 자료로 쓰레기 이동 경로를 추적합니다.",
     "여러 나라의 해양 연구진이 바다 쓰레기 지도를 함께 만들기로 했습니다. 위성 사진과 선박 관측 자료를 모아 쓰레기가 어디로 흘러가는지 추적하는 사업입니다. 첫 지도는 내년 여름 공개될 예정입니다. 연구진은 쓰레기가 모이는 곳을 미리 알면 수거 비용을 줄일 수 있다고 설명했습니다. 자료는 학교와 시민 단체도 무료로 쓸 수 있습니다."),
    ("kb6", False, "스포츠", "07:50", "고교 농구 겨울 리그 개막…32개 팀 열전", "전국 32개 학교가 4주 동안 경기를 치릅니다.",
     "고교 농구 겨울 리그가 오늘 막을 올립니다. 전국 32개 학교가 8개 조로 나뉘어 4주 동안 경기를 치릅니다. 각 조 상위 두 팀이 16강에 오릅니다. 올해는 주말 경기를 늘려 학생들의 수업 부담을 줄였습니다. 모든 경기는 무료로 관람할 수 있고 결승전은 다음 달 중순에 열립니다."),
    ("kb7", False, "문화", "07:30", "박물관 야간 개장에 관람객 북적", "금요일 밤 박물관을 찾는 가족 관람객이 늘었습니다.",
     "금요일 야간 개장을 시작한 박물관에 관람객이 몰리고 있습니다. 주최 측은 저녁 관람객이 지난해보다 두 배 가까이 늘었다고 밝혔습니다. 조명을 낮춘 전시실에서 해설을 듣는 프로그램이 특히 인기입니다. 해설은 저녁 7시와 8시에 열리며 현장에서 신청할 수 있습니다. 입장 마감은 밤 8시 30분입니다."),
    ("kb8", False, "경제", "07:05", "겨울 딸기 출하 늘어…가격 지난달보다 내려", "재배 농가의 출하량이 늘면서 딸기 가격이 안정되고 있습니다.",
     "본격적인 출하철을 맞아 딸기 가격이 내려가고 있습니다. 맑은 날이 이어지면서 농가의 수확량이 늘었기 때문입니다. 소매 가격은 500g 한 팩에 1만 2천 원 안팎으로 지난달보다 15%가량 낮습니다. 유통업계는 다음 달까지 가격이 조금 더 내릴 것으로 보고 있습니다. 딸기는 씻지 않은 채 냉장 보관하면 더 오래 먹을 수 있습니다."),
    ("kb9", False, "문화", "06:50", "부산 바닷가 겨울 빛 축제 개막", "다음 달 말까지 매일 저녁 해변이 불빛으로 물듭니다.",
     "부산 바닷가에서 겨울 빛 축제가 시작됐습니다. 해변 산책로 1km 구간에 파도와 고래를 본뜬 조명이 설치됐습니다. 점등 시간은 매일 저녁 6시부터 밤 10시까지입니다. 주말에는 거리 공연도 함께 열립니다. 입장료는 없으며 주최 측은 대중교통을 이용해 달라고 당부했습니다."),
    ("kb10", False, "사회", "06:40", "대전 학생들, 손수 만든 로봇으로 과학 마당 열어", "학생 동아리 40곳이 체험 부스를 운영합니다.",
     "대전의 학생 동아리 40곳이 과학 체험 마당을 엽니다. 직접 만든 로봇과 간단한 실험 도구를 시민에게 소개하는 자리입니다. 어린이는 종이 로켓을 만들어 날려 볼 수 있습니다. 행사는 이번 주 토요일 오전 10시에 시작하며 참가비는 없습니다. 비가 오면 실내 체육관으로 장소를 옮깁니다."),
    ("kb11", False, "사회", "06:30", "광주 시내버스, 어르신용 큰 글씨 안내판 늘린다", "정류장 200곳의 안내판 글씨가 두 배로 커집니다.",
     "광주 시내버스 정류장 200곳에 큰 글씨 안내판이 설치됩니다. 글씨 크기는 지금의 두 배이고 화면 밝기도 높였습니다. 버튼을 누르면 도착 정보를 소리로도 들을 수 있습니다. 공사는 내년 2월까지 차례로 진행됩니다. 이용객 의견을 받아 설치 장소를 더 늘릴 계획입니다."),
    ("kb12", False, "경제", "06:20", "제주 감귤 온라인 직거래 장터 열려", "농가가 직접 올린 감귤을 시중보다 싸게 살 수 있습니다.",
     "제주 감귤 농가들이 온라인 직거래 장터를 열었습니다. 중간 유통을 줄여 시중 가격보다 20%가량 쌉니다. 주문한 감귤은 수확한 다음 날 발송됩니다. 크기가 고르지 않은 감귤은 더 싸게 살 수 있습니다. 장터는 이달 말까지 운영됩니다."),
]
_REGIONS = {"kb1": "강원", "kb2": "서울", "kb9": "부산", "kb10": "대전", "kb11": "광주", "kb12": "제주"}  # others: 전국
_ROWS = [{"id": i, "title": t, "topic": c, "published_at": f"{TODAY}T{h}", "summary": s, "is_breaking": b,
          "region": _REGIONS.get(i, "전국"), "views": rng("kbs-views", i).randint(2, 90) * 1000,
          "watch_url": f"kbsnews://watch/{i}", "text": x} for i, b, c, h, t, s, x in _NEWS]
_CHANNELS = [("ch1", "KBS 1TV", "TV"), ("ch2", "KBS 2TV", "TV"), ("ch3", "KBS 1라디오", "라디오")]
_PROGRAMS = [  # id, name, channel, days, start, minutes, description
    ("pg1", "뉴스광장", "ch1", "평일", "06:00", 80, "하루를 여는 아침 종합 뉴스"),
    ("pg2", "뉴스 12", "ch1", "매일", "12:00", 60, "오전 소식을 모은 낮 뉴스"),
    ("pg3", "뉴스 9", "ch1", "매일", "21:00", 60, "하루를 정리하는 저녁 종합 뉴스"),
    ("pg4", "라디오 경제 브리핑", "ch3", "평일", "08:30", 30, "생활 속 경제 소식을 듣는 라디오 뉴스"),
    ("pg5", "주간 뉴스 돋보기", "ch1", "주말", "19:00", 50, "한 주의 뉴스를 깊게 살펴보는 해설 프로그램"),
]
_FILLERS = {  # channel -> (start, title) of the other shows; news programs are merged in by _schedule
    "ch1": [("07:20", "생활 정보"), ("09:30", "오전 뉴스"), ("10:30", "자연 다큐멘터리"), ("13:00", "우리 동네 이야기"),
            ("17:00", "오후 뉴스"), ("18:00", "저녁 생활 정보"), ("19:50", "일일 드라마"), ("22:00", "밤의 다큐멘터리")],
    "ch2": [("06:00", "아침 체조"), ("08:00", "어린이 만화"), ("09:40", "드라마 다시보기"), ("11:00", "요리 교실"),
            ("14:00", "여행 이야기"), ("18:30", "퀴즈 쇼"), ("20:00", "주말 예능 다시보기"), ("22:00", "음악 무대")],
    "ch3": [("06:00", "아침 음악"), ("07:00", "출근길 교통 정보"), ("09:00", "책 읽는 오전"), ("12:00", "낮 뉴스"),
            ("14:00", "오후의 음악"), ("18:00", "퇴근길 교통 정보"), ("20:00", "저녁 대담"), ("22:00", "밤의 음악")],
}
_SEGMENTS = [
    ("겨울철 실내 공기 관리법", "하루 세 번, 10분씩 환기하면 실내 공기가 한결 좋아집니다."),
    ("전통시장 장보기 요령", "마감 한 시간 전에는 채소와 과일을 싸게 살 수 있습니다."),
    ("동네 체육관 무료 개방 확대", "주말에 문을 여는 학교 체육관이 늘었습니다."),
    ("빙판길 안전하게 걷는 법", "보폭을 줄이고 주머니에서 손을 빼고 걸어야 합니다."),
    ("청소년 과학 동아리의 발명품", "버려진 우산으로 만든 장바구니가 눈길을 끌었습니다."),
    ("기차 여행객 늘어", "주말 열차 예매가 지난달보다 12% 늘었습니다."),
    ("겨울 철새 관찰 명소", "강 하구에 철새 수천 마리가 찾아왔습니다."),
    ("스마트폰 사용 시간 줄이기", "잠들기 한 시간 전에 화면을 끄는 실천이 효과를 냈습니다."),
    ("도서관의 새로운 변신", "책과 함께 악기와 공구도 빌려주는 도서관이 생겼습니다."),
]
_ALERTS = [  # region, kind, level, message, what to do, valid until
    ("강원", "대설", "주의보", "강원 산지에 5~8cm의 눈이 예상됩니다.", "월동 장비를 갖추고 고갯길 운행을 줄이세요.", "21:00"),
    ("경기", "안개", "안내", "경기 서해안에 가시거리 200m 안팎의 짙은 안개가 끼었습니다.", "전조등을 켜고 속도를 줄여 운전하세요.", "11:00"),
    ("부산", "건조", "주의보", "부산의 대기가 매우 건조합니다.", "산과 들에서 불을 피우지 마세요.", "23:59"),
    ("제주", "풍랑", "주의보", "제주 남쪽 먼바다의 물결이 2~4m로 높게 일겠습니다.", "배를 타기 전에 운항 여부를 확인하세요.", "18:00"),
    ("서울", "도로 살얼음", "안내", "이른 아침 그늘진 도로와 다리 위가 미끄러울 수 있습니다.", "차간 거리를 넉넉히 두고 천천히 걸으세요.", "11:00"),
]
_SETTINGS: AlertSettings = {"breaking": True, "disaster": True, "disaster_region": "서울", "topics": ["날씨"],
                            "quiet_start_at": "23:00", "quiet_end_at": "07:00"}
_TIPS = [{"id": "tip-a", "title": "동네 공원 가로등이 꺼져 있어요", "text": "산책로 가로등 네 개가 일주일째 켜지지 않습니다.",
          "location": "서울 마포구", "is_anonymous": True, "status": "확인 중", "sent_at": "2026-12-11T19:20"}]


def _airs(days: str, day: _date) -> bool:
    return days == "매일" or (days == "주말") == (day.weekday() >= 5)


def _program(program_id: str) -> tuple:
    row = next((p for p in _PROGRAMS if p[0] == program_id), None)
    if row is None:
        raise ValueError(f"unknown program_id: {program_id}")
    return row


def _episode(p: tuple, day: _date) -> EpisodeDetail:
    n = day.toordinal()
    return {"id": f"{p[0]}-{day}", "program_id": p[0], "title": f"{p[1]} {day.month}월 {day.day}일 방송", "date": str(day),
            "duration_minutes": p[5], "watch_url": f"kbsnews://replay/{p[0]}-{day}",
            "segments": [{"start": f"{1 + k * p[5] // 5:02d}:30", "title": _SEGMENTS[(n * 4 + k) % 9][0],
                          "summary": _SEGMENTS[(n * 4 + k) % 9][1]} for k in range(4)]}


def search_news(query: str = "", topic: Optional[_Topic] = None, breaking_only: bool = False, limit: int = 10,
                region: Optional[_Region] = None, sort: Literal["latest", "popular"] = "latest") -> list[NewsItem]:
    """Search today's KBS news by keyword, topic and region; breaking_only keeps only breaking news (속보)."""
    rows = [r for r in _ROWS
            if matches(query, r["title"], r["text"]) and topic in (None, r["topic"]) and region in (None, r["region"])
            and (r["is_breaking"] or not breaking_only)]
    key = "published_at" if sort == "latest" else "views"
    return [pick(r, NewsItem) for r in sorted(rows, key=lambda r: r[key], reverse=True)][:limit]


def get_news(news_id: str) -> NewsDetail:
    """Get the full text and video link of one news item."""
    row = by_id(_ROWS, news_id, "news_id")
    return {**row, "is_saved": news_id in state("kbs_news.saved", ["kb4"])}


@write
def save_news(news_id: str, saved: bool = True) -> Receipt:
    """Scrap a news item, or remove it from the scraps with saved=False."""
    title = by_id(_ROWS, news_id, "news_id")["title"]
    toggle(state("kbs_news.saved", ["kb4"]), news_id, saved)
    return receipt("saved", f"{title} {'스크랩' if saved else '스크랩 해제'}", id=news_id)


def list_saved_news() -> list[NewsItem]:
    """List the user's scrapped news, last saved first."""
    return [pick(by_id(_ROWS, i, "news_id"), NewsItem) for i in state("kbs_news.saved", ["kb4"])]


def list_schedule(channel_id: str, date: str = TODAY) -> list[Broadcast]:
    """List a channel's program schedule for a date (ch1 KBS 1TV, ch2 KBS 2TV, ch3 KBS 1라디오)."""
    name = next((n for i, n, _ in _CHANNELS if i == channel_id), None)
    if name is None:
        raise ValueError(f"unknown channel_id: {channel_id}")
    day = _date.fromisoformat(date)
    shows = {t: (title, None) for t, title in _FILLERS[channel_id]}
    shows.update({p[4]: (p[1], p[0]) for p in _PROGRAMS if p[2] == channel_id and _airs(p[3], day)})
    starts = sorted(shows)
    return [{"channel_id": channel_id, "channel_name": name, "date": date, "start_time": t, "end_time": end,
             "title": shows[t][0], "program_id": shows[t][1]} for t, end in zip(starts, starts[1:] + ["24:00"])]


def list_live_channels() -> list[LiveChannel]:
    """List KBS TV and radio channels with what is on now, what is next and a live link."""
    out = []
    for i, name, kind in _CHANNELS:
        day = list_schedule(i)
        n = max(k for k, b in enumerate(day) if b["start_time"] <= NOW[11:])
        out.append({"id": i, "name": name, "kind": kind, "now": day[n], "next": day[n + 1], "watch_url": f"kbsnews://live/{i}"})
    return out


def list_programs(query: str = "") -> list[Program]:
    """List KBS news programs with their air days, start time and the user's reminder setting."""
    on, names = state("kbs_news.reminders", []), {c[0]: c[1] for c in _CHANNELS}
    return [{"id": i, "name": n, "channel_name": names[c], "airs_on": d, "start_time": t, "description": x, "reminder_on": i in on}
            for i, n, c, d, t, _, x in _PROGRAMS if matches(query, n, x)]


@write
def set_program_reminder(program_id: str, enabled: bool = True) -> Receipt:
    """Turn the notification before a program starts on or off."""
    p = _program(program_id)
    toggle(state("kbs_news.reminders", []), program_id, enabled)
    return receipt("reminder", f"{p[1]} ({p[3]} {p[4]}) 방송 알림 {'켜기' if enabled else '끄기'}", id=program_id)


def list_episodes(program_id: str, limit: int = 5) -> list[Episode]:
    """List past episodes of a program for replay, newest first."""
    p, today = _program(program_id), _date.fromisoformat(TODAY)
    days = [today - timedelta(days=n) for n in range(60)]
    aired = [d for d in days if _airs(p[3], d) and f"{d}T{p[4]}" < NOW]
    return [pick(_episode(p, d), Episode) for d in aired[:limit]]


def get_episode(episode_id: str) -> EpisodeDetail:
    """Get one episode with its news segments, their start times and summaries."""
    program_id, _, day = episode_id.partition("-")
    p = _program(program_id)
    if episode_id not in {e["id"] for e in list_episodes(program_id, 60)}:
        raise ValueError(f"unknown episode_id: {episode_id}")
    return _episode(p, _date.fromisoformat(day))


def list_disaster_alerts(region: Optional[_Region] = None) -> list[DisasterAlert]:
    """List weather and disaster alerts in effect now, with what to do; region filters by area."""
    return [{"id": f"da{n}", "region": r, "kind": k, "level": v, "message": m, "what_to_do": w,
             "issued_at": f"{TODAY}T0{4 + n}:00", "valid_until": f"{TODAY}T{u}"}
            for n, (r, k, v, m, w, u) in enumerate(_ALERTS, 1) if region in (None, "전국", r)]


def get_alert_settings() -> AlertSettings:
    """Get the user's push alert settings: breaking news, disasters, topics and quiet hours."""
    return dict(state("kbs_news.alerts", _SETTINGS))


@write
def update_alert_settings(breaking: Optional[bool] = None, disaster: Optional[bool] = None,
                          disaster_region: Optional[_Region] = None, topics: Optional[list[_Topic]] = None,
                          quiet_start_at: Optional[str] = None, quiet_end_at: Optional[str] = None) -> Receipt:
    """Change push alert settings; only the given ones change, and topics replaces the whole list."""
    s = state("kbs_news.alerts", _SETTINGS)
    change(s, breaking=breaking, disaster=disaster, disaster_region=disaster_region, topics=topics,
           quiet_start_at=quiet_start_at, quiet_end_at=quiet_end_at)
    return receipt("alerts", f"알림 설정: 속보 {'켬' if s['breaking'] else '끔'}, 재난 {'켬' if s['disaster'] else '끔'}({s['disaster_region']}), "
                   f"관심 분야 {', '.join(s['topics']) or '없음'}, 방해 금지 {s['quiet_start_at']}~{s['quiet_end_at']}")


@write
def send_news_tip(title: str, text: str, location: str = "", is_anonymous: bool = True) -> Receipt:
    """Send a news tip (제보) to the KBS newsroom."""
    if not title.strip() or not text.strip():
        raise ValueError("a news tip needs a title and text")
    tid = new_id("tip")
    state("kbs_news.tips", _TIPS).insert(0, {"id": tid, "title": title, "text": text, "location": location,
                                             "is_anonymous": is_anonymous, "status": "접수", "sent_at": NOW})
    return receipt("tip", f"제보 접수: {title}{' (익명)' if is_anonymous else ''}", id=tid)


def list_news_tips() -> list[NewsTip]:
    """List news tips the user sent and their status, newest first."""
    return list(state("kbs_news.tips", _TIPS))


@write
def cancel_news_tip(tip_id: str) -> Receipt:
    """Withdraw a news tip that has not been broadcast yet."""
    tip = by_id(state("kbs_news.tips", _TIPS), tip_id, "tip_id")
    if tip["status"] in ("방송됨", "취소"):
        raise ValueError(f"tip is {tip['status']}")
    tip["status"] = "취소"
    return receipt("tip", f"제보 취소: {tip['title']}", id=tip_id)
