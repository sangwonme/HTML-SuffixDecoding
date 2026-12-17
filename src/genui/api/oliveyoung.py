"""올리브영: beauty product search, nearby store stock, cart, orders (delivery, 오늘드림, pickup), returns, wishlist, coupons and points."""
from __future__ import annotations

from datetime import datetime, timedelta
from math import cos, hypot, radians
from typing import Literal, Optional, TypedDict

from . import _shopping as _s
from ._core import NOW, USER, Place, Receipt, rng, write
from ._shopping import Cart, Coupon, Order, OrderDetail, Resolution, Return, ReviewSort

SkinType = Literal["건성", "지성", "복합성", "민감성"]
OrderStatus = Literal["preparing", "ready_for_pickup", "shipping", "delivered", "canceled"]
CartMethod = Literal["standard", "today_delivery"]


class Product(TypedDict):
    product_id: str
    name: str
    brand: str
    category: str
    original_price: int
    discount_percent: int
    price: int  # after discount
    rating: float  # out of 5
    review_count: int
    image_url: str


class ProductDetail(Product):
    skin_types: list[SkinType]  # recommended for
    description: str
    key_ingredients: list[str]
    how_to_use: str


class Review(_s.Review):
    skin_type: SkinType


class StoreStock(Place):
    distance_m: int
    closes_at: str
    stock: int
    today_delivery: bool  # 오늘드림: same-day delivery from this store
    today_delivery_minutes: Optional[int]
    today_delivery_fee: Optional[int]


class Membership(TypedDict):
    tier: str
    points: int
    expiring_points: int
    expiring_date: str
    spent_this_period: int
    next_tier: str
    amount_to_next_tier: int


_ALL: list = ["건성", "지성", "복합성", "민감성"]
_ROWS = [  # id, name, brand, category, original price, price, rating, reviews, skin types, description, key ingredients, how to use
    ("oy1", "수분 선크림 SPF50+ 50ml", "맑은숲", "선크림", 24000, 18000, 4.8, 12840, _ALL, "백탁 없이 촉촉하게 발리는 데일리 선크림.", ["히알루론산", "병풀추출물"], "외출 15분 전에 바르고 2-3시간마다 덧바릅니다."),
    ("oy2", "톤업 선크림 SPF50+ 40ml", "루미에", "선크림", 28000, 22000, 4.6, 5310, ["건성", "복합성"], "자연스러운 톤 보정 선크림.", ["나이아신아마이드", "티타늄디옥사이드"], "기초 마지막 단계에 얇게 펴 바릅니다."),
    ("oy3", "무기자차 선스틱 20g", "데이쉴드", "선크림", 19500, 19500, 4.5, 2980, ["지성", "민감성"], "손에 묻지 않는 산뜻한 선스틱.", ["징크옥사이드", "쌀겨추출물"], "얼굴과 목에 3-4회 문지릅니다."),
    ("oy4", "히알루론 토너 300ml", "맑은숲", "토너", 28000, 21000, 4.7, 9120, ["건성", "복합성"], "겹겹이 바르기 좋은 보습 토너.", ["히알루론산", "판테놀"], "세안 후 손이나 화장솜으로 흡수시킵니다."),
    ("oy5", "진정 시카 크림 50ml", "그린랩", "크림", 34000, 26000, 4.8, 7650, ["민감성", "지성"], "붉어진 피부를 편안하게 하는 크림.", ["병풀추출물", "마데카소사이드"], "토너 다음에 적당량 바릅니다."),
    ("oy6", "시트 마스크 10매", "루미에", "마스크팩", 20000, 12000, 4.6, 15230, _ALL, "수분을 채우는 얇은 시트 마스크.", ["히알루론산", "알란토인"], "15분 동안 붙였다가 떼고 두드려 흡수시킵니다."),
    ("oy7", "벨벳 립 틴트", "컬러무드", "립", 16000, 13000, 4.4, 6840, _ALL, "보송하게 마무리되는 틴트.", ["호호바오일"], "입술 안쪽부터 펴 바릅니다."),
    ("oy8", "약산성 클렌징폼 150ml", "그린랩", "클렌징", 18000, 14000, 4.7, 11020, ["민감성", "지성", "복합성"], "당김이 적은 약산성 폼.", ["티트리추출물", "베타인"], "거품을 내어 문지른 뒤 헹굽니다."),
    ("oy9", "비타민C 세럼 30ml", "루미에", "세럼", 32000, 24000, 4.6, 8310, ["건성", "복합성"], "칙칙한 피부 톤을 위한 세럼.", ["비타민C", "나이아신아마이드"], "저녁 세안 후 2-3방울 바릅니다."),
    ("oy10", "어성초 진정 패드 70매", "그린랩", "패드", 29000, 19900, 4.8, 17400, ["지성", "민감성"], "닦아내고 올려두는 진정 패드.", ["어성초추출물", "PHA"], "아침저녁 세안 후 결을 따라 닦아냅니다."),
    ("oy11", "커버 쿠션 21호", "컬러무드", "쿠션", 38000, 28500, 4.5, 4920, ["지성", "복합성"], "오래 유지되는 세미 매트 쿠션.", ["티타늄디옥사이드", "녹차추출물"], "퍼프로 얇게 두드려 바릅니다."),
    ("oy12", "탈모 케어 샴푸 500ml", "두피연구소", "헤어", 30000, 18900, 4.6, 10350, _ALL, "탈모 증상 완화 기능성 샴푸.", ["살리실산", "덱스판테놀"], "두피를 마사지하고 3분 뒤 헹굽니다."),
    ("oy13", "퍼퓸 핸드크림 50ml", "온유", "바디", 12000, 8900, 4.7, 5570, ["건성"], "은은한 우디향 핸드크림.", ["시어버터"], "건조할 때마다 바릅니다."),
    ("oy14", "보습 바디로션 400ml", "온유", "바디", 25000, 17500, 4.7, 6230, ["건성", "민감성"], "향이 약한 고보습 로션.", ["세라마이드", "시어버터"], "샤워 후 물기가 남았을 때 바릅니다."),
    ("oy15", "속눈썹 컬링 마스카라", "컬러무드", "아이", 17000, 13600, 4.5, 7780, _ALL, "처짐이 적은 컬링 마스카라.", ["카르나우바왁스"], "뿌리부터 지그재그로 바릅니다."),
    ("oy16", "구미 멀티비타민 60정", "하루쏙", "건강식품", 22000, 15900, 4.6, 3890, _ALL, "하루 2개 먹는 과일맛 비타민.", ["비타민C", "비타민D", "아연"], "하루 2개를 씹어 먹습니다."),
]
_ENGLISH = {"선크림": "sunscreen sun cream 썬크림 자외선차단제 스킨케어", "토너": "toner 스킨케어", "크림": "cream moisturizer 스킨케어",
            "마스크팩": "sheet mask 팩", "립": "lip tint 메이크업", "클렌징": "cleansing foam cleanser 세안", "세럼": "serum 에센스 앰플 스킨케어",
            "패드": "toner pad 스킨케어", "쿠션": "cushion foundation 파운데이션 메이크업", "헤어": "shampoo hair", "바디": "body hand lotion",
            "아이": "mascara eye 메이크업", "건강식품": "vitamin supplement 영양제"}
_PRODUCTS = [
    {"product_id": i, "name": n, "brand": b, "category": c, "original_price": o, "discount_percent": (o - p) * 100 // o, "price": p,
     "rating": r, "review_count": k, "image_url": f"/img/oliveyoung/{i}.jpg", "skin_types": s, "description": d,
     "key_ingredients": g, "how_to_use": h, "stock": 30}  # stock: online limit; stores have their own
    for i, n, b, c, o, p, r, k, s, d, g, h in _ROWS]
_KEYS = {"popular": lambda p: -p["review_count"], "price_low": lambda p: p["price"], "discount": lambda p: -p["discount_percent"],
         "rating": lambda p: -p["rating"]}
# id, name, address, lat, lng, closes at, offers 오늘드림
_STORES = [
    ("os1", "올리브영 신촌점", "서울 서대문구 연세로 20", 37.5572, 126.9370, "22:30", True),
    ("os2", "올리브영 이대점", "서울 서대문구 이화여대길 40", 37.5581, 126.9459, "22:00", False),
    ("os3", "올리브영 홍대입구점", "서울 마포구 양화로 160", 37.5565, 126.9239, "23:00", True),
    ("os4", "올리브영 합정점", "서울 마포구 양화로 45", 37.5497, 126.9142, "22:00", True),
    ("os5", "올리브영 명동점", "서울 중구 명동길 50", 37.5640, 126.9850, "22:30", True),
    ("os6", "올리브영 강남점", "서울 서초구 강남대로 429", 37.5012, 127.0257, "23:00", True),
]
_TODAY_FEE = 2500
_KINDS = {"pickup": "매장 픽업", "today_delivery": "오늘드림 배송", "standard": "일반배송"}

_SHOP = _s.Shop(
    "oliveyoung", _PRODUCTS, fee=2500, free_from=20000, cart=[("oy6", None, 1), ("oy13", None, 1)], saved=["oy10", "oy9"], return_days=14,
    coupons=[_s.coupon("oc1", "3,000원 할인 쿠폰", "amount", 3000, 30000, "2026-12-31"),
             _s.coupon("oc2", "올영 회원 10% 쿠폰", "percent", 10, 20000, "2026-12-22", cap=5000)],
    reviews=[{"author": a, "skin_type": z, "rating": r, "text": t} for a, z, r, t in [
        ("촉촉한하루", "건성", 5, "겨울에도 당기지 않아서 계속 쓰고 있어요."), ("번들번들", "지성", 4, "산뜻한 편이라 여름에도 괜찮을 것 같아요."),
        ("반반피부", "복합성", 5, "세일할 때마다 쟁여 두는 제품이에요."), ("순한게최고", "민감성", 4, "자극 없이 잘 맞았어요. 향도 약해요."),
        ("분홍파우치", "지성", 3, "무난해요. 양이 조금 적게 느껴져요."), ("겨울밤", "건성", 2, "저에게는 조금 부족했어요."),
        ("토끼모자", "민감성", 5, "예민한 시기에도 편하게 썼어요."), ("출근길", "복합성", 4, "매장에서 써 보고 샀어요. 만족해요.")]])
_SHOP.seed_order("oo1", [("oy5", None, 1)], "ready_for_pickup", "2026-12-15", "매장 픽업", "등록된 카드", ("2026-12-15", "19:00"), [
    ("2026-12-15", "18:20", "올리브영 신촌점", "픽업 준비 완료, 12월 18일까지 보관"), ("2026-12-15", "17:30", "올리브영 신촌점", "결제 완료, 상품 준비 중")],
    fee=0, address="올리브영 신촌점, 서울 서대문구 연세로 20")
_SHOP.seed_order("oo2", [("oy8", None, 1), ("oy7", None, 1)], "delivered", "2026-12-07", "일반배송", "등록된 카드", ("2026-12-09", "21:00"), [
    ("2026-12-09", "15:40", "문 앞", "배송 완료"), ("2026-12-08", "20:15", "용인 물류센터", "상품 출고")])
_SHOP.seed_order("oo3", [("oy1", None, 1)], "delivered", "2026-11-02", "오늘드림 배송", "등록된 카드", ("2026-11-02", "13:00"), [
    ("2026-11-02", "12:35", "문 앞", "배송 완료"), ("2026-11-02", "12:05", "올리브영 신촌점", "배송 출발")], fee=_TODAY_FEE)
_SHOP.seed_order("oo4", [("oy12", None, 1), ("oy14", None, 1)], "delivered", "2026-10-12", "일반배송", "등록된 카드", ("2026-10-14", "21:00"), [
    ("2026-10-14", "17:05", "문 앞", "배송 완료"), ("2026-10-13", "19:30", "용인 물류센터", "상품 출고")])
_SHOP.seed_return("or1", "oo4", "oy14", "refund", "defective", "2026-10-15")


def _soon(minutes: int) -> tuple:
    at = (datetime.fromisoformat(NOW) + timedelta(minutes=minutes)).isoformat()
    return at[:10], at[11:16]


def search_products(query: str = "", max_price: Optional[int] = None, skin_type: Optional[SkinType] = None,
                    sort: Literal["popular", "price_low", "discount", "rating"] = "popular", limit: int = 10) -> list[Product]:
    """Search products by name, brand or category, price and recommended skin type."""
    rows = [p for p in _PRODUCTS if _s.matches(query, p["name"], p["brand"], p["category"], _ENGLISH[p["category"]])
            and (max_price is None or p["price"] <= max_price) and (skin_type is None or skin_type in p["skin_types"])]
    return [_s.pick(p, Product) for p in sorted(rows, key=_KEYS[sort])[:limit]]


def get_product(product_id: str) -> ProductDetail:
    """Get one product with its recommended skin types, key ingredients and how to use it."""
    return _s.pick(_SHOP.product(product_id), ProductDetail)


def list_reviews(product_id: str, skin_type: Optional[SkinType] = None, sort: ReviewSort = "newest", limit: int = 5) -> list[Review]:
    """List buyer reviews of a product, optionally only from people with one skin type."""
    return _SHOP.reviews(product_id, sort, limit, Review, skin_type=skin_type)


@write
def post_review(order_id: str, product_id: str, rating: int, text: str, skin_type: SkinType = "복합성") -> Receipt:
    """Review a product from a delivered order (rating 1-5)."""
    return _SHOP.post_review(order_id, product_id, rating, text, skin_type=skin_type)


def list_store_stock(product_id: str, lat: float = USER["lat"], lng: float = USER["lng"],
                     in_stock_only: bool = False) -> list[StoreStock]:
    """List stores from nearest to farthest (default: from the user) with the stock and 오늘드림 of one product."""
    _SHOP.product(product_id)
    rows = []
    for i, name, address, la, ln, closes, today in _STORES:
        sold = sum(x["quantity"] for o in _SHOP.orders() if o.get("store_id") == i and o["status"] != "canceled"
                   for x in o["items"] if x["product_id"] == product_id)
        stock = max(0, rng("oliveyoung", product_id, i).randint(-3, 12)) - sold
        meters = int(hypot(la - lat, (ln - lng) * cos(radians(lat))) * 111_000)
        today = today and stock > 0 and meters <= 5000
        rows.append({"id": i, "name": name, "category": "드럭스토어", "address": address, "lat": la, "lng": ln,
                     "distance_m": meters, "closes_at": closes, "stock": stock, "today_delivery": today,
                     "today_delivery_minutes": 60 + meters // 100 if today else None,
                     "today_delivery_fee": _TODAY_FEE if today else None})
    return sorted((r for r in rows if r["stock"] or not in_stock_only), key=lambda r: r["distance_m"])


@write
def order_product(product_id: str, store_id: str, method: Literal["pickup", "today_delivery"], quantity: int = 1,
                  coupon_id: Optional[str] = None) -> Receipt:
    """Order a product from a store, for pickup or 오늘드림 same-day delivery to the user's home."""
    _s.find([{"store_id": s[0]} for s in _STORES], "store_id", store_id)
    store = _s.find(list_store_stock(product_id), "id", store_id)
    if not 1 <= quantity <= store["stock"]:
        raise ValueError(f"{store_id} has {store['stock']} of {product_id} in stock")
    if method == "today_delivery" and not store["today_delivery"]:
        raise ValueError(f"{store_id} has no same-day delivery for {product_id}")
    pickup = method == "pickup"
    return _SHOP.place([_SHOP.line(product_id, quantity)], kind=_KINDS[method], expected=_soon(60 if pickup else store["today_delivery_minutes"]),
                       origin=store["name"], coupon_id=coupon_id, fee=0 if pickup else _TODAY_FEE,
                       address=f"{store['name']}, {store['address']}" if pickup else USER["home"],
                       arrival="픽업 준비" if pickup else "도착", store_id=store_id)


def get_cart(product_ids: Optional[list[str]] = None, coupon_id: Optional[str] = None, method: CartMethod = "standard") -> Cart:
    """Get the cart, or only some of its products, with the delivery fee of a method and total; a coupon_id shows the discounted total."""
    return _SHOP.bill(_SHOP.chosen(product_ids), coupon_id, _TODAY_FEE if method == "today_delivery" else None)


@write
def add_cart_item(product_id: str, quantity: int = 1) -> Receipt:
    """Add a product to the cart."""
    return _SHOP.add(product_id, quantity)


@write
def update_cart_item(product_id: str, quantity: int) -> Receipt:
    """Change the quantity of a cart item; 0 removes it."""
    return _SHOP.set_quantity(product_id, quantity)


@write
def order_cart(product_ids: Optional[list[str]] = None, coupon_id: Optional[str] = None, method: CartMethod = "standard",
               delivery_note: str = "문 앞") -> Receipt:
    """Order the cart, or only some of its products, to the user's home by standard delivery (2 days) or 오늘드림 (today)."""
    if method == "standard":
        return _SHOP.place_cart(product_ids, kind=_KINDS[method], expected=(_s.days_after(2), "21:00"), origin="용인 물류센터",
                                coupon_id=coupon_id, note=delivery_note)
    lines = _SHOP.chosen(product_ids)
    for store_id, name, *_ in _STORES:  # listed from nearest to home: the first that has everything
        rows = [(_s.find(list_store_stock(i), "id", store_id), q) for i, _, q in lines]
        if all(s["today_delivery"] and s["stock"] >= q for s, q in rows):
            return _SHOP.place_cart(product_ids, kind=_KINDS[method], expected=_soon(rows[0][0]["today_delivery_minutes"] if rows else 60),
                                    origin=name, coupon_id=coupon_id, fee=_TODAY_FEE, note=delivery_note, store_id=store_id)
    raise ValueError("no nearby store has every item for 오늘드림")


def list_orders(query: str = "", status: Optional[OrderStatus] = None) -> list[Order]:
    """List the user's online, 오늘드림 and pickup orders, newest first, filtered by item name and status."""
    return _SHOP.list_orders(query, status)


def get_order(order_id: str) -> OrderDetail:
    """Get an order's items, bill, address or pickup store, last day to return it and delivery tracking."""
    return _SHOP.get_order(order_id)


@write
def cancel_order(order_id: str) -> Receipt:
    """Cancel an order that has not shipped or been picked up yet and refund it."""
    return _SHOP.cancel(order_id)


@write
def request_return(order_id: str, product_id: str, reason: Literal["change_of_mind", "skin_trouble", "defective", "wrong_item"],
                   resolution: Resolution = "refund") -> Receipt:
    """Request a refund or an exchange for one product of a delivered order, within 14 days."""
    return _SHOP.request_return(order_id, product_id, reason, resolution)


def list_returns() -> list[Return]:
    """List the user's returns and exchanges with pickup date and refund amount, newest first."""
    return list(_SHOP.returns())


def list_wishlist() -> list[Product]:
    """List products the user saved (찜), newest first."""
    return _SHOP.wishlist(Product)


@write
def save_product(product_id: str, saved: bool = True) -> Receipt:
    """Save a product to the wishlist, or remove it with saved=False."""
    return _SHOP.save(product_id, saved)


def list_coupons(order_amount: Optional[int] = None) -> list[Coupon]:
    """List unused coupons, optionally only those that an order of this amount can use."""
    return _SHOP.list_coupons(order_amount)


def get_membership() -> Membership:
    """Get the user's membership tier, points and how much more to spend for the next tier."""
    return {"tier": "그린 올리브", "points": 3420, "expiring_points": 500, "expiring_date": "2026-12-31",
            "spent_this_period": 284000, "next_tier": "블랙 올리브", "amount_to_next_tier": 400000 - 284000}
