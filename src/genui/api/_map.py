"""Shared by the map apps: geocoding of any place name, distances, driving times and a small Seoul subway graph."""
from __future__ import annotations

import heapq
import math
from datetime import datetime, timedelta
from typing import Literal, NamedTuple, Optional, TypedDict

from . import catchtable, cgv, mcdonalds, starbucks, visitseoul
from ._core import CONTACTS, NOW, USER, rng

NOW_TIME = NOW[11:]


class Leg(TypedDict):
    mode: Literal["walk", "subway", "transfer", "bus", "train", "flight", "car", "bike"]
    line: str       # "2호선", bus number, or "" when walking
    direction: str  # "이대 방면", or ""
    start: str
    end: str
    stops: int
    minutes: int


# Korean name | other names | lat | lng. Subway stations have no "역" here except 서울역.
_PLACES = """인천국제공항|Incheon International Airport,Incheon Airport,인천공항,ICN|37.4477|126.4525
코엑스|COEX,COEX Mall|37.5116|127.0590
롯데월드타워|Lotte World Tower,Lotte Tower,롯데타워|37.5126|127.1025
롯데월드|Lotte World|37.5111|127.0982
N서울타워|N Seoul Tower,Namsan Tower,남산타워|37.5512|126.9882
경복궁|Gyeongbokgung Palace,Gyeongbokgung|37.5796|126.9770
여의도한강공원|Yeouido Hangang Park,Han River Park,한강공원,한강|37.5284|126.9327
학교|School,서울 서대문구 연세로 50|37.5652|126.9385
연세대학교|Yonsei University,연세대|37.5658|126.9386
홍익대학교|Hongik University|37.5515|126.9249
서울대학교|Seoul National University,SNU,서울대|37.4599|126.9519
올림픽공원|Olympic Park|37.5207|127.1215
DDP|Dongdaemun Design Plaza,동대문디자인플라자|37.5665|127.0092
부산|Busan|35.1152|129.0415
대구|Daegu|35.8794|128.6285
대전|Daejeon|36.3323|127.4342
광주|Gwangju|35.1376|126.7934
강릉|Gangneung|37.7637|128.8996
경주|Gyeongju|35.8562|129.2247
전주|Jeonju|35.8498|127.1618
제주|Jeju,제주공항,제주도,Jeju Airport,Jeju Island|33.5070|126.4927"""
_STATIONS = """서울역|Seoul|37.5547|126.9707
시청|City Hall|37.5657|126.9769
을지로입구|Euljiro 1-ga|37.5660|126.9822
동대문역사문화공원|Dongdaemun History & Culture Park|37.5651|127.0079
왕십리|Wangsimni|37.5613|127.0371
성수|Seongsu|37.5446|127.0560
건대입구|Konkuk University,건대|37.5404|127.0692
잠실|Jamsil|37.5133|127.1001
삼성|Samseong|37.5088|127.0631
선릉|Seolleung|37.5045|127.0490
역삼|Yeoksam|37.5007|127.0365
강남|Gangnam|37.4979|127.0276
교대|Seoul National University of Education|37.4934|127.0142
사당|Sadang|37.4766|126.9816
서울대입구|Seoul National University Entrance|37.4812|126.9527
신림|Sillim|37.4842|126.9297
신도림|Sindorim|37.5088|126.8912
합정|Hapjeong|37.5496|126.9139
홍대입구|Hongik University Entrance,Hongdae,홍대|37.5572|126.9245
신촌|Sinchon|37.5552|126.9369
이대|Ewha Womans University,Ewha|37.5568|126.9460
아현|Ahyeon|37.5574|126.9561
충정로|Chungjeongno|37.5599|126.9645
종각|Jonggak|37.5702|126.9831
종로3가|Jongno 3-ga|37.5716|126.9919
동대문|Dongdaemun|37.5714|127.0098
용산|Yongsan|37.5299|126.9648
청량리|Cheongnyangni|37.5802|127.0469
노량진|Noryangjin|37.5142|126.9423
영등포|Yeongdeungpo|37.5156|126.9076
부평|Bupyeong|37.4895|126.7245
인천|Incheon|37.4766|126.6169
수원|Suwon|37.2660|127.0000
안국|Anguk|37.5765|126.9855
압구정|Apgujeong|37.5263|127.0284
신사|Sinsa|37.5163|127.0203
고속터미널|Express Bus Terminal|37.5049|127.0049
양재|Yangjae|37.4843|127.0344
수서|Suseo|37.4873|127.1018
혜화|Hyehwa|37.5822|127.0019
명동|Myeongdong,Myeong-dong|37.5610|126.9864
이태원|Itaewon|37.5345|126.9946
망원|Mangwon|37.5560|126.9101
월드컵경기장|World Cup Stadium|37.5695|126.8993
디지털미디어시티|Digital Media City,DMC|37.5767|126.9007
여의도|Yeouido|37.5217|126.9243
여의나루|Yeouinaru|37.5271|126.9329
공덕|Gongdeok|37.5443|126.9516
서강대|Sogang University|37.5522|126.9353
광화문|Gwanghwamun|37.5716|126.9765
경복궁|Gyeongbokgung|37.5758|126.9735
목동|Mokdong|37.5261|126.8645
발산|Balsan|37.5585|126.8376
천호|Cheonho|37.5386|127.1236
신논현|Sinnonhyeon|37.5046|127.0251
봉은사|Bongeunsa|37.5142|127.0602
김포공항|Gimpo International Airport,Gimpo Airport|37.5625|126.8014
서울숲|Seoul Forest|37.5436|127.0446
노원|Nowon|37.6552|127.0613
판교|Pangyo|37.3948|127.1112
인천공항1터미널|Incheon Airport Terminal 1|37.4475|126.4523
인천공항2터미널|Incheon Airport Terminal 2|37.4688|126.4334"""
_GU = """종로구 Jongno-gu 37.5735 126.9790|중구 Jung-gu 37.5600 126.9850|용산구 Yongsan-gu 37.5326 126.9905
성동구 Seongdong-gu 37.5634 127.0369|광진구 Gwangjin-gu 37.5385 127.0823|동대문구 Dongdaemun-gu 37.5744 127.0396
중랑구 Jungnang-gu 37.6063 127.0925|성북구 Seongbuk-gu 37.5894 127.0167|강북구 Gangbuk-gu 37.6396 127.0257
도봉구 Dobong-gu 37.6688 127.0471|노원구 Nowon-gu 37.6542 127.0568|은평구 Eunpyeong-gu 37.6027 126.9291
서대문구 Seodaemun-gu 37.5791 126.9368|마포구 Mapo-gu 37.5563 126.9236|양천구 Yangcheon-gu 37.5170 126.8666
강서구 Gangseo-gu 37.5509 126.8495|구로구 Guro-gu 37.4955 126.8877|금천구 Geumcheon-gu 37.4569 126.8955
영등포구 Yeongdeungpo-gu 37.5264 126.8963|동작구 Dongjak-gu 37.5124 126.9393|관악구 Gwanak-gu 37.4784 126.9516
서초구 Seocho-gu 37.4850 127.0150|강남구 Gangnam-gu 37.5072 127.0473|송파구 Songpa-gu 37.5145 127.1059
강동구 Gangdong-gu 37.5301 127.1238"""
_EN = {  # English names of places that other apps return
    "온기식당": "Ongi Sikdang", "파스타공방": "Pasta Gongbang", "스시마루": "Sushi Maru", "우동한그릇": "Udon Hangeureut", "타코정류장": "Taco Jeongnyujang",
    "초록부엌": "Chorok Kitchen", "연남화로": "Yeonnam Hwaro", "CGV 강남": "CGV Gangnam", "CGV 홍대": "CGV Hongdae", "CGV 신촌아트레온": "CGV Sinchon Artreon",
    "CGV 용산아이파크몰": "CGV Yongsan I'Park Mall", "강남 스트라이크 볼링장": "Gangnam Strike Bowling", "홍대 방탈출 미로": "Hongdae Escape Room Miro",
    "연남 도자기 공방": "Yeonnam Pottery Studio", "강남 빛 전시관": "Gangnam Light Gallery", "경의선숲길 산책": "Gyeongui Line Forest Park",
    "서울광장 스케이트장": "Seoul Plaza Ice Rink", "한강 자전거 대여": "Han River Bike Rental", "스타벅스 신촌점": "Starbucks Sinchon",
    "스타벅스 이대점": "Starbucks Ewha", "스타벅스 홍대입구점": "Starbucks Hongdae", "스타벅스 서울역점": "Starbucks Seoul Station", "스타벅스 강남점": "Starbucks Gangnam",
    "스타벅스 망원DT점": "Starbucks Mangwon DT", "국립중앙박물관": "National Museum of Korea", "북촌한옥마을": "Bukchon Hanok Village",
    "청계천 겨울 등불 축제": "Cheonggyecheon Winter Lantern Festival", "광화문 겨울 마켓": "Gwanghwamun Winter Market", "강남 겨울 책 잔치": "Gangnam Winter Book Fair",
    "홍대 인디 음악의 밤": "Hongdae Indie Music Night", "북촌 전통 놀이 체험": "Bukchon Traditional Games", "한강 새해맞이 불빛 쇼": "Han River New Year Light Show",
    "설맞이 한옥 마당": "Lunar New Year Hanok Yard", "맥도날드 신촌점": "McDonald's Sinchon", "맥도날드 홍대점": "McDonald's Hongdae",
    "맥도날드 합정DT점": "McDonald's Hapjeong DT", "맥도날드 서울역점": "McDonald's Seoul Station", "맥도날드 강남점": "McDonald's Gangnam",
}
# Consecutive stations; a line may have branches. 2호선 is a loop, listed clockwise (내선순환).
_LINES = {
    "1호선": ["도봉산 도봉 방학 창동 녹천 월계 광운대 석계 신이문 외대앞 회기 청량리 제기동 신설동 동묘앞 동대문 종로5가 종로3가 종각 시청 서울역 남영 용산 노량진 대방 신길 영등포 신도림 구로 " + b for b in (
        "구일 개봉 오류동 온수 역곡 소사 부천 중동 송내 부개 부평 백운 동암 간석 주안 도화 제물포 도원 동인천 인천",
        "가산디지털단지 독산 금천구청 석수 관악 안양 명학 금정 군포 당정 의왕 성균관대 화서 수원")],
    "2호선": ["시청 을지로입구 을지로3가 을지로4가 동대문역사문화공원 신당 상왕십리 왕십리 한양대 뚝섬 성수 건대입구 구의 강변 잠실나루 잠실 잠실새내 종합운동장 삼성 선릉 역삼 강남 교대 서초 방배 사당 낙성대 서울대입구 봉천 신림 신대방 구로디지털단지 대림 신도림 문래 영등포구청 당산 합정 홍대입구 신촌 이대 아현 충정로 시청"],
    "3호선": ["구파발 연신내 불광 녹번 홍제 무악재 독립문 경복궁 안국 종로3가 을지로3가 충무로 동대입구 약수 금호 옥수 압구정 신사 잠원 고속터미널 교대 남부터미널 양재 매봉 도곡 대치 학여울 대청 일원 수서 가락시장 경찰병원 오금"],
    "4호선": ["노원 창동 쌍문 수유 미아 미아사거리 길음 성신여대입구 한성대입구 혜화 동대문 동대문역사문화공원 충무로 명동 회현 서울역 숙대입구 삼각지 신용산 이촌 동작 총신대입구 사당"],
    "5호선": ["김포공항 송정 마곡 발산 우장산 화곡 까치산 신정 목동 오목교 양평 영등포구청 영등포시장 신길 여의도 여의나루 마포 공덕 애오개 충정로 서대문 광화문 종로3가 을지로4가 동대문역사문화공원 청구 신금호 행당 왕십리 마장 답십리 장한평 군자 아차산 광나루 천호 강동"],
    "6호선": ["디지털미디어시티 월드컵경기장 마포구청 망원 합정 상수 광흥창 대흥 공덕 효창공원앞 삼각지 녹사평 이태원 한강진 버티고개 약수 청구 신당 동묘앞 창신 보문 안암 고려대 월곡 상월곡 돌곶이 석계"],
    "7호선": ["노원 중계 하계 공릉 태릉입구 먹골 중화 상봉 면목 사가정 용마산 중곡 군자 어린이대공원 건대입구 자양 청담 강남구청 학동 논현 반포 고속터미널 내방 총신대입구 남성 숭실대입구 상도 장승배기 신대방삼거리 보라매 신풍 대림 남구로 가산디지털단지 철산 광명사거리 천왕 온수"],
    "8호선": ["천호 강동구청 몽촌토성 잠실 석촌 송파 가락시장 문정 장지 복정"],
    "9호선": ["김포공항 공항시장 신방화 마곡나루 양천향교 가양 증미 등촌 염창 신목동 선유도 당산 국회의사당 여의도 샛강 노량진 노들 흑석 동작 구반포 신반포 고속터미널 사평 신논현 언주 선정릉 삼성중앙 봉은사 종합운동장 삼전 석촌고분 석촌 송파나루 한성백제 올림픽공원"],
    "공항철도": ["서울역 공덕 홍대입구 디지털미디어시티 마곡나루 김포공항 계양 검암 청라국제도시 영종 운서 공항화물청사 인천공항1터미널 인천공항2터미널"],
    "경의중앙선": ["디지털미디어시티 가좌 홍대입구 서강대 공덕 효창공원앞 용산 이촌 서빙고 한남 옥수 응봉 왕십리 청량리 회기 중랑 상봉"],
    "수인분당선": ["왕십리 서울숲 압구정로데오 강남구청 선정릉 선릉 한티 도곡 구룡 개포동 대모산입구 수서 복정 가천대 태평 모란 야탑 이매 서현 수내 정자"],
    "신분당선": ["신사 논현 신논현 강남 양재 양재시민의숲 청계산입구 판교 정자"],
}
LINES = {line: [b.split() for b in branches] for line, branches in _LINES.items()}
LINES_EN = {"공항철도": "Airport Railroad", "경의중앙선": "Gyeongui-Jungang Line", "수인분당선": "Suin-Bundang Line", "신분당선": "Shinbundang Line"}
TRANSFERS_EN = dict(zip(  # transfer stations that have no row in _STATIONS
    "동작 온수 창동 신당 효창공원앞 영등포구청 논현 을지로4가 을지로3가 옥수 도곡 가락시장 종합운동장 신길 상봉 당산 청구 정자 약수 복정 총신대입구 석계 군자 마곡나루 대림 충무로 삼각지 석촌 이촌 강남구청 동묘앞 회기 가산디지털단지 선정릉".split(),
    """Dongjak,Onsu,Changdong,Sindang,Hyochang Park,Yeongdeungpo-gu Office,Nonhyeon,Euljiro 4-ga,Euljiro 3-ga,Oksu,Dogok,Garak Market,Sports Complex,Singil,Sangbong,Dangsan,Cheonggu,Jeongja,Yaksu,Bokjeong,Chongshin University,Seokgye,Gunja,Magongnaru,Daerim,Chungmuro,Samgakji,Seokchon,Ichon,Gangnam-gu Office,Dongmyo,Hoegi,Gasan Digital Complex,Seonjeongneung""".split(",")))
_STOP_MINUTES = {"공항철도": 5, "신분당선": 3}


def _key(s: str) -> str:
    return "".join(s.lower().split())


def _base(s: str) -> str:
    k = _key(s)
    k = k[:-7] if k.endswith("station") else k[:-1] if k.endswith("역") else k
    return k or _key(s)


def _rows(text):
    for row in text.splitlines():
        ko, en, lat, lng = row.split("|")
        yield ko, en.split(","), float(lat), float(lng)


def station_label(ko: str) -> str:
    return ko if ko.endswith("역") else ko + "역"


STATIONS = {ko: (ens[0] + " Station", lat, lng) for ko, ens, lat, lng in _rows(_STATIONS)}
_EXACT, _FULL = {}, {}  # lookup tables: normalized name -> (Korean name, English name, lat, lng)
for _ko, _ens, _la, _ln in _rows(_STATIONS):
    for _n in [_ko, *_ens]:
        _hit = (station_label(_ko), _ens[0] + " Station", _la, _ln)
        _EXACT[_base(_n)] = _hit
        _FULL[_key(station_label(_n) if _n == _ko else _n + "station")] = _hit
for _ko, _ens, _la, _ln in _rows(_PLACES):
    for _n in [_ko, *_ens]:
        _FULL[_key(_n)] = (_ko, _ens[0], _la, _ln)
        _EXACT.setdefault(_base(_n), _FULL[_key(_n)])
OTHER = {}  # places of other apps by name
for _p in catchtable.search_restaurants() + cgv.search_theaters() + visitseoul.search_activities() + starbucks.search_stores() + mcdonalds.search_stores() + visitseoul.list_events():
    for _n in (_p["name"], _EN.get(_p["name"], _p["name"])):
        _FULL.setdefault(_key(_n), (_p["name"], _EN.get(_p["name"], _p["name"]), _p["lat"], _p["lng"]))  # places named by other apps
    OTHER.setdefault(_p["name"], _p)
_AREAS = {g.split()[0]: tuple(map(float, g.split()[2:])) for g in _GU.replace("\n", "|").split("|")}
_AREAS_EN = {g.split()[0]: g.split()[1] for g in _GU.replace("\n", "|").split("|")}


def known(text: str):
    """Known place for a name, or None."""
    return _FULL.get(_key(text)) or _EXACT.get(_base(text))


def locate(text: str, lat: Optional[float] = None, lng: Optional[float] = None):
    """(Korean name, English name, lat, lng) for any place name or address; unknown names get a stable point near the user."""
    text = text.strip()
    if not text:
        raise ValueError("place name is empty")
    if lat is not None and lng is not None:
        return text, text, lat, lng
    k = _key(text)
    if k in ("현재위치", "내위치", "집", "here", "home", "currentlocation", "mylocation", _key(USER["home"])):
        return "현재 위치", "Current location", USER["lat"], USER["lng"]
    if known(text):
        return known(text)
    inside = [n for n in _FULL if len(n) >= 3 and n in k] or [
        n for n in _EXACT if n not in ("서울", "seoul") and (k.startswith(n) or k.endswith(n + "점") or n != "학교" and k.endswith(n))]
    if inside:
        near = (_FULL.get(max(inside, key=len)) or _EXACT[max(inside, key=len)])[2:]
    else:
        near = next((c for g, c in _AREAS.items() if g in k or _AREAS_EN[g].lower() in k), None)
    r, spread = rng("place", k), 0.004 if near else 0.04
    la, ln = near or (USER["lat"], USER["lng"])
    return text, text, round(la + r.uniform(-spread, spread), 4), round(ln + r.uniform(-spread, spread), 4)


def meters(a, b) -> int:
    """Straight-line distance between two (lat, lng) pairs."""
    return round(math.hypot((a[0] - b[0]) * 111000, (a[1] - b[1]) * 111000 * math.cos(math.radians(a[0]))))


def walk(a, b):
    """(meters, minutes) on foot."""
    m = round(meters(a, b) * 1.25 / 10) * 10
    return m, walk_minutes(m)


def walk_minutes(m: int) -> int:
    return max(1, math.ceil(m / 67))


def area(lat: float, lng: float) -> str:
    """District of a point, e.g. "서울 강남구"; nearest known place outside Seoul."""
    gu = min(_AREAS, key=lambda g: meters((lat, lng), _AREAS[g]))
    if meters((lat, lng), _AREAS[gu]) < 9000:
        return f"서울 {gu}"
    return min(_FULL.values(), key=lambda p: meters((lat, lng), p[2:]))[0]


def later(time: str, minutes: int) -> str:
    return (datetime.strptime(time, "%H:%M") + timedelta(minutes=minutes)).strftime("%H:%M")


def over_sea(a, b) -> bool:
    return (a[0] < 34) != (b[0] < 34)  # 제주


def drive(a, b, time: str):
    """(km, minutes, traffic) by car, slower in rush hour."""
    if over_sea(a, b):
        raise ValueError("no road between Jeju and the mainland")
    km = round(max(0.1, meters(a, b) * 1.3 / 1000), 1)
    hour = int(later(time, 0)[:2])
    rush = hour in (7, 8, 17, 18, 19)
    slow = 0.6 if rush else 1.1 if hour in (22, 23, 0, 1, 2, 3, 4, 5) else 0.9
    return km, max(1, round(km / (min(85, 20 + km) * slow) * 60)), "정체" if rush else "원활" if slow > 1 else "서행"


def station(text: str) -> str:
    """Station name as used in LINES; unknown station -> ValueError."""
    names = {s for bs in LINES.values() for b in bs for s in b}
    hit = _EXACT.get(_base(text))
    for n in (text.strip(), text.strip()[:-1] if text.strip().endswith("역") else "", *((hit[0], hit[0][:-1]) if hit else ())):
        if n in names:
            return n
    for ko, en in TRANSFERS_EN.items():
        if _base(en) == _base(text):
            return ko
    raise ValueError(f"unknown station: {text}")


def directions(name: str):
    """{(line, next station): [terminals]} for a station."""
    out = {}
    for line, branches in LINES.items():
        for b in branches:
            for seq, loop in ((b, "내선순환"), (b[::-1], "외선순환")):
                if name in seq[:-1]:
                    ends = out.setdefault((line, seq[seq.index(name) + 1]), [])
                    end = loop if seq[0] == seq[-1] else seq[-1]
                    if end not in ends:
                        ends.append(end)
    return out


_NEXT = {n: list(directions(n)) for n in {s for bs in LINES.values() for b in bs for s in b}}


def ride(a: str, b: str, banned=frozenset()):
    """Fastest subway path as (minutes, [(station, line), ...]); a transfer costs 4 minutes."""
    heap, seen = [(0, [(a, line)]) for line in sorted({ln for ln, _ in _NEXT[a]})], set()
    while heap:
        cost, path = heapq.heappop(heap)
        name, line = path[-1]
        if name == b:
            return cost, path
        if (name, line) in seen:
            continue
        seen.add((name, line))
        for ln, nxt in _NEXT[name]:
            if {name, nxt} != banned:
                extra = 0 if ln == line else 4
                step = [(name, ln), (nxt, ln)] if extra else [(nxt, ln)]
                if len(path) > 1 or not extra:
                    heapq.heappush(heap, (cost + extra + _STOP_MINUTES.get(ln, 2), path + step))
    return None


def station_routes(s: str, e: str) -> list[list[Leg]]:
    """Up to 3 subway routes between two stations of LINES, fastest first."""
    best = ride(s, e)
    stops = [n for n, _ in best[1]]
    rides = [best] + [r for r in (ride(s, e, {x, y}) for x, y in zip(stops, stops[1:]) if x != y) if r]
    routes, used = [], set()
    for cost, path in sorted(rides, key=lambda r: r[0]):
        legs = []
        for (n0, l0), (n1, l1) in zip(path, path[1:]):
            if n0 == n1:
                legs.append(leg("transfer", station_label(n0), station_label(n0), 4))
            elif legs and legs[-1]["mode"] == "subway":
                legs[-1].update(end=station_label(n1), stops=legs[-1]["stops"] + 1, minutes=legs[-1]["minutes"] + _STOP_MINUTES.get(l1, 2))
            else:
                legs.append(leg("subway", station_label(n0), station_label(n1), _STOP_MINUTES.get(l1, 2), l1, f"{n1} 방면", 1))
        lines = tuple(x["line"] for x in legs if x["line"])
        if lines not in used and cost <= best[0] * 1.6 + 5:
            used.add(lines)
            routes.append(legs)
    return routes[:3]


def subway_routes(a, b) -> list[list[Leg]]:
    """Up to 3 subway routes between two located places, fastest first; [] when no station is near."""
    (s, dist_s), (e, dist_e) = (min(((n, meters(p[2:], v[1:])) for n, v in STATIONS.items()), key=lambda x: x[1]) for p in (a, b))
    if s == e or max(dist_s, dist_e) > 5000:
        return []
    first = [leg("walk", a[0], station_label(s), walk(a[2:], STATIONS[s][1:])[1])] if dist_s > 40 else []
    last = [leg("walk", station_label(e), b[0], walk(b[2:], STATIONS[e][1:])[1])] if dist_e > 40 else []
    return [first + legs + last for legs in station_routes(s, e)]


def subway_km(legs: list[Leg]) -> float:
    return round(sum(x["minutes"] * (1.0 if x["line"] == "공항철도" else 0.55) for x in legs if x["mode"] == "subway"), 1)


def subway_fare(legs: list[Leg]) -> int:
    """1,550 won up to 10 km, then 100 won per 5 km."""
    return 1550 + max(0, math.ceil((subway_km(legs) - 10) / 5)) * 100


def leg(mode, start, end, minutes, line="", direction="", stops=0) -> Leg:
    return {"mode": mode, "line": line, "direction": direction, "start": start, "end": end, "stops": stops, "minutes": minutes}


def bus_routes(a, b) -> list[list[Leg]]:
    """Two direct bus routes between two located places."""
    km, r = meters(a[2:], b[2:]) * 1.3 / 1000, rng("bus", a[0], b[0])
    return [[leg("walk", a[0], f"{a[0]} 정류장", r.randint(2, 6)),
             leg("bus", f"{a[0]} 정류장", f"{b[0]} 정류장", round(km * 3.2) + r.randint(3, 8), str(number), f"{b[0]} 방면", max(1, round(km * 1.8))),
             leg("walk", f"{b[0]} 정류장", b[0], r.randint(1, 5))] for number in r.sample(range(101, 780), 2)]


def transit_routes(a, b) -> list[list[Leg]]:
    """Subway and bus routes, or KTX / flight for long trips, fastest first; just a walk when close."""
    far = meters(a[2:], b[2:])
    if far < 700:
        return [[leg("walk", a[0], b[0], walk(a[2:], b[2:])[1])]]
    if far < 60000:
        return sorted(subway_routes(a, b) + bus_routes(a, b), key=lambda legs: sum(x["minutes"] for x in legs))
    if over_sea(a[2:], b[2:]):
        return [[leg("flight", f"{a[0]} 인근 공항", f"{b[0]} 인근 공항", 40 + round(far / 10000), "국내선"), leg("bus", f"{b[0]} 인근 공항", b[0], 20, "공항버스")]]
    return [[leg("train", f"{a[0]} 인근 KTX역", f"{b[0]} 인근 KTX역", round(far / 2300), "KTX"), leg("bus", f"{b[0]} 인근 KTX역", b[0], 15, "시내버스")]]


class Spot(NamedTuple):
    name: str
    en: str
    category: str
    address: str
    lat: float
    lng: float


# category | English | search words | opens | closes | names (Korean=English) of made-up places
_KIND_ROWS = """카페|Cafe|카페,커피,cafe,coffee|08:00|22:00|블루도어 카페=Blue Door Cafe,모닝빈=Morning Bean,종이컵 커피=Paper Cup Coffee,느린식탁 카페=Slow Table Cafe
음식점|Restaurant|음식점,식당,맛집,밥집,점심,저녁,restaurant,food,lunch,dinner|10:00|21:30|든든한밥상=Seoul Kitchen Table,작은국수집=Little Noodle House,정원비빔밥=Garden Bibimbap,그릴24=Grill 24
약국|Pharmacy|약국,pharmacy,drugstore|09:00|19:00|온누리 약국=Onnuri Pharmacy,중앙 약국=Central Pharmacy,좋은하루 약국=Good Day Pharmacy
편의점|Convenience store|편의점,convenience|00:00|24:00|낮밤마트=Day & Night Mart,퀵스톱24=Quick Stop 24,모퉁이마트=Corner Mart
병원|Hospital|병원,의원,내과,hospital,clinic,doctor|09:00|18:00|밝은가족의원=Bright Family Clinic,시민종합병원=City General Hospital
치과|Dentist|치과,dentist,dental|09:00|18:00|하얀이 치과=White Smile Dental,바른미소 치과=Straight Smile Dental
은행|ATM|은행,atm,bank|00:00|24:00|큰길은행 ATM=Main Street Bank ATM,역앞 ATM 코너=Station ATM Corner,도시은행 ATM=City Bank ATM
공원|Park|공원,산책,park|00:00|24:00|물가공원=Riverside Park,단풍공원=Maple Park,어린이정원=Children's Garden
미용실|Hair salon|미용실,헤어,머리,salon,haircut|10:00|20:00|봄날헤어=Spring Day Hair,가위소리=Scissor Sound,결 헤어=Gyeol Hair
스터디카페|Study cafe|스터디카페,독서실,study|00:00|24:00|집중스터디카페=Focus Study Cafe,조용한책상=Quiet Desk,열공스터디카페=Deep Work Study Cafe
서점|Bookstore|서점,책방,bookstore,books|10:00|21:00|책갈피서점=Bookmark Books,한쪽책방=One Page Books
도서관|Library|도서관,library|09:00|20:00|구립중앙도서관=District Central Library,햇살도서관=Sunlight Library
빵집|Bakery|빵집,베이커리,빵,bakery|08:00|21:00|아침빵집=Morning Loaf,구름베이커리=Cloud Bakery
마트|Supermarket|마트,슈퍼,장보기,supermarket,grocery|09:00|23:00|싱싱마트=Fresh Mart,우리동네마트=Our Town Market
헬스장|Gym|헬스장,헬스,gym,fitness|06:00|23:00|튼튼짐=Sturdy Gym,매일운동=Everyday Fitness
호텔|Hotel|호텔,숙소,hotel,hostel|00:00|24:00|편한밤호텔=Good Night Hotel,정거장호스텔=Stopover Hostel
노래방|Karaoke|노래방,코인노래방,karaoke|12:00|24:00|한곡코인노래방=One Song Karaoke,별빛노래방=Starlight Karaoke
화장실|Restroom|화장실,restroom,toilet|06:00|23:00|공중화장실=Public Restroom,개방화장실=Open Restroom
주차장|Parking|주차장,주차,parking|00:00|24:00|공영주차장=Public Parking,타워주차장=Parking Tower
주유소|Gas station|주유소,주유,gas,fuel|00:00|24:00|푸른주유소=Green Gas Station,한길주유소=Main Road Gas Station,알뜰주유소=Saver Gas Station,셀프주유소=Self Gas Station"""
KINDS = {}
for _row in _KIND_ROWS.splitlines():
    _c, _e, _w, _o, _cl, _ns = _row.split("|")
    KINDS[_c] = (_e, _w.split(","), _o, _cl, [tuple(n.split("=")) for n in _ns.split(",")])
_ROADS = [("중앙로", "Jungang-ro"), ("공원로", "Gongwon-ro"), ("시장길", "Sijang-gil"), ("벚꽃길", "Beotkkot-gil"), ("은행나무로", "Eunhaengnamu-ro")]
CUISINES = {"한식": "Korean restaurant", "양식": "Western restaurant", "일식": "Japanese restaurant", "멕시칸": "Mexican restaurant",
            "채식": "Vegetarian restaurant", "고기구이": "Korean barbecue"}
CATEGORY_EN = {**{c: k[0] for c, k in KINDS.items()}, **CUISINES, "지하철역": "Subway station", "명소": "Landmark", "지역": "City", "학교": "School", "장소": "Place",
               "영화관": "Movie theater", "스포츠": "Sports", "체험": "Activity", "전시": "Exhibition", "역사": "Historic site"}
_CITIES = ("부산", "대구", "대전", "광주", "강릉", "경주", "전주", "제주")
_TRANSIT_WORDS = ("지하철역", "지하철", "subway", "metro")
_FILLER = {"근처", "주변", "가까운", "추천", "내", "near", "nearby", "nearest", "me", "in", "at", "the", "a", "best", "good", "open", "now"}


def _catalog():
    out = {}
    for ko, en, la, ln in _FULL.values():
        p = OTHER.get(ko)
        kind = p["category"] if p else "지역" if ko in _CITIES else "지하철역" if ko.endswith("역") else "명소"
        out[ko] = Spot(ko, en, kind, p["address"] if p else street(ko, la, ln)[0], la, ln)
    out["학교"] = out["학교"]._replace(category="학교", address="서울 서대문구 연세로 50")  # the address other apps use
    return out


def street(name: str, lat: float, lng: float):
    """(Korean address, English address), made up but stable."""
    r, where = rng("street", name), area(lat, lng)
    (ko, en), n = r.choice(_ROADS), r.randint(3, 299)
    if where.startswith("서울 "):
        return f"{where} {ko} {n}", f"{n} {en}, {_AREAS_EN[where[3:]]}, Seoul"
    return f"{where} {ko} {n}", f"{n} {en}, {_FULL[_key(where)][1]}"


CATALOG = _catalog()


def category_en(s: Spot) -> str:
    return CATEGORY_EN.get(s.category, "Event")


def address_en(s: Spot) -> str:
    if s.name in OTHER:  # its real address is Korean: give the district only
        return f"{_AREAS_EN.get(area(s.lat, s.lng)[3:], 'Seoul')}, Seoul"
    return street(s.name, s.lat, s.lng)[1]


def _short(ko: str, english: bool) -> str:
    """Area name used in branch names: 신촌역 -> 신촌 / Sinchon."""
    if ko == "서울역":
        return "Seoul Station" if english else ko
    if not english:
        return ko[:-1] if ko.endswith("역") else ko
    aliases = [e for k, ens, _, _ in [*_rows(_STATIONS), *_rows(_PLACES)] if station_label(k) == ko or k == ko for e in ens if e.isascii()]
    return min(aliases, key=len) if aliases else CATALOG[ko].en


def spot(name: str) -> Spot:
    """A place by the name that search_spots returned; unknown name -> ValueError."""
    hit, k = known(name), _key(name)
    if hit:
        return CATALOG[hit[0]]
    if not any(n not in ("서울", "seoul") and k.endswith((n, n + "점")) for n in [*_EXACT, "서울역", "seoulstation"]):
        raise ValueError(f"unknown place: {name}")
    kind = next((c for c, v in KINDS.items() if any(k.startswith(_key(n)) for pair in v[4] for n in pair)), "장소")
    _, _, la, ln = locate(name)
    return Spot(name, name, kind, street(name, la, ln)[0 if not name.isascii() else 1], la, ln)


def _text(s: Spot) -> str:
    return _key(s.name + s.en + s.category + category_en(s))


def _kind_of(words: list[str]):
    """(category, word) for the longest category word in a query."""
    hits = [(len(w), c, t) for t in words for c, v in KINDS.items() for w in v[1]
            if (t.rstrip("s") == w.rstrip("s") if w.isascii() else w in t)]
    return max(hits)[1:] if hits else (None, None)


def search_spots(query: str, near: str, english: bool = False) -> list[tuple[Spot, int]]:
    """Places by name, brand or category with walking meters from `near`, nearest first. "강남역 맛집" also works."""
    if not query.strip():
        raise ValueError("query is empty")
    if known(query):
        s = CATALOG[known(query)[0]]
        return [(s, walk(locate(near)[2:], (s.lat, s.lng))[0])]
    words, everywhere = [w for w in query.lower().split() if w not in _FILLER] or [query.lower()], near in ("현재 위치", "current location")
    transit = any(w in t for t in words for w in _TRANSIT_WORDS) or words == ["station"]
    kind, kind_word = (None, None) if transit else _kind_of(words)
    spans = [(i, j) for i in range(len(words)) for j in range(len(words), i, -1) if j - i < len(words) and kind_word not in words[i:j]]
    at = next(((i, j) for i, j in sorted(spans, key=lambda x: (x[0] - x[1], -x[0])) if known(" ".join(words[i:j]))), None)
    if at and everywhere:  # the query names a place: "cafe near Seoul Station"
        near, everywhere, words = " ".join(words[at[0]:at[1]]), False, words[:at[0]] + words[at[1]:]
    here = locate(near)[2:]
    spots = [(s, walk(here, (s.lat, s.lng))[0]) for s in CATALOG.values()]
    stations = sorted(((_key(s.name), s) for s in CATALOG.values() if s.category == "지하철역" and s.name[:-1] in STATIONS or s.name == "서울역"),
                      key=lambda x: meters(here, (x[1].lat, x[1].lng)))
    anchor = known(near)[0] if known(near) else stations[0][1].name
    if transit:
        found = [x for x in spots if x[0].category == "지하철역"]
        return sorted(found, key=lambda x: x[1])[:6]
    names = []
    if kind:
        group = CUISINES if kind == "음식점" else (kind,)
        rest = [w for w in words if w != kind_word]
        special = [x for x in spots if rest and x[0].category in group and all(w in _text(x[0]) for w in rest) and (everywhere or x[1] < 6000)]  # e.g. "vegetarian restaurant"
        found = special or [x for x in spots if x[0].category in group and x[1] < 4000]
        names = [] if special else [(pair[english], anchor) for pair in KINDS[kind][4]]
    else:
        found = [x for x in spots if all(w in _text(x[0]) for w in words)
                 and (everywhere or x[1] < 6000)]
        if not found:  # a brand we do not know: a branch at the place, or at the three nearest stations
            names = [(" ".join(words).title() if english else " ".join(words), a) for a in ([anchor] if known(near) and not everywhere else [s.name for _, s in stations[:3]])]
    for base, a in names:
        s = spot(f"{base} {_short(a, english)}" if english else f"{base} {_short(a, english)}점")
        found.append((s, walk(here, (s.lat, s.lng))[0]))
    return sorted(found, key=lambda x: x[1])[:10]


DAYS = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]
_OTHER_HOURS = {r["name"]: r for r in [*map(lambda a: visitseoul.get_activity(a["id"]), visitseoul.search_activities()), *map(lambda s: starbucks.get_store(s["id"]), starbucks.search_stores()),
                                       *map(lambda r: catchtable.get_restaurant(r["id"]), catchtable.search_restaurants())]}


def weekday(date: str) -> str:
    return DAYS[datetime.strptime(date, "%Y-%m-%d").weekday()]


def hours(s: Spot):
    """(opens, closes, closed day or "연중무휴", phone) of a place."""
    r, g = _OTHER_HOURS.get(s.name, {}), rng("hours", s.name)
    phone = r.get("phone") or f"02-000-{g.randint(1000, 9999)}"
    if r:
        closed = r.get("closed_on") or r.get("closed_weekday") or "연중무휴"
        return r["open_time"], r.get("close_time") or r["open_until"], closed + "요일" if len(closed) == 1 else closed, phone
    if s.category in KINDS:
        o, c = KINDS[s.category][2:4]
    else:
        o, c = {"지하철역": ("05:30", "24:00"), "명소": ("09:00", "18:00"), "지역": ("00:00", "24:00"), "영화관": ("09:00", "24:00"), "역사": ("09:00", "18:00")}.get(s.category, ("10:00", "20:00"))
    rests = s.category in ("음식점", "미용실", "서점", "도서관", "전시", "체험", "빵집")
    return o, c, g.choice(DAYS[:1] + DAYS[6:] + ["연중무휴"]) if rests else "연중무휴", phone


def is_open(s: Spot, date: str = NOW[:10], time: str = NOW_TIME) -> bool:
    o, c, closed, _ = hours(s)
    return closed != weekday(date) and o <= time < c


def nearest_station(lat: float, lng: float):
    """(Korean label, English name, walking meters, minutes) of the nearest station."""
    n, (en, la, ln) = min(STATIONS.items(), key=lambda x: meters((lat, lng), x[1][1:]))
    return (station_label(n), en, *walk((lat, lng), (la, ln)))


def friend(contact: str) -> str:
    """A contact's name; unknown contact -> ValueError."""
    for c in CONTACTS:
        if c.lower() == contact.strip().lower():
            return c
    raise ValueError(f"unknown contact: {contact}; known: {', '.join(CONTACTS)}")


def find(rows: list, item_id: str) -> dict:
    for row in rows:
        if row["id"] == item_id:
            return row
    raise ValueError(f"unknown id: {item_id}")


def future(date: str, time: str) -> str:
    """"YYYY-MM-DDTHH:MM" for a valid moment from now on; the past -> ValueError."""
    at = datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M").strftime("%Y-%m-%dT%H:%M")
    if at < NOW:
        raise ValueError(f"{date} {time} is in the past")
    return at


def stars(rating: int, text: str) -> None:
    if not 1 <= rating <= 5 or not text.strip():
        raise ValueError("a review needs a rating of 1-5 and text")
