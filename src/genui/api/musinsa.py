"""무신사: fashion search with saved sizes, size guides, reviews, cart, orders, exchanges, wishlist and coupons."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from . import _shopping as _s
from ._core import USER, Receipt, receipt, rng, state, write
from ._shopping import Cart, Coupon, Order, OrderDetail, Resolution, Return, ReviewSort

Size = Literal["S", "M", "L", "XL"]
Color = Literal["black", "white", "gray", "navy", "beige"]
Sort = Literal["popular", "price_low", "discount", "rating"]
OrderStatus = Literal["preparing", "shipping", "delivered", "canceled"]


class SavedSizes(TypedDict):
    top: Size
    bottom: Size


class Product(TypedDict):
    product_id: str
    name: str
    brand: str
    category: str
    color: Color
    original_price: int
    discount_percent: int
    price: int  # after discount
    sizes_in_stock: list[Size]
    rating: float  # out of 5
    review_count: int
    image_url: str


class Review(_s.Review):
    size: Size


class ProductDetail(Product):
    material: str
    reviews: list[Review]


class Measurement(TypedDict):
    part: str
    cm: float


class SizeGuideRow(TypedDict):
    size: Size
    in_stock: bool
    measurements: list[Measurement]


# id, name, brand, category, color, original price, discount %, sizes, rating, reviews, material
_ROWS = [
    ("ms1", "에센셜 오버핏 후드티", "데일리로그", "후드티", "black", 59000, 30, "S M L XL", 4.8, 5210, "면 100%"),
    ("ms2", "헤비 코튼 후드티", "무드웍스", "후드티", "black", 69000, 35, "M L", 4.7, 2874, "면 100%"),
    ("ms3", "기모 안감 후드티", "온도", "후드티", "black", 49000, 20, "M L XL", 4.9, 1903, "면 80%, 폴리에스터 20%"),
    ("ms4", "로고 자수 후드티", "스트릿랩", "후드티", "black", 45000, 0, "S M", 4.5, 742, "면 70%, 폴리에스터 30%"),
    ("ms5", "하프 집업 후드티", "노스필드", "후드티", "black", 89000, 25, "M L XL", 4.6, 1120, "면 60%, 폴리에스터 40%"),
    ("ms6", "베이직 스웨트 후드티", "플레인", "후드티", "black", 39000, 10, "S L XL", 4.4, 3390, "면 65%, 폴리에스터 35%"),
    ("ms7", "에센셜 오버핏 후드티", "데일리로그", "후드티", "gray", 59000, 30, "S M L", 4.8, 4105, "면 100%"),
    ("ms8", "피그먼트 후드티", "무드웍스", "후드티", "navy", 64000, 40, "M L XL", 4.6, 980, "면 100%"),
    ("ms9", "크롭 후드티", "플레인", "후드티", "white", 42000, 15, "S M", 4.3, 611, "면 80%, 폴리에스터 20%"),
    ("ms10", "라운드 니트", "온도", "니트", "beige", 55000, 20, "S M L", 4.7, 1450, "울 50%, 아크릴 50%"),
    ("ms11", "케이블 니트", "데일리로그", "니트", "black", 62000, 30, "M L XL", 4.6, 890, "울 30%, 아크릴 70%"),
    ("ms12", "와이드 슬랙스", "플레인", "바지", "black", 48000, 25, "S M L XL", 4.8, 7320, "폴리에스터 75%, 레이온 25%"),
    ("ms13", "코듀로이 팬츠", "노스필드", "바지", "beige", 52000, 10, "M L", 4.5, 530, "면 100%"),
    ("ms14", "경량 숏패딩", "노스필드", "패딩", "black", 129000, 35, "M L XL", 4.7, 2240, "나일론 100%, 덕다운 충전재"),
    ("ms15", "퀼팅 패딩", "스트릿랩", "패딩", "navy", 99000, 20, "S M L", 4.4, 415, "폴리에스터 100%"),
    ("ms16", "베이직 긴팔 티셔츠", "플레인", "티셔츠", "white", 24000, 15, "S M L XL", 4.7, 9120, "면 100%"),
    ("ms17", "스트라이프 긴팔 티셔츠", "데일리로그", "티셔츠", "navy", 32000, 25, "S M L", 4.6, 2630, "면 100%"),
    ("ms18", "와이드 데님 팬츠", "스트릿랩", "바지", "navy", 69000, 30, "S M L XL", 4.7, 4480, "면 100%"),
    ("ms19", "오버핏 울 코트", "온도", "코트", "gray", 198000, 40, "S M L", 4.8, 1310, "울 80%, 나일론 20%"),
    ("ms20", "싱글 롱 코트", "무드웍스", "코트", "black", 169000, 35, "M L XL", 4.6, 870, "울 70%, 폴리에스터 30%"),
]
_ALIAS = {"후드티": "hoodie hoody 후디", "니트": "knit sweater 스웨터", "바지": "pants trousers 팬츠 jeans 청바지 하의",
          "패딩": "padding puffer jacket 자켓 아우터", "티셔츠": "t-shirt tshirt tee 티", "코트": "coat 아우터 outer"}
_GUIDE = {"바지": [("총장", 101.0), ("허리 단면", 35.0), ("허벅지 단면", 29.0), ("밑단 단면", 22.0)],  # size S; other tops use "상의"
          "상의": [("총장", 66.0), ("어깨너비", 50.0), ("가슴 단면", 56.0), ("소매길이", 59.0)],
          "코트": [("총장", 108.0), ("어깨너비", 48.0), ("가슴 단면", 57.0), ("소매길이", 60.0)]}
_PRODUCTS = [
    {"product_id": i, "name": n, "brand": b, "category": c, "color": col, "original_price": p, "discount_percent": d,
     "price": p * (100 - d) // 100, "sizes_in_stock": s.split(), "rating": r, "review_count": k,
     "image_url": f"/img/musinsa/{i}.jpg", "material": m, "stock": 10}
    for i, n, b, c, col, p, d, s, r, k, m in _ROWS]
_KEYS = {"popular": lambda p: -p["review_count"], "price_low": lambda p: p["price"],
         "discount": lambda p: -p["discount_percent"], "rating": lambda p: -p["rating"]}

_SHOP = _s.Shop(
    "musinsa", _PRODUCTS, fee=0, free_from=0, cart=[("ms17", "M", 1)], saved=["ms14", "ms19"], return_days=7, option_key="sizes_in_stock",
    coupons=[_s.coupon("mc1", "5,000원 장바구니 쿠폰", "amount", 5000, 50000, "2026-12-31"),
             _s.coupon("mc2", "겨울 시즌 12% 쿠폰", "percent", 12, 80000, "2026-12-25", cap=20000),
             _s.coupon("mc3", "첫 리뷰 감사 2,000원 쿠폰", "amount", 2000, 20000, "2027-01-31")],
    reviews=[{"author": a, "size": z, "rating": r, "text": t} for a, z, r, t in [
        ("LV.5 겨울나무", "M", 5, "핏이 예쁘고 원단이 탄탄해요."), ("LV.3 도토리", "L", 4, "생각보다 조금 크게 나왔어요."),
        ("LV.7 파란하늘", "S", 4, "색상이 사진과 거의 같아요."), ("LV.4 모래시계", "M", 5, "세탁 후에도 줄어들지 않았어요."),
        ("LV.6 긴팔원숭이", "XL", 3, "품은 좋은데 소매가 길어요."), ("LV.2 솜사탕", "L", 5, "매일 입을 만큼 편해요."),
        ("LV.5 여행가방", "S", 3, "S인데도 여유 있어요. 딱 맞게 입는 분은 참고하세요."), ("LV.1 새싹", "M", 2, "먼지가 조금 묻어나요."),
        ("LV.8 옷장지기", "XL", 5, "재구매했어요. 어디에나 잘 어울려요.")]])
_SHOP.seed_order("mo1", [("ms12", "L", 1), ("ms16", "M", 2)], "shipping", "2026-12-14", "무료배송", "무신사페이", ("2026-12-17", "21:00"), [
    ("2026-12-16", "05:20", "대전 허브터미널", "간선 상차"), ("2026-12-15", "18:40", "여주 물류센터", "상품 출고")])
_SHOP.seed_order("mo2", [("ms10", "M", 1)], "delivered", "2026-12-09", "무료배송", "무신사페이", ("2026-12-12", "21:00"), [
    ("2026-12-11", "16:10", "문 앞", "배송 완료"), ("2026-12-11", "08:30", "마포 대리점", "배송 출발")])
_SHOP.seed_order("mo3", [("ms7", "L", 1), ("ms13", "L", 1)], "delivered", "2026-11-10", "무료배송", "무신사페이", ("2026-11-13", "21:00"), [
    ("2026-11-12", "14:55", "문 앞", "배송 완료"), ("2026-11-12", "09:05", "마포 대리점", "배송 출발")])
_SHOP.seed_return("mr1", "mo3", "ms13", "exchange", "size", "2026-11-13", "M")


def get_saved_sizes() -> SavedSizes:
    """Get the user's saved clothing sizes."""
    return dict(state("musinsa.sizes", {"top": "M", "bottom": "L"}))


@write
def update_saved_sizes(top: Optional[Size] = None, bottom: Optional[Size] = None) -> Receipt:
    """Change the saved top or bottom size."""
    sizes = state("musinsa.sizes", {"top": "M", "bottom": "L"})
    if not top and not bottom:
        raise ValueError("give a top or bottom size")
    sizes.update({k: v for k, v in (("top", top), ("bottom", bottom)) if v})
    return receipt("sizes", f"내 사이즈 저장: 상의 {sizes['top']}, 하의 {sizes['bottom']}")


def search_products(query: str = "", color: Optional[Color] = None, size: Optional[Size] = None, min_price: int = 0,
                    max_price: Optional[int] = None, sort: Sort = "popular", limit: int = 10) -> list[Product]:
    """Search clothes by name, brand or category, color, size in stock and discounted price."""
    rows = [p for p in _PRODUCTS
            if _s.matches(query, p["name"], p["brand"], p["category"], _ALIAS[p["category"]])
            and color in (None, p["color"]) and (size is None or size in p["sizes_in_stock"])
            and p["price"] >= min_price and (max_price is None or p["price"] <= max_price)]
    return [_s.pick(p, Product) for p in sorted(rows, key=_KEYS[sort])[:limit]]


def get_product(product_id: str) -> ProductDetail:
    """Get one product with its material and latest reviews."""
    return _s.pick({**_SHOP.product(product_id), "reviews": list_reviews(product_id, limit=3)}, ProductDetail)


def get_size_guide(product_id: str) -> list[SizeGuideRow]:
    """Get a product's measurements in cm for each size."""
    p, g = _SHOP.product(product_id), rng("musinsa-size", product_id)
    base = [(part, cm + g.choice([-1, 0, 1, 2])) for part, cm in _GUIDE.get(p["category"], _GUIDE["상의"])]
    return [{"size": z, "in_stock": z in p["sizes_in_stock"],
             "measurements": [{"part": part, "cm": cm + n * (1.0 if part == "소매길이" else 2.0)} for part, cm in base]}
            for n, z in enumerate(["S", "M", "L", "XL"])]


def list_reviews(product_id: str, size: Optional[Size] = None, sort: ReviewSort = "newest", limit: int = 5) -> list[Review]:
    """List buyer reviews of a product, optionally only from people who bought one size."""
    return _SHOP.reviews(product_id, sort, limit, Review, size=size)


@write
def post_review(order_id: str, product_id: str, rating: int, text: str) -> Receipt:
    """Review a product from a delivered order (rating 1-5)."""
    item = _s.find(_SHOP.order(order_id)["items"], "product_id", product_id)
    return _SHOP.post_review(order_id, product_id, rating, text, size=item["option"])


def get_cart(product_ids: Optional[list[str]] = None, coupon_id: Optional[str] = None) -> Cart:
    """Get the cart, or only some of its products, with the total; a coupon_id shows the discounted total."""
    return _SHOP.bill(_SHOP.chosen(product_ids), coupon_id)


@write
def add_cart_item(product_id: str, size: Size, quantity: int = 1) -> Receipt:
    """Add a product in one size to the cart."""
    return _SHOP.add(product_id, quantity, size)


@write
def update_cart_item(product_id: str, quantity: int, size: Optional[Size] = None) -> Receipt:
    """Change the quantity of a cart item; 0 removes it. Give the size if the cart has several sizes of it."""
    return _SHOP.set_quantity(product_id, quantity, size)


@write
def order_cart(product_ids: Optional[list[str]] = None, coupon_id: Optional[str] = None, address: str = USER["home"],
               delivery_note: str = "문 앞") -> Receipt:
    """Order the cart, or only some of its products."""
    return _SHOP.place_cart(product_ids, kind="무료배송", expected=(_s.days_after(3), "21:00"), origin="여주 물류센터",
                            coupon_id=coupon_id, address=address, note=delivery_note, payment="무신사페이")


def list_orders(query: str = "", status: Optional[OrderStatus] = None) -> list[Order]:
    """List the user's orders, newest first, filtered by item name and status."""
    return _SHOP.list_orders(query, status)


def get_order(order_id: str) -> OrderDetail:
    """Get an order's items with sizes, bill, expected arrival, last day to return it and delivery tracking."""
    return _SHOP.get_order(order_id)


@write
def cancel_order(order_id: str) -> Receipt:
    """Cancel an order that has not shipped yet and refund it."""
    return _SHOP.cancel(order_id)


@write
def request_return(order_id: str, product_id: str, reason: Literal["size", "change_of_mind", "defective", "wrong_item"],
                   resolution: Resolution = "refund", new_size: Optional[Size] = None) -> Receipt:
    """Request a refund, or an exchange (for another size with new_size), for one product within 7 days of delivery."""
    return _SHOP.request_return(order_id, product_id, reason, resolution, new_size)


def list_returns() -> list[Return]:
    """List the user's returns and exchanges with pickup date and refund amount, newest first."""
    return list(_SHOP.returns())


def list_wishlist() -> list[Product]:
    """List products the user liked (좋아요), newest first."""
    return _SHOP.wishlist(Product)


@write
def save_product(product_id: str, saved: bool = True) -> Receipt:
    """Like a product to keep it in the wishlist, or remove it with saved=False."""
    return _SHOP.save(product_id, saved)


def list_coupons(order_amount: Optional[int] = None) -> list[Coupon]:
    """List unused coupons, optionally only those that an order of this amount can use."""
    return _SHOP.list_coupons(order_amount)
