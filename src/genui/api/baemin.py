"""배달의민족: food delivery stores, menus, cart, orders, coupons, saved stores and reviews."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from ._core import NOW, TODAY, USER, Receipt, new_id, receipt, rng, state, write
from ._food import after, find

Category = Literal["치킨", "피자", "한식", "중식", "분식", "카페·디저트"]
OrderStatus = Literal["received", "delivering", "delivered", "canceled"]


class Store(TypedDict):
    id: str
    name: str
    category: str
    rating: float
    review_count: int
    delivery_minutes: int
    delivery_fee: int
    min_order_amount: int


class StoreDetail(Store):
    phone: str
    open_time: str
    close_time: str
    closed_on: str
    notice: str
    saved: bool
    image_url: str


class MenuItem(TypedDict):
    id: str
    store_id: str
    name: str
    description: str
    price: int
    image_url: str


class Review(TypedDict):
    id: str
    store_name: str
    author: str
    rating: int
    text: str
    date: str


class OrderItem(TypedDict):
    menu_item_id: str
    name: str
    price: int
    quantity: int
    subtotal: int


class Cart(TypedDict):
    store_id: Optional[str]
    store_name: Optional[str]
    items: list[OrderItem]
    items_price: int
    delivery_fee: int
    total_price: int
    min_order_amount: int


class Order(TypedDict):
    id: str
    store_id: str
    store_name: str
    date: str
    time: str
    item_summary: str
    total_price: int
    status: OrderStatus
    reviewed: bool


class OrderDetail(Order):
    items: list[OrderItem]
    items_price: int
    delivery_fee: int
    discount: int
    coupon_id: Optional[str]
    address: str
    note: str
    arrival_time: str


class Coupon(TypedDict):
    id: str
    name: str
    discount: int
    min_order_amount: int
    category: Optional[Category]
    expires_on: str


class Address(TypedDict):
    id: str
    label: str
    address: str


# id, name, category, rating, reviews, base minutes, delivery fee, minimum order
_STORES = [
    ("bm1", "바삭한닭집 신촌점", "치킨", 4.9, 2140, 31, 2000, 16000),
    ("bm2", "골목옛날통닭", "치킨", 4.7, 860, 24, 3000, 14000),
    ("bm3", "마늘치킨연구소", "치킨", 4.8, 1320, 45, 0, 18000),
    ("bm4", "두마리치킨마당", "치킨", 4.4, 530, 32, 1000, 15000),
    ("bm5", "매콤순살공방", "치킨", 4.6, 970, 28, 2500, 15000),
    ("bm6", "숯불닭구이 연희", "치킨", 4.5, 410, 55, 3500, 17000),
    ("bm7", "화덕피자 온도", "피자", 4.8, 720, 38, 2000, 17000),
    ("bm8", "든든한솥밥", "한식", 4.7, 1510, 27, 1500, 12000),
    ("bm9", "홍등반점", "중식", 4.3, 640, 22, 1000, 13000),
    ("bm10", "신촌떡볶이상회", "분식", 4.6, 1890, 25, 2000, 12000),
    ("bm11", "구름와플", "카페·디저트", 4.9, 380, 33, 3000, 10000),
]
_MENUS = {
    "치킨": [("후라이드치킨", "바삭하게 튀긴 한 마리", 19000), ("양념치킨", "매콤달콤한 양념 한 마리", 20000),
           ("순살 반반", "후라이드 반, 양념 반", 21000), ("치즈볼", "모차렐라 치즈볼 5개", 5500)],
    "피자": [("마르게리타", "토마토, 모차렐라, 바질", 18000), ("페퍼로니", "페퍼로니와 치즈", 20000), ("고구마 피자", "고구마 무스와 옥수수", 22000)],
    "한식": [("불고기솥밥", "간장 불고기와 솥밥", 13000), ("김치찌개", "돼지고기 김치찌개와 공깃밥", 12000), ("제육볶음", "매콤한 돼지고기 볶음", 13500)],
    "중식": [("짜장면 2인", "춘장 소스 면 두 그릇", 14000), ("짬뽕", "얼큰한 해물 국물 면", 10000), ("탕수육 소", "돼지고기 튀김과 소스", 17000)],
    "분식": [("떡볶이 2인", "쌀떡과 어묵", 13000), ("모둠튀김", "김말이, 오징어, 고구마", 7000), ("참치김밥", "참치마요 김밥 한 줄", 5000)],
    "카페·디저트": [("크림와플", "생크림과 딸기잼", 6500), ("아이스크림와플", "바닐라 아이스크림 와플", 10500), ("카페라떼", "에스프레소와 우유", 5000)],
}
_REVIEWS = [("치즈러버", 5, "따뜻하게 잘 도착했어요. 양도 넉넉해요."), ("야식단골", 4, "맛있는데 주말에는 조금 늦어요."),
            ("혼밥왕", 5, "포장이 꼼꼼하고 간이 딱 맞아요."), ("동네주민", 3, "무난해요. 소스가 조금 적었어요."),
            ("빠른배달", 4, "예상 시간보다 일찍 왔어요.")]
_COUPONS = [
    {"id": "bc1", "name": "치킨 할인 쿠폰", "discount": 2000, "min_order_amount": 18000, "category": "치킨", "expires_on": "2026-12-20"},
    {"id": "bc2", "name": "전 메뉴 할인 쿠폰", "discount": 1000, "min_order_amount": 12000, "category": None, "expires_on": "2026-12-31"},
    {"id": "bc3", "name": "든든한 한 끼 쿠폰", "discount": 3000, "min_order_amount": 25000, "category": None, "expires_on": "2026-12-24"},
]
_ADDRESSES = [{"id": "ad1", "label": "집", "address": USER["home"]}, {"id": "ad2", "label": "학교", "address": "서울 서대문구 연세로 50"}]


def _stores(address: str = USER["home"]) -> list[Store]:
    return [{"id": i, "name": n, "category": c, "rating": r, "review_count": rc,
             "delivery_minutes": m + rng(i, address).randint(-4, 8), "delivery_fee": f, "min_order_amount": mo}
            for i, n, c, r, rc, m, f, mo in _STORES]


def _make_order(order_id: str, store_id: str, lines: dict, address: str, note: str = "", coupon_id: Optional[str] = None,
                at: str = NOW, status: OrderStatus = "received") -> OrderDetail:
    store, items = find(_stores(address), store_id), _lines(store_id, lines)
    price = sum(i["subtotal"] for i in items)
    if price < store["min_order_amount"]:
        raise ValueError(f"minimum order is {store['min_order_amount']}원, the items cost {price}원")
    discount = 0
    if coupon_id:
        c = find(list_coupons(store_id), coupon_id)
        if price < c["min_order_amount"]:
            raise ValueError(f"the coupon needs an order of {c['min_order_amount']}원")
        discount = c["discount"]
    first = f"{items[0]['name']} {items[0]['quantity']}개"
    return {"id": order_id, "store_id": store_id, "store_name": store["name"], "date": at[:10], "time": at[11:],
            "item_summary": first + (f" 외 {len(items) - 1}건" if len(items) > 1 else ""),
            "total_price": price + store["delivery_fee"] - discount, "status": status, "reviewed": False, "items": items,
            "items_price": price, "delivery_fee": store["delivery_fee"], "discount": discount, "coupon_id": coupon_id,
            "address": address, "note": note, "arrival_time": after(store["delivery_minutes"], at)}


def _lines(store_id: str, lines: dict) -> list[OrderItem]:
    menu, out = list_menu_items(store_id), []
    for item_id, quantity in lines.items():
        m = find(menu, item_id)
        if quantity < 1:
            raise ValueError("quantity must be at least 1")
        out.append({"menu_item_id": item_id, "name": m["name"], "price": m["price"], "quantity": quantity,
                    "subtotal": m["price"] * quantity})
    return out


def _orders() -> list[OrderDetail]:
    home = USER["home"]
    return state("baemin.orders", [
        _make_order("bo1", "bm8", {"bm8-1": 1}, home, "문 앞에 놓아 주세요", at="2026-12-16T09:36", status="delivering"),
        _make_order("bo2", "bm1", {"bm1-2": 1, "bm1-4": 1}, home, at="2026-12-12T19:10", status="delivered"),
        _make_order("bo3", "bm10", {"bm10-1": 1, "bm10-3": 2}, home, at="2026-12-05T12:20", status="delivered"),
        _make_order("bo4", "bm7", {"bm7-1": 1}, "서울 서대문구 연세로 50", at="2026-11-28T18:05", status="canceled")])


def _place(store_id: str, lines: dict, address: str, note: str, coupon_id: Optional[str]) -> Receipt:
    if not address.strip():
        raise ValueError("an address is needed")
    _orders()
    o = _make_order(new_id("delivery"), store_id, lines, address, note, coupon_id)
    _orders().insert(0, o)
    if coupon_id:
        state("baemin.used_coupons", []).append(coupon_id)
    return receipt("delivery", f"{o['store_name']} {o['item_summary']}, 배달비 포함 {o['total_price']:,}원, "
                               f"{o['arrival_time']} 도착 예정, {address}", handoff="baemin", id=o["id"])


def _cart() -> dict:
    return state("baemin.cart", {"store_id": None, "lines": {}})


def search_stores(query: str = "", category: Optional[Category] = None, max_delivery_minutes: Optional[int] = None,
                  max_delivery_fee: Optional[int] = None,
                  sort: Literal["rating", "delivery_minutes", "delivery_fee"] = "rating",
                  address: str = USER["home"]) -> list[Store]:
    """Search stores that deliver to an address, by store or dish name, category, delivery time and delivery fee."""
    found = [s for s in _stores(address)
             if (query in s["name"] + s["category"] or any(query in m[0] for m in _MENUS[s["category"]]))
             and category in (None, s["category"])
             and (max_delivery_minutes is None or s["delivery_minutes"] <= max_delivery_minutes)
             and (max_delivery_fee is None or s["delivery_fee"] <= max_delivery_fee)]
    return sorted(found, key=lambda s: s[sort], reverse=sort == "rating")


def get_store(store_id: str) -> StoreDetail:
    """Get a store's phone, opening hours, closing day, owner's notice and whether the user saved it."""
    s, g = find(_stores(), store_id), rng("bm-detail", store_id)
    return {**s, "phone": f"0507-0000-{g.randint(1000, 9999)}", "open_time": "09:00",
            "close_time": g.choice(["22:00", "23:00", "23:30"]), "closed_on": g.choice(["월요일", "화요일", "연중무휴"]),
            "notice": g.choice(["리뷰를 남기시면 음료를 드려요.", "주문이 몰리면 배달이 늦어질 수 있어요.", "요청 사항은 주문할 때 적어 주세요."]),
            "saved": store_id in state("baemin.saved", ["bm8", "bm2"]), "image_url": f"/img/baemin/{store_id}.jpg"}


def list_menu_items(store_id: str) -> list[MenuItem]:
    """List the menu of a store."""
    extra = rng("price", store_id).randrange(4) * 500
    return [{"id": f"{store_id}-{k}", "store_id": store_id, "name": n, "description": d, "price": p + extra,
             "image_url": f"/img/baemin/{store_id}-{k}.jpg"}
            for k, (n, d, p) in enumerate(_MENUS[find(_stores(), store_id)["category"]], 1)]


def list_reviews(store_id: str, min_rating: int = 1) -> list[Review]:
    """List customer reviews of a store, newest first."""
    name, g = find(_stores(), store_id)["name"], rng("bm-review", store_id)
    seed = [{"id": f"{store_id}-v{n}", "store_name": name, "author": a, "rating": s, "text": t, "date": f"2026-12-{14 - 3 * n:02d}"}
            for n, (a, s, t) in enumerate(g.sample(_REVIEWS, 4), 1)]
    mine = [v for v in state("baemin.my_reviews", []) if v["store_name"] == name]
    return [v for v in mine[::-1] + seed if v["rating"] >= min_rating]


def get_cart() -> Cart:
    """Get the cart: items of one store, delivery fee, total and the store's minimum order."""
    c = _cart()
    if not c["lines"]:
        return {"store_id": None, "store_name": None, "items": [], "items_price": 0, "delivery_fee": 0, "total_price": 0,
                "min_order_amount": 0}
    store, items = find(_stores(), c["store_id"]), _lines(c["store_id"], c["lines"])
    price = sum(i["subtotal"] for i in items)
    return {"store_id": store["id"], "store_name": store["name"], "items": items, "items_price": price,
            "delivery_fee": store["delivery_fee"], "total_price": price + store["delivery_fee"],
            "min_order_amount": store["min_order_amount"]}


@write
def add_cart_item(store_id: str, menu_item_id: str, quantity: int = 1, replace_cart: bool = False) -> Receipt:
    """Add a menu item to the cart; the cart holds one store, so another store's items need replace_cart=True."""
    line, c = _lines(store_id, {menu_item_id: quantity})[0], _cart()
    if c["lines"] and c["store_id"] != store_id:
        if not replace_cart:
            raise ValueError("the cart has items of another store; use replace_cart=True to empty it first")
        c["lines"].clear()
    c["store_id"] = store_id
    c["lines"][menu_item_id] = c["lines"].get(menu_item_id, 0) + quantity
    return receipt("cart", f"{find(_stores(), store_id)['name']} {line['name']} {quantity}개 장바구니에 담기", id=menu_item_id)


@write
def update_cart_item(menu_item_id: str, quantity: int) -> Receipt:
    """Change the quantity of a cart item; 0 removes it."""
    lines = _cart()["lines"]
    if menu_item_id not in lines or quantity < 0:
        raise ValueError(f"not in the cart or wrong quantity: {menu_item_id}, {quantity}")
    name = _lines(_cart()["store_id"], lines)[list(lines).index(menu_item_id)]["name"]
    if quantity:
        lines[menu_item_id] = quantity
    else:
        del lines[menu_item_id]
    return receipt("cart", f"{name} {f'{quantity}개로 변경' if quantity else '삭제'}", id=menu_item_id)


@write
def order_cart(address: str = USER["home"], note: str = "", coupon_id: Optional[str] = None) -> Receipt:
    """Order everything in the cart for delivery; payment is approved in the Baemin app."""
    c = _cart()
    if not c["lines"]:
        raise ValueError("the cart is empty")
    result = _place(c["store_id"], c["lines"], address, note, coupon_id)
    c["lines"].clear()
    return result


@write
def order_delivery(store_id: str, menu_item_id: str, quantity: int = 1, address: str = USER["home"], note: str = "",
                   coupon_id: Optional[str] = None) -> Receipt:
    """Order one menu item right away, without the cart; payment is approved in the Baemin app."""
    return _place(store_id, {menu_item_id: quantity}, address, note, coupon_id)


def list_orders(status: Optional[OrderStatus] = None) -> list[Order]:
    """List the user's orders, newest first: received, delivering, delivered or canceled."""
    return [{k: o[k] for k in Order.__annotations__} for o in _orders() if status in (None, o["status"])]


def get_order(order_id: str) -> OrderDetail:
    """Get an order's status, arrival time, items, fees, discount, address and note."""
    return dict(find(_orders(), order_id))


@write
def cancel_order(order_id: str) -> Receipt:
    """Cancel an order that the store has not started yet (status received)."""
    o = find(_orders(), order_id)
    if o["status"] != "received":
        raise ValueError(f"order is {o['status']}")
    o["status"] = "canceled"
    if o["coupon_id"]:
        state("baemin.used_coupons", []).remove(o["coupon_id"])
    return receipt("delivery", f"{o['store_name']} 주문 취소, {o['total_price']:,}원 환불", id=order_id)


@write
def add_order_to_cart(order_id: str) -> Receipt:
    """Put the items of an earlier order in the cart again, replacing what is in it."""
    o = find(_orders(), order_id)
    _cart().update(store_id=o["store_id"], lines={i["menu_item_id"]: i["quantity"] for i in o["items"]})
    return receipt("cart", f"{o['store_name']} {o['item_summary']} 다시 담기", id=order_id)


@write
def post_review(order_id: str, rating: int, text: str) -> Receipt:
    """Review a delivered order (rating 1-5)."""
    o = find(_orders(), order_id)
    if o["status"] != "delivered" or o["reviewed"] or not 1 <= rating <= 5 or not text.strip():
        raise ValueError("a review needs a delivered order without a review, a rating of 1-5 and text")
    o["reviewed"], vid = True, new_id("review")
    state("baemin.my_reviews", []).append({"id": vid, "store_name": o["store_name"], "author": USER["name"], "rating": rating,
                                           "text": text, "date": TODAY})
    return receipt("review", f"{o['store_name']} 리뷰 {rating}점: {text}", id=vid)


def list_saved_stores() -> list[Store]:
    """List the stores the user saved (찜)."""
    return [find(_stores(), i) for i in state("baemin.saved", ["bm8", "bm2"])]


@write
def save_store(store_id: str, saved: bool = True) -> Receipt:
    """Save a store, or remove it from the saved list with saved=False."""
    name, ids = find(_stores(), store_id)["name"], state("baemin.saved", ["bm8", "bm2"])
    if store_id in ids:
        ids.remove(store_id)
    if saved:
        ids.insert(0, store_id)
    return receipt("saved", f"{name} {'찜' if saved else '찜 해제'}", id=store_id)


def list_coupons(store_id: Optional[str] = None) -> list[Coupon]:
    """List the user's unused coupons, optionally only those that a store accepts."""
    category, used = store_id and find(_stores(), store_id)["category"], state("baemin.used_coupons", [])
    return [dict(c) for c in _COUPONS if c["id"] not in used and (category is None or c["category"] in (None, category))]


def list_addresses() -> list[Address]:
    """List the user's saved delivery addresses (집, 학교)."""
    return [dict(a) for a in state("baemin.addresses", _ADDRESSES)]


@write
def add_address(label: str, address: str) -> Receipt:
    """Save a delivery address under a label."""
    if not label.strip() or not address.strip():
        raise ValueError("a label and an address are needed")
    aid = new_id("address")
    state("baemin.addresses", _ADDRESSES).append({"id": aid, "label": label, "address": address})
    return receipt("address", f"배달 주소 추가: {label}, {address}", id=aid)
