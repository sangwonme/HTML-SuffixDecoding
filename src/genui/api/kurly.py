"""컬리: grocery search, cart, 샛별배송 (dawn delivery), orders, refunds, wishlist and coupons."""
from __future__ import annotations

from datetime import date as _date, timedelta
from typing import Literal, Optional, TypedDict

from . import _shopping as _s
from ._core import NOW, TODAY, USER, Receipt, write
from ._shopping import Coupon, Order, OrderDetail, Resolution, Return, Review, ReviewSort

Storage = Literal["냉장", "냉동", "상온"]
OrderStatus = Literal["preparing", "shipping", "delivered", "canceled"]


class Product(TypedDict):
    product_id: str
    name: str
    category: str
    original_price: int
    discount_percent: int
    price: int  # after discount
    storage: Storage
    review_count: int
    image_url: str


class ProductDetail(Product):
    origin: str
    description: str
    shelf_life: str
    stock: int


class FrequentProduct(Product):
    times_ordered: int
    last_ordered_date: str


class CartItem(TypedDict):
    product_id: str
    name: str
    price: int
    quantity: int
    storage: str
    line_total: int


class Cart(TypedDict):
    items: list[CartItem]
    subtotal: int
    coupon_discount: int
    delivery_fee: int
    free_delivery_minimum: int
    total: int  # subtotal - coupon_discount + delivery_fee


class DeliveryEstimate(TypedDict):
    address: str
    delivery_type: str      # 샛별배송 (dawn) or 하루배송 (next day)
    order_deadline_date: str
    order_deadline_time: str
    minutes_until_deadline: int
    expected_date: str
    expected_time: str      # arrives by this time


_ROWS = [  # id, name, category, other search words, original price, price, storage, reviews, stock, origin, shelf life, description
    ("kl1", "유기농 우유 900ml", "유제품", "milk", 4900, 4900, "냉장", 18230, 80, "국산", "수령일 포함 최소 6일", "유기농 목장의 고소한 우유."),
    ("kl2", "통밀 식빵", "베이커리", "bread toast 빵", 4200, 4200, "상온", 9310, 45, "밀: 호주산", "수령일 포함 최소 3일", "통밀을 넣어 담백한 식빵."),
    ("kl3", "무항생제 달걀 10구", "달걀", "egg 계란", 6500, 5800, "냉장", 27110, 120, "국산", "수령일 포함 최소 14일", "무항생제 인증 농장의 신선한 달걀."),
    ("kl4", "냉동 블루베리 500g", "과일", "blueberry frozen", 9900, 8900, "냉동", 7420, 60, "미국산", "제조일로부터 24개월", "스무디에 넣기 좋은 냉동 블루베리."),
    ("kl5", "샐러드 채소 믹스 200g", "채소", "salad vegetable", 4500, 3900, "냉장", 11890, 70, "국산", "수령일 포함 최소 2일", "씻어 나온 다섯 가지 잎채소."),
    ("kl6", "국산콩 두부 300g", "두부/콩나물", "tofu", 2900, 2500, "냉장", 15400, 150, "국산", "수령일 포함 최소 5일", "부침과 찌개에 두루 쓰는 두부."),
    ("kl7", "찌개용 돼지고기 앞다리살 300g", "정육", "pork meat 고기", 8900, 7900, "냉장", 6120, 40, "국산", "수령일 포함 최소 3일", "김치찌개에 알맞은 크기로 썬 앞다리살."),
    ("kl8", "구이용 삼겹살 500g", "정육", "pork belly meat 돼지고기 고기", 18900, 15900, "냉장", 13050, 35, "국산", "수령일 포함 최소 3일", "1.2cm 두께의 구이용 삼겹살."),
    ("kl9", "국거리 소고기 300g", "정육", "beef meat 고기 한우", 19900, 16900, "냉장", 4980, 25, "국산", "수령일 포함 최소 3일", "미역국과 뭇국용 양지."),
    ("kl10", "손질 닭고기 볶음탕용 1kg", "정육", "chicken meat 닭 고기", 10900, 8900, "냉장", 7230, 50, "국산", "수령일 포함 최소 3일", "볶음탕용으로 토막 낸 닭."),
    ("kl11", "생연어 필렛 200g", "수산", "salmon fish", 15900, 12900, "냉장", 8840, 30, "노르웨이산", "수령일 포함 최소 2일", "회와 구이로 먹는 생연어."),
    ("kl12", "포기김치 1kg", "반찬", "kimchi", 13900, 11900, "냉장", 10230, 65, "국산", "수령일 포함 최소 20일", "국산 배추로 담근 포기김치."),
    ("kl13", "햇감자 1kg", "채소", "potato", 4900, 3900, "상온", 5610, 90, "국산", "수령일 포함 최소 7일", "포슬포슬한 햇감자."),
    ("kl14", "양파 1.5kg", "채소", "onion", 4200, 3500, "상온", 6990, 100, "국산", "수령일 포함 최소 7일", "단단하고 달큰한 양파."),
    ("kl15", "당근 500g", "채소", "carrot", 2900, 2400, "냉장", 3870, 80, "국산", "수령일 포함 최소 7일", "흙을 씻어 낸 세척 당근."),
    ("kl16", "무 1개", "채소", "radish", 2500, 1990, "냉장", 2950, 75, "국산", "수령일 포함 최소 7일", "국과 조림에 쓰는 큼직한 무."),
    ("kl17", "완숙 토마토 1kg", "채소", "tomato", 8900, 6900, "상온", 9470, 55, "국산", "수령일 포함 최소 4일", "샐러드와 볶음에 좋은 완숙 토마토."),
    ("kl18", "슬라이스 치즈 12매", "유제품", "cheese", 5900, 4900, "냉장", 5120, 110, "국산", "수령일 포함 최소 30일", "샌드위치용 체다 치즈."),
    ("kl19", "무농약 쌀 4kg", "쌀/잡곡", "rice 밥", 21900, 18900, "상온", 8010, 40, "국산", "도정일로부터 60일", "주문 주에 도정한 백미."),
    ("kl20", "설향 딸기 500g", "과일", "strawberry", 15900, 12900, "냉장", 14320, 28, "국산", "수령일 포함 최소 2일", "향이 진한 겨울 딸기."),
    ("kl21", "그릭요거트 450g", "유제품", "greek yogurt 요구르트", 8900, 7500, "냉장", 12760, 60, "국산", "수령일 포함 최소 10일", "당을 넣지 않은 꾸덕한 요거트."),
    ("kl22", "밀푀유나베 밀키트 2인분", "간편식", "meal kit hot pot 전골", 19900, 15900, "냉장", 9650, 32, "국산 외", "수령일 포함 최소 3일", "육수와 소스가 든 2인분 밀키트."),
    ("kl23", "토마토 파스타 밀키트 2인분", "간편식", "meal kit pasta spaghetti", 12900, 9900, "냉장", 7180, 48, "국산 외", "수령일 포함 최소 4일", "15분이면 완성되는 파스타 밀키트."),
    ("kl24", "고기 손만두 1kg", "간편식", "dumpling mandu", 12900, 9900, "냉동", 10880, 85, "국산 외", "제조일로부터 12개월", "속이 꽉 찬 냉동 만두."),
]
_PRODUCTS = [
    {"product_id": i, "name": n, "category": c, "_alias": a, "original_price": o, "discount_percent": (o - p) * 100 // o, "price": p,
     "storage": s, "review_count": k, "image_url": f"/img/kurly/{i}.jpg", "origin": g, "shelf_life": life, "description": d, "stock": st}
    for i, n, c, a, o, p, s, k, st, g, life, d in _ROWS]
_KEYS = {"recommended": lambda p: 0, "price_low": lambda p: p["price"], "discount": lambda p: -p["discount_percent"],
         "reviews": lambda p: -p["review_count"]}

_SHOP = _s.Shop(
    "kurly", _PRODUCTS, fee=3000, free_from=40000, saved=["kl20", "kl22"], return_days=2,
    cart=[("kl1", None, 2), ("kl2", None, 1), ("kl3", None, 1), ("kl4", None, 1), ("kl5", None, 1)],
    coupons=[_s.coupon("kc1", "주말 장보기 4,000원 쿠폰", "amount", 4000, 40000, "2026-12-20"),
             _s.coupon("kc2", "신선식품 10% 쿠폰", "percent", 10, 30000, "2026-12-31", cap=7000)],
    reviews=[{"author": a, "rating": r, "text": t} for a, r, t in [
        ("김*정", 5, "새벽에 문 앞에 잘 와 있었어요. 아주 신선해요."), ("박*수", 4, "양이 넉넉하고 맛있어요. 또 살게요."),
        ("이*아", 5, "아이가 잘 먹어서 매주 주문해요."), ("최*호", 3, "맛은 평범해요. 포장은 꼼꼼했어요."),
        ("정*은", 5, "마트보다 편하고 품질도 좋아요."), ("강*우", 2, "이번에는 조금 무른 것이 섞여 있었어요."),
        ("윤*솔", 4, "할인할 때 사면 가격이 좋아요."), ("한*비", 5, "요리 초보인데 쉽게 해 먹었어요.")]])
_SHOP.seed_order("ko1", [("kl6", None, 2), ("kl7", None, 1), ("kl12", None, 1), ("kl1", None, 1), ("kl20", None, 1)], "delivered",
                 "2026-12-15", "샛별배송", "컬리페이", ("2026-12-16", "07:00"), [
    ("2026-12-16", "05:50", "문 앞", "배송 완료"), ("2026-12-16", "02:30", "김포 물류센터", "배송 출발"), ("2026-12-15", "21:40", "김포 물류센터", "상품 준비 중")])
_SHOP.seed_order("ko2", [("kl1", None, 2), ("kl3", None, 1), ("kl21", None, 1)], "delivered", "2026-12-08", "샛별배송", "컬리페이", ("2026-12-09", "07:00"), [
    ("2026-12-09", "06:10", "문 앞", "배송 완료"), ("2026-12-09", "02:45", "김포 물류센터", "배송 출발")])
_SHOP.seed_order("ko3", [("kl8", None, 1), ("kl5", None, 1), ("kl3", None, 1), ("kl1", None, 1), ("kl19", None, 1)], "delivered",
                 "2026-11-27", "샛별배송", "컬리페이", ("2026-11-28", "07:00"), [
    ("2026-11-28", "05:25", "문 앞", "배송 완료"), ("2026-11-28", "02:20", "김포 물류센터", "배송 출발")])
_SHOP.seed_return("kr1", "ko3", "kl5", "refund", "spoiled", "2026-11-28")


def search_products(query: str = "", storage: Optional[Storage] = None, max_price: Optional[int] = None,
                    sort: Literal["recommended", "price_low", "discount", "reviews"] = "recommended", limit: int = 10) -> list[Product]:
    """Search groceries by name or category, storage type and price."""
    rows = [p for p in _PRODUCTS if _s.matches(query, p["name"], p["category"], p["_alias"])
            and storage in (None, p["storage"]) and (max_price is None or p["price"] <= max_price)]
    rows.sort(key=lambda p: query not in f"{p['name']} {p['_alias']}".split())  # whole-word hits first: "무" before "무농약 쌀"
    return [_s.pick(p, Product) for p in sorted(rows, key=_KEYS[sort])[:limit]]


def get_product(product_id: str) -> ProductDetail:
    """Get one product with its origin, shelf life, description and stock."""
    return _s.pick(_SHOP.product(product_id), ProductDetail)


def list_reviews(product_id: str, sort: ReviewSort = "newest", limit: int = 5) -> list[Review]:
    """List buyer reviews of a product."""
    return _SHOP.reviews(product_id, sort, limit)


@write
def post_review(order_id: str, product_id: str, rating: int, text: str) -> Receipt:
    """Review a product from a delivered order (rating 1-5)."""
    return _SHOP.post_review(order_id, product_id, rating, text)


def get_cart(product_ids: Optional[list[str]] = None, coupon_id: Optional[str] = None) -> Cart:
    """Get the cart, or only some of its products, with delivery fee and total; a coupon_id shows the discounted total."""
    bill = _SHOP.bill(_SHOP.chosen(product_ids), coupon_id)
    return {**bill, "items": [_s.pick({**i, "storage": _SHOP.product(i["product_id"])["storage"]}, CartItem) for i in bill["items"]]}


def estimate_delivery(address: str = USER["home"], order_date: str = TODAY, order_time: str = NOW[11:]) -> DeliveryEstimate:
    """Estimate the order deadline and arrival for an address if ordered at a time (default: now)."""
    dawn = address.startswith(("서울", "경기", "인천"))
    deadline, arrival = ("23:00", "07:00") if dawn else ("22:00", "23:59")
    minute = [int(t[:2]) * 60 + int(t[3:]) for t in (order_time, deadline)]
    late = minute[0] >= minute[1]
    day = _date.fromisoformat(order_date) + timedelta(days=late)  # after the deadline the next day's round applies
    return {"address": address, "delivery_type": "샛별배송" if dawn else "하루배송",
            "order_deadline_date": day.isoformat(), "order_deadline_time": deadline,
            "minutes_until_deadline": minute[1] - minute[0] + 1440 * late,
            "expected_date": (day + timedelta(days=1)).isoformat(), "expected_time": arrival}


@write
def add_cart_item(product_id: str, quantity: int = 1) -> Receipt:
    """Add a product to the cart."""
    return _SHOP.add(product_id, quantity)


@write
def update_cart_item(product_id: str, quantity: int) -> Receipt:
    """Change the quantity of a cart item; 0 removes it."""
    return _SHOP.set_quantity(product_id, quantity)


@write
def order_cart(address: str = USER["home"], product_ids: Optional[list[str]] = None, coupon_id: Optional[str] = None,
               delivery_note: str = "문 앞") -> Receipt:
    """Order the cart, or only some of its products, to an address."""
    e = estimate_delivery(address)
    return _SHOP.place_cart(product_ids, kind=e["delivery_type"], expected=(e["expected_date"], e["expected_time"]),
                            origin="김포 물류센터", coupon_id=coupon_id, address=address, note=delivery_note, payment="컬리페이")


def list_orders(query: str = "", status: Optional[OrderStatus] = None) -> list[Order]:
    """List the user's orders, newest first, filtered by item name and status."""
    return _SHOP.list_orders(query, status)


def get_order(order_id: str) -> OrderDetail:
    """Get an order's items, bill, expected arrival, last day to request a refund and delivery tracking."""
    return _SHOP.get_order(order_id)


def list_frequent_products(limit: int = 5) -> list[FrequentProduct]:
    """List products the user orders most often (자주 사는 상품)."""
    dates: dict = {}
    for o in _SHOP.orders():
        for i in o["items"] if o["status"] != "canceled" else []:
            dates.setdefault(i["product_id"], []).append(o["ordered_date"])
    rows = [{**_s.pick(_SHOP.product(i), Product), "times_ordered": len(d), "last_ordered_date": max(d)} for i, d in dates.items()]
    return sorted(rows, key=lambda r: (r["times_ordered"], r["last_ordered_date"]), reverse=True)[:limit]


@write
def cancel_order(order_id: str) -> Receipt:
    """Cancel an order that has not shipped yet and refund it."""
    return _SHOP.cancel(order_id)


@write
def request_return(order_id: str, product_id: str, reason: Literal["spoiled", "damaged", "wrong_item", "missing"],
                   resolution: Resolution = "refund") -> Receipt:
    """Request a refund or a replacement for a bad, wrong or missing product, within 2 days of delivery."""
    return _SHOP.request_return(order_id, product_id, reason, resolution)


def list_returns() -> list[Return]:
    """List the user's refunds and exchanges, newest first."""
    return list(_SHOP.returns())


def list_wishlist() -> list[Product]:
    """List products the user saved (찜한 상품), newest first."""
    return _SHOP.wishlist(Product)


@write
def save_product(product_id: str, saved: bool = True) -> Receipt:
    """Save a product to the wishlist, or remove it with saved=False."""
    return _SHOP.save(product_id, saved)


def list_coupons(order_amount: Optional[int] = None) -> list[Coupon]:
    """List unused coupons, optionally only those that an order of this amount can use."""
    return _SHOP.list_coupons(order_amount)
