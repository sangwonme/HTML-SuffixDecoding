"""Temu: product search and comparison, deals, cart, orders with tracking, returns, wishlist and coupons."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from . import _shopping as _s
from ._core import USER, Receipt, write
from ._shopping import Cart, Coupon, Order, OrderDetail, Return, Review, ReviewSort

Sort = Literal["price_low", "fastest_delivery", "seller_rating"]
OrderStatus = Literal["preparing", "shipping", "delivered", "canceled"]


class Product(TypedDict):
    product_id: str
    name: str
    category: str
    price: int
    shipping_fee: int   # 0 = free shipping
    total_price: int    # price + shipping_fee
    delivery_days_min: int
    delivery_days_max: int
    seller_name: str
    seller_rating: float  # out of 5
    image_url: str


class ProductDetail(Product):
    description: str
    options: list[str]  # pass one of these as option when adding to the cart
    sold_count: int
    stock: int


class Deal(Product):
    original_price: int
    discount_percent: int
    claimed_percent: int  # share of the deal stock already sold
    ends_time: str        # today


# id, name, category, price, shipping, days min, days max, seller, seller rating, description, options, sold, stock
_ROWS = [
    ("tm1", "Clear Magnetic Phone Case", "phone case", 8900, 0, 6, 10, "CaseHaus", 4.6, "Transparent hard case with a magnetic ring.", ["Clear", "Smoke"], 12400, 210),
    ("tm2", "Slim Clear Phone Case", "phone case", 3400, 2500, 7, 12, "ValueCase", 4.1, "Thin flexible TPU case.", ["Clear"], 30100, 900),
    ("tm3", "Magnetic Frosted Phone Case", "phone case", 6700, 0, 5, 9, "Minimal Goods", 4.8, "Matte back with a magnetic ring.", ["Black", "Navy", "Sage"], 8800, 145),
    ("tm4", "Shockproof Clear Phone Case", "phone case", 7200, 0, 8, 14, "ToughShell", 4.4, "Raised corners for drop protection.", ["Clear", "Black"], 15600, 320),
    ("tm5", "Silicone Phone Case", "phone case", 4900, 0, 9, 15, "SoftTouch Shop", 4.3, "Soft silicone with a microfiber lining.", ["Pink", "Cream", "Black"], 22300, 540),
    ("tm6", "Wallet Phone Case", "phone case", 11900, 0, 4, 7, "Pocket Works", 4.7, "Flip cover with two card slots.", ["Brown", "Black"], 5100, 80),
    ("tm7", "Glitter Phone Case", "phone case", 5600, 3000, 3, 6, "Sparkle Lab", 4.5, "Sealed glitter layer, no shedding.", ["Silver", "Rose"], 7400, 60),
    ("tm8", "Wireless Earbuds Basic", "earbuds", 13900, 0, 6, 11, "SoundDaily", 4.2, "20-hour battery with the case.", ["White", "Black"], 18700, 400),
    ("tm9", "Noise Reducing Earbuds", "earbuds", 21900, 0, 5, 8, "AudioNest", 4.7, "Two microphones and three ear tip sizes.", ["Black"], 6900, 95),
    ("tm10", "Wired Earbuds USB-C", "earbuds", 4500, 2500, 7, 13, "ValueSound", 4.0, "Inline volume control.", ["White"], 11200, 700),
    ("tm11", "Foldable Desk Lamp", "desk lamp", 12800, 0, 6, 10, "BrightHome", 4.6, "Three color temperatures, USB power.", ["White", "Black"], 9300, 150),
    ("tm12", "Clip-on Desk Lamp", "desk lamp", 8200, 3000, 5, 9, "BrightHome", 4.6, "Flexible neck with a clip base.", ["White"], 4200, 230),
    ("tm13", "Mini Desk Lamp", "desk lamp", 9900, 0, 8, 14, "Cozy Corner", 4.3, "Rechargeable night light size lamp.", ["Yellow", "Green"], 3800, 75),
    ("tm14", "Insulated Water Bottle 750ml", "water bottle", 10900, 0, 6, 10, "TrailMate", 4.7, "Double-wall steel, keeps drinks cold for 12 hours.", ["Blue", "White", "Black"], 14100, 260),
    ("tm15", "Sports Water Bottle 1L", "water bottle", 5900, 2500, 7, 12, "FitBasics", 4.3, "Lightweight bottle with a straw and time marks.", ["Pink", "Gray"], 20500, 610),
    ("tm16", "Stackable Storage Box 3-Pack", "storage box", 9800, 0, 8, 13, "TidyRoom", 4.5, "Folding fabric boxes with handles.", ["Beige", "Gray"], 8700, 330),
    ("tm17", "Desk Drawer Organizer", "storage box", 6400, 0, 7, 11, "TidyRoom", 4.5, "Six clear trays in three sizes.", ["Clear"], 10300, 480),
    ("tm18", "Warm Winter Socks 5-Pack", "socks", 7900, 0, 5, 9, "CozyFeet", 4.6, "Thick knit socks, one size.", ["Mixed", "Black"], 26800, 720),
    ("tm19", "LED String Lights 10m", "string lights", 6900, 0, 6, 10, "Sparkle Lab", 4.5, "USB powered, eight light modes.", ["Warm white", "Multicolor"], 17600, 390),
    ("tm20", "Cat Teaser Toy Set", "pet toy", 4800, 2500, 8, 14, "Happy Paws", 4.4, "One wand with six feather ends.", ["Mixed"], 9100, 510),
]
_KOREAN = {"phone case": "폰케이스 휴대폰케이스", "earbuds": "이어폰 이어버드 earphones", "desk lamp": "스탠드 조명 램프 light",
           "water bottle": "물병 텀블러 tumbler", "storage box": "수납함 정리함 organizer", "socks": "양말", "string lights": "전구 조명",
           "pet toy": "고양이 장난감 cat"}
_PRODUCTS = [
    {"product_id": i, "name": n, "category": c, "price": p, "shipping_fee": f, "total_price": p + f,
     "delivery_days_min": lo, "delivery_days_max": hi, "seller_name": s, "seller_rating": r, "image_url": f"/img/temu/{i}.jpg",
     "description": d, "options": o, "sold_count": sold, "stock": stock}
    for i, n, c, p, f, lo, hi, s, r, d, o, sold, stock in _ROWS]
_DEALS = {"tm3": (13900, 82, "18:00"), "tm9": (39900, 64, "18:00"), "tm14": (19900, 47, "22:00"), "tm18": (14900, 91, "14:00"),
          "tm19": (12900, 35, "22:00")}  # id: original price, % claimed, end time today
_KEYS = {"price_low": lambda p: p["total_price"], "fastest_delivery": lambda p: p["delivery_days_max"],
         "seller_rating": lambda p: -p["seller_rating"]}

_SHOP = _s.Shop(
    "temu", _PRODUCTS, fee=lambda lines: sum(_SHOP.product(x[0])["shipping_fee"] for x in lines), free_from=None,
    cart=[("tm18", "Black", 1), ("tm15", "Gray", 1)], saved=["tm11", "tm6"], return_days=90, option_key="options", english=True,
    coupons=[_s.coupon("tc1", "KRW 3,000 off", "amount", 3000, 20000, "2026-12-24"),
             _s.coupon("tc2", "15% off holiday coupon", "percent", 15, 30000, "2026-12-26", cap=10000),
             _s.coupon("tc3", "KRW 1,000 off", "amount", 1000, 10000, "2027-01-10")],
    reviews=[{"author": a, "rating": r, "text": t} for a, r, t in [
        ("m***y", 5, "Looks exactly like the photos and arrived early."), ("j***n", 4, "Good value for the price. Packaging was simple."),
        ("s***a", 5, "Bought a second one for my sister."), ("k***8", 3, "It is fine, but a little smaller than I expected."),
        ("d***e", 2, "The color is different from the picture."), ("l***o", 4, "Took eleven days to arrive, quality is good."),
        ("h***i", 5, "Sturdy and easy to use every day."), ("p***r", 1, "Mine arrived scratched. The refund was quick.")]])
_SHOP.seed_order("to1", [("tm11", "White", 1), ("tm17", "Clear", 2)], "shipping", "2026-12-09", "Standard shipping", "Saved card", ("2026-12-20", "20:00"), [
    ("2026-12-15", "22:40", "Incheon, South Korea", "Arrived at customs"), ("2026-12-13", "08:15", "Shenzhen, China", "Departed on a flight"),
    ("2026-12-10", "16:00", "Guangzhou, China", "Package picked up by the carrier")])
_SHOP.seed_order("to2", [("tm13", "Green", 1)], "preparing", "2026-12-15", "Standard shipping", "Saved card", ("2026-12-29", "20:00"), [
    ("2026-12-15", "21:05", "Guangzhou, China", "Payment received, preparing the order")])
_SHOP.seed_order("to3", [("tm5", "Cream", 1), ("tm10", "White", 1)], "delivered", "2026-11-18", "Standard shipping", "Saved card", ("2026-12-03", "20:00"), [
    ("2026-12-01", "14:20", "Front door", "Delivered"), ("2026-12-01", "09:00", "Mapo, Seoul", "Out for delivery"),
    ("2026-11-29", "19:30", "Incheon, South Korea", "Cleared customs")])
_SHOP.seed_order("to4", [("tm20", "Mixed", 1), ("tm4", "Black", 1)], "delivered", "2026-10-21", "Standard shipping", "Saved card", ("2026-11-04", "20:00"), [
    ("2026-11-02", "11:45", "Front door", "Delivered"), ("2026-10-31", "20:10", "Incheon, South Korea", "Cleared customs")])
_SHOP.seed_return("tr1", "to4", "tm4", "refund", "not_as_described", "2026-11-05")


def _select(rows: list, sort: str, free_shipping_only: bool, max_price: Optional[int], limit: int) -> list[Product]:
    rows = [p for p in rows if (not free_shipping_only or p["shipping_fee"] == 0)
            and (max_price is None or p["total_price"] <= max_price)]
    return [_s.pick(p, Product) for p in sorted(rows, key=_KEYS[sort])[:limit]]


def search_products(query: str, sort: Sort = "price_low", free_shipping_only: bool = False,
                    max_price: Optional[int] = None, limit: int = 10) -> list[Product]:
    """Search products by name or category; prices are compared including shipping."""
    return _select([p for p in _PRODUCTS if _s.matches(query, p["name"], p["category"], _KOREAN[p["category"]])],
                   sort, free_shipping_only, max_price, limit)


def list_similar_products(product_id: str, sort: Sort = "price_low", free_shipping_only: bool = False,
                          max_price: Optional[int] = None) -> list[Product]:
    """List other products of the same kind, to compare with one product; prices are compared including shipping."""
    category = _SHOP.product(product_id)["category"]
    return _select([p for p in _PRODUCTS if p["category"] == category and p["product_id"] != product_id],
                   sort, free_shipping_only, max_price, 10)


def list_lightning_deals(max_price: Optional[int] = None) -> list[Deal]:
    """List today's lightning deals with the original price, share already claimed and end time, ending soonest first."""
    deals = [{**_s.pick(_SHOP.product(i), Product), "original_price": o, "claimed_percent": c, "ends_time": t,
              "discount_percent": (o - _SHOP.product(i)["price"]) * 100 // o} for i, (o, c, t) in _DEALS.items()]
    return sorted((d for d in deals if max_price is None or d["total_price"] <= max_price), key=lambda d: d["ends_time"])


def get_product(product_id: str) -> ProductDetail:
    """Get one product with its description, options (colors) and stock."""
    return _s.pick(_SHOP.product(product_id), ProductDetail)


def list_reviews(product_id: str, sort: ReviewSort = "newest", limit: int = 5) -> list[Review]:
    """List buyer reviews of a product."""
    return _SHOP.reviews(product_id, sort, limit)


@write
def post_review(order_id: str, product_id: str, rating: int, text: str) -> Receipt:
    """Review a product from a delivered order (rating 1-5)."""
    return _SHOP.post_review(order_id, product_id, rating, text)


def get_cart(product_ids: Optional[list[str]] = None, coupon_id: Optional[str] = None) -> Cart:
    """Get the cart, or only some of its products, with shipping and total; a coupon_id shows the discounted total."""
    return _SHOP.bill(_SHOP.chosen(product_ids), coupon_id)


@write
def add_cart_item(product_id: str, option: Optional[str] = None, quantity: int = 1) -> Receipt:
    """Add a product to the cart; option (color) is required if the product has several."""
    return _SHOP.add(product_id, quantity, option)


@write
def update_cart_item(product_id: str, quantity: int, option: Optional[str] = None) -> Receipt:
    """Change the quantity of a cart item; 0 removes it."""
    return _SHOP.set_quantity(product_id, quantity, option)


@write
def order_cart(product_ids: Optional[list[str]] = None, coupon_id: Optional[str] = None, address: str = USER["home"]) -> Receipt:
    """Order the cart, or only some of its products."""
    days = max([_SHOP.product(x[0])["delivery_days_max"] for x in _SHOP.chosen(product_ids)] or [0])
    return _SHOP.place_cart(product_ids, kind="Standard shipping", expected=(_s.days_after(days), "20:00"),
                            origin="Guangzhou, China", coupon_id=coupon_id, address=address)


def list_orders(query: str = "", status: Optional[OrderStatus] = None) -> list[Order]:
    """List the user's orders, newest first, filtered by item name and status."""
    return _SHOP.list_orders(query, status)


def get_order(order_id: str) -> OrderDetail:
    """Get an order's items, bill, expected arrival, last day to return it and tracking history."""
    return _SHOP.get_order(order_id)


@write
def cancel_order(order_id: str) -> Receipt:
    """Cancel an order that has not shipped yet and refund it."""
    return _SHOP.cancel(order_id)


@write
def request_return(order_id: str, product_id: str, reason: Literal["change_of_mind", "damaged", "not_as_described", "wrong_item"]) -> Receipt:
    """Return one product of a delivered order for a refund, within 90 days."""
    return _SHOP.request_return(order_id, product_id, reason, "refund")


def list_returns() -> list[Return]:
    """List the user's returns with pickup date and refund amount, newest first."""
    return list(_SHOP.returns())


def list_wishlist() -> list[Product]:
    """List products the user saved, newest first."""
    return _SHOP.wishlist(Product)


@write
def save_product(product_id: str, saved: bool = True) -> Receipt:
    """Save a product to the wishlist, or remove it with saved=False."""
    return _SHOP.save(product_id, saved)


def list_coupons(order_amount: Optional[int] = None) -> list[Coupon]:
    """List unused coupons, optionally only those that an order of this amount can use."""
    return _SHOP.list_coupons(order_amount)
