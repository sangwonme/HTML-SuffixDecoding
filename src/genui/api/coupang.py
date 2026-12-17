"""쿠팡: product search, cart, orders, Rocket delivery tracking, returns, wishlist and coupons."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from . import _shopping as _s
from ._core import NOW, TODAY, USER, Receipt, receipt, write
from ._shopping import Cart, Coupon, OrderDetail, Resolution, Return, Review, ReviewSort, Status, TrackingEvent

OrderStatus = Literal["payment_pending", "preparing", "shipping", "delivered", "canceled"]
Payment = Literal["coupay", "apple_pay"]


class Product(TypedDict):
    product_id: str
    name: str
    category: str
    original_price: int
    discount_percent: int
    price: int  # after discount
    rating: float
    review_count: int
    rocket_delivery: bool
    expected_date: str  # arrival if ordered now
    image_url: str


class ProductDetail(Product):
    seller: str
    description: str
    stock: int
    delivery_fee: int           # when only one is ordered
    free_delivery_minimum: int


class Order(_s.Order):
    rocket_delivery: bool


class Driver(TypedDict):
    name: str
    phone: str  # masked safety number


class Delivery(TypedDict):
    order_id: str
    item_name: str
    status: Status
    status_text: str
    current_location: str
    rocket_delivery: bool
    expected_date: str
    expected_time: str       # arrives by this time
    driver: Optional[Driver]  # None until the parcel is out for delivery
    sent_messages: list[str]  # messages the user sent to the driver
    events: list[TrackingEvent]  # newest first


_FREE_FROM, _FEE = 19800, 3000
_ROWS = [  # id, name, category, other search words, original price, price, rating, reviews, rocket, stock, description
    ("cg1", "무선 블루투스 키보드 화이트", "컴퓨터", "keyboard", 39900, 32900, 4.6, 8421, True, 54, "기기 3대를 오가며 쓰는 저소음 키보드. USB-C 충전."),
    ("cg2", "무선 블루투스 이어폰", "음향기기", "earbuds earphones 이어버드", 59000, 39900, 4.5, 15230, True, 120, "케이스 포함 24시간 재생, 생활 방수."),
    ("cg3", "USB-C 충전 케이블 2m", "모바일 액세서리", "cable 충전선", 9900, 6900, 4.7, 30112, True, 400, "60W 고속 충전을 지원하는 패브릭 케이블."),
    ("cg4", "USB-C 고속 충전기 65W", "모바일 액세서리", "charger 어댑터", 35900, 27800, 4.7, 9240, True, 210, "포트 3개로 노트북과 휴대폰을 함께 충전."),
    ("cg5", "보조배터리 10000mAh", "모바일 액세서리", "power bank battery", 29900, 21900, 4.6, 18400, True, 160, "잔량 표시 화면이 있는 얇은 보조배터리."),
    ("cg6", "무선 저소음 마우스", "컴퓨터", "mouse", 19900, 13900, 4.5, 22105, True, 300, "클릭 소리가 작은 무선 마우스. AA 건전지 1개 사용."),
    ("cg7", "접이식 노트북 거치대", "컴퓨터", "laptop stand", 25900, 17900, 4.4, 5310, False, 85, "높이 6단계 조절, 알루미늄."),
    ("cg8", "제주 감귤 5kg", "과일", "tangerine mandarin 귤", 18900, 15900, 4.6, 7790, False, 40, "제주 농가에서 바로 보내는 노지 감귤."),
    ("cg9", "생수 2L 12병", "생수/음료", "water 물", 9900, 8300, 4.8, 98021, True, 999, "무라벨 생수 2L 12병 묶음."),
    ("cg10", "제로 탄산수 500ml 20병", "생수/음료", "sparkling water", 17900, 13500, 4.7, 41200, True, 500, "당류 0g 라임향 탄산수."),
    ("cg11", "국물 라면 5개입", "식품", "ramen noodle ramyeon", 4900, 4100, 4.8, 52000, True, 600, "매콤한 소고기 국물 라면 5봉지."),
    ("cg12", "프로틴바 12개입", "식품", "protein bar 단백질바", 29900, 19900, 4.4, 6120, True, 140, "개당 단백질 12g, 초코맛."),
    ("cg13", "3겹 화장지 30롤", "생활용품", "toilet paper tissue 휴지", 26900, 18900, 4.7, 76500, True, 350, "먼지가 적은 3겹 천연펄프 화장지."),
    ("cg14", "액체 세탁세제 3L", "생활용품", "laundry detergent", 19900, 12900, 4.6, 28800, True, 260, "찬물에도 잘 녹는 일반/드럼 겸용 세제."),
    ("cg15", "A4 복사용지 500매", "문구", "paper 종이", 5500, 3900, 4.7, 34010, True, 800, "80g 백색 복사용지 1권."),
    ("cg16", "극세사 겨울 이불 퀸", "침구", "blanket duvet", 69000, 45900, 4.5, 4210, False, 33, "물세탁이 되는 도톰한 극세사 이불."),
    ("cg17", "스테인리스 텀블러 500ml", "주방용품", "tumbler 물병 bottle", 24900, 16900, 4.6, 12040, True, 190, "보온 6시간, 손잡이 일체형 뚜껑."),
    ("cg18", "붙이는 핫팩 40매", "생활용품", "hot pack heat 손난로", 19900, 14900, 4.7, 19930, True, 450, "최대 12시간 지속되는 의류용 핫팩."),
    ("cg19", "초음파 가습기 4L", "생활가전", "humidifier", 49900, 34900, 4.3, 7015, True, 70, "상부 급수식, 무드등과 타이머."),
    ("cg20", "요가매트 10mm", "스포츠", "yoga mat 운동매트", 28900, 18900, 4.6, 8890, True, 110, "미끄럼 방지 양면 매트, 스트랩 포함."),
    ("cg21", "강아지 사료 3kg", "반려동물", "dog food pet 개", 32900, 25900, 4.7, 10400, True, 95, "연어를 주원료로 한 전연령 사료."),
    ("cg22", "자동 3단 우산", "패션잡화", "umbrella", 18900, 11900, 4.4, 9605, True, 240, "버튼 하나로 펴고 접는 발수 우산."),
]
_PRODUCTS = [
    {"product_id": i, "name": n, "category": c, "_alias": a, "original_price": o, "discount_percent": (o - p) * 100 // o, "price": p,
     "rating": r, "review_count": k, "rocket_delivery": fast, "expected_date": _s.days_after(1 if fast else 3),
     "image_url": f"/img/coupang/{i}.jpg", "seller": "쿠팡" if fast else "마켓플레이스 판매자", "description": d, "stock": st,
     "delivery_fee": _FEE if p < _FREE_FROM else 0, "free_delivery_minimum": _FREE_FROM}
    for i, n, c, a, o, p, r, k, fast, st, d in _ROWS]
_KEYS = {"recommended": lambda p: 0, "price_low": lambda p: p["price"], "rating": lambda p: -p["rating"],
         "reviews": lambda p: -p["review_count"]}

_SHOP = _s.Shop(
    "coupang", _PRODUCTS, _FEE, _FREE_FROM, cart=[("cg13", None, 1), ("cg11", None, 2)], saved=["cg19", "cg20"], return_days=30,
    coupons=[_s.coupon("cc1", "3,000원 할인 쿠폰", "amount", 3000, 20000, "2026-12-31"),
             _s.coupon("cc2", "첫눈 기념 10% 할인", "percent", 10, 30000, "2026-12-20", cap=8000),
             _s.coupon("cc3", "5,000원 할인 쿠폰", "amount", 5000, 50000, "2027-01-15")],
    reviews=[{"author": a, "rating": r, "text": t} for a, r, t in [
        ("다람쥐**", 5, "주문한 다음 날 바로 왔어요. 포장도 꼼꼼해요."), ("여름바다**", 4, "가격 대비 만족합니다. 재구매 의사 있어요."),
        ("동네주민**", 5, "벌써 세 번째 구매예요. 품질이 한결같아요."), ("빠른손**", 3, "무난해요. 사진보다 조금 작게 느껴져요."),
        ("구름빵**", 2, "상자가 찌그러져서 왔어요. 제품은 괜찮았어요."), ("초록잎**", 5, "설명과 똑같고 쓰기 편해요."),
        ("저녁산책**", 4, "부모님 댁에도 하나 보냈어요. 좋아하세요."), ("하얀양말**", 1, "기대보다 별로라 반품했어요. 반품은 빨랐어요.")]])

# cp2 is unpaid at the start: apple_pay.py builds its Coupang checkouts from the payment_pending orders
_SHOP.seed_order("cp1", [("cg1", None, 1)], "shipping", "2026-12-15", "로켓배송", "쿠페이", ("2026-12-16", "14:00"), [
    ("2026-12-16", "09:20", "서울 마포구 신촌로 일대", "배송기사가 배송 중입니다"),
    ("2026-12-16", "07:45", "서울 마포 배송캠프", "배송 출발"),
    ("2026-12-16", "03:10", "서울 마포 배송캠프", "캠프 도착"),
    ("2026-12-15", "23:30", "고양 물류센터", "상품 출고")], driver={"name": "김쿠친 배송기사", "phone": "0503-****-2184"})
_SHOP.seed_order("cp2", [("cg2", None, 1), ("cg3", None, 2)], "payment_pending", "2026-12-15", "로켓배송", "결제 대기", (None, None), [])
_SHOP.seed_order("cp3", [("cg8", None, 1)], "shipping", "2026-12-14", "판매자배송", "쿠페이", ("2026-12-17", "18:00"), [
    ("2026-12-16", "06:30", "옥천 허브터미널", "간선 상차"),
    ("2026-12-15", "17:00", "제주 서귀포 집하장", "판매자가 상품을 발송했습니다")])
_SHOP.seed_order("cp4", [("cg16", None, 1)], "preparing", "2026-12-14", "판매자배송", "쿠페이", ("2026-12-18", "20:00"), [
    ("2026-12-14", "19:05", "판매자 창고 (경기 이천)", "판매자가 상품을 준비하고 있습니다")])
_SHOP.seed_order("cp5", [("cg9", None, 2)], "delivered", "2026-12-10", "로켓배송", "쿠페이", ("2026-12-11", "07:00"), [
    ("2026-12-11", "05:42", "문 앞", "배송 완료"), ("2026-12-11", "03:55", "서울 마포 배송캠프", "배송 출발")])
_SHOP.seed_order("cp6", [("cg15", None, 3)], "delivered", "2026-12-03", "로켓배송", "쿠페이", ("2026-12-04", "07:00"), [
    ("2026-12-04", "06:15", "문 앞", "배송 완료"), ("2026-12-04", "04:20", "서울 마포 배송캠프", "배송 출발")])
_SHOP.seed_order("cp7", [("cg17", None, 1), ("cg22", None, 1)], "delivered", "2026-11-20", "로켓배송", "쿠페이", ("2026-11-21", "20:00"), [
    ("2026-11-21", "15:30", "문 앞", "배송 완료"), ("2026-11-21", "09:10", "서울 마포 배송캠프", "배송 출발")])
_SHOP.seed_return("cr1", "cp7", "cg22", "refund", "defective", "2026-11-23")


def _mark_paid(order_id: str) -> None:
    """Called by apple_pay after the user approves: a payment_pending order becomes preparing."""
    o = _SHOP.order(order_id)
    if o["status"] != "payment_pending":
        raise ValueError(f"{order_id} is {o['status']}, not waiting for payment")
    rocket = o["delivery_type"] == "로켓배송"
    o.update(status="preparing", payment_method="Apple Pay", expected_date=_s.days_after(1 if rocket else 3), expected_time="20:00",
             tracking=[{"date": TODAY, "time": NOW[11:], "location": _origin(rocket), "description": "결제 완료, 상품 준비 중"}])


def _origin(rocket: bool) -> str:
    return "고양 물류센터" if rocket else "판매자 창고"


def _shipping(lines: list, payment: str, coupon_id: Optional[str], address: str, note: str) -> dict:
    """Order arguments; one slower item makes the whole order a seller delivery."""
    rocket = all(_SHOP.product(x[0])["rocket_delivery"] for x in lines)
    return {"kind": "로켓배송" if rocket else "판매자배송", "expected": (_s.days_after(1 if rocket else 3), "20:00"),
            "origin": _origin(rocket), "coupon_id": coupon_id, "address": address, "note": note,
            "payment": "쿠페이" if payment == "coupay" else "결제 대기", "unpaid": payment == "apple_pay"}


def search_products(query: str = "", rocket_only: bool = False, max_price: Optional[int] = None,
                    sort: Literal["recommended", "price_low", "rating", "reviews"] = "recommended", limit: int = 10) -> list[Product]:
    """Search products by name or category, optionally only 로켓배송 (next-day) items under a price."""
    rows = [p for p in _PRODUCTS if _s.matches(query, p["name"], p["category"], p["_alias"])
            and (p["rocket_delivery"] or not rocket_only) and (max_price is None or p["price"] <= max_price)]
    return [_s.pick(p, Product) for p in sorted(rows, key=_KEYS[sort])[:limit]]


def get_product(product_id: str) -> ProductDetail:
    """Get one product with its seller, description, stock and delivery fee."""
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
    return _SHOP.bill(_SHOP.chosen(product_ids), coupon_id)


@write
def add_cart_item(product_id: str, quantity: int = 1) -> Receipt:
    """Add a product to the cart."""
    return _SHOP.add(product_id, quantity)


@write
def update_cart_item(product_id: str, quantity: int) -> Receipt:
    """Change the quantity of a cart item; 0 removes it."""
    return _SHOP.set_quantity(product_id, quantity)


@write
def order_cart(product_ids: Optional[list[str]] = None, coupon_id: Optional[str] = None, payment: Payment = "coupay",
               address: str = USER["home"], delivery_note: str = "문 앞") -> Receipt:
    """Order the cart, or only some of its products; with payment="apple_pay" the order waits for payment in Apple Pay."""
    return _SHOP.place_cart(product_ids, **_shipping(_SHOP.chosen(product_ids), payment, coupon_id, address, delivery_note))


@write
def order_product(product_id: str, quantity: int = 1, coupon_id: Optional[str] = None, payment: Payment = "coupay",
                  address: str = USER["home"], delivery_note: str = "문 앞") -> Receipt:
    """Order one product now, without the cart; with payment="apple_pay" the order waits for payment in Apple Pay."""
    lines = [_SHOP.line(product_id, quantity)]
    return _SHOP.place(lines, **_shipping(lines, payment, coupon_id, address, delivery_note))


def list_orders(query: str = "", status: Optional[OrderStatus] = None) -> list[Order]:
    """List the user's orders, newest first, filtered by item name and status."""
    return [{**o, "rocket_delivery": _SHOP.order(o["order_id"])["delivery_type"] == "로켓배송"} for o in _SHOP.list_orders(query, status)]


def get_order(order_id: str) -> OrderDetail:
    """Get an order's items, bill, payment method, address and last day to return it."""
    return _SHOP.get_order(order_id)


def get_delivery(order_id: str) -> Delivery:
    """Get the delivery status, current location, expected arrival, driver and tracking history of a paid order."""
    o = _SHOP.order(order_id)
    if o["status"] in ("payment_pending", "canceled"):
        raise ValueError(f"{order_id} is {o['status']}, so it has no delivery")
    text = {"preparing": "상품 준비 중", "shipping": "배송 출발" if o.get("driver") else "배송 중", "delivered": "배송 완료"}[o["status"]]
    return {"order_id": order_id, "item_name": o["item_name"], "status": o["status"], "status_text": text,
            "current_location": o["tracking"][0]["location"], "rocket_delivery": o["delivery_type"] == "로켓배송",
            "expected_date": o["expected_date"], "expected_time": o["expected_time"], "driver": o.get("driver"),
            "sent_messages": list(o.get("messages", [])), "events": list(o["tracking"])}


@write
def send_driver_message(order_id: str, message: str) -> Receipt:
    """Send a message to the delivery driver of an order that is out for delivery."""
    driver = get_delivery(order_id)["driver"]
    if driver is None or not message.strip():
        raise ValueError(f"{order_id} has no driver assigned" if driver is None else "message is empty")
    _SHOP.order(order_id).setdefault("messages", []).append(message)
    return receipt("message", f"{driver['name']}에게 메시지: {message}")


@write
def cancel_order(order_id: str) -> Receipt:
    """Cancel an order that has not shipped yet and refund it."""
    return _SHOP.cancel(order_id)


@write
def request_return(order_id: str, product_id: str, reason: Literal["change_of_mind", "defective", "wrong_item"],
                   resolution: Resolution = "refund") -> Receipt:
    """Request a refund or an exchange for one product of a delivered order, within 30 days."""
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
