"""맥도날드: menu and nutrition, stores, app coupons, mobile order, points and promotions."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from ._core import NOW, TODAY, USER, Place, Receipt, new_id, receipt, rng, state, write
from ._food import after, distance_m, find

Category = Literal["burger", "breakfast", "side", "drink", "dessert"]
Service = Literal["맥드라이브", "딜리버리", "24시간", "주차"]
Method = Literal["in_store", "drive_thru", "delivery"]
OrderStatus = Literal["received", "completed", "canceled"]


class MenuItem(TypedDict):
    id: str
    name: str
    name_en: str
    category: Category
    price: int
    set_price: Optional[int]
    kcal: int


class MenuItemDetail(MenuItem):
    description: str
    hours: str
    protein_g: int
    sugar_g: int
    sodium_mg: int
    allergens: list[str]
    image_url: str


class Store(Place):
    distance_m: int
    hours: str
    phone: str
    services: list[Service]


class Coupon(TypedDict):
    id: str
    title: str
    category: Category
    menu_item_id: str
    as_set: bool
    regular_price: int
    coupon_price: int
    discount_percent: int
    valid_from: str
    expires_on: str
    hours: str
    condition: str


class CartItem(TypedDict):
    id: str
    name: str
    price: int
    quantity: int
    subtotal: int


class Cart(TypedDict):
    items: list[CartItem]
    total_price: int
    total_kcal: int


class Order(TypedDict):
    id: str
    order_number: str
    store_name: str
    method: Method
    items: list[CartItem]
    delivery_fee: int
    discount: int
    total_price: int
    coupon_id: Optional[str]
    points_earned: int
    date: str
    time: str
    ready_time: str
    status: OrderStatus


class Points(TypedDict):
    points: int
    expiring_points: int
    expiring_on: str
    earn_rule: str


class Reward(TypedDict):
    id: str
    name: str
    points_needed: int
    available: bool


class Promotion(TypedDict):
    id: str
    title: str
    description: str
    starts_on: str
    ends_on: str


_LATE, _ALL = "10:30-24:00", "종일"
_MENU = [  # id, name, English name, category, price, set price, kcal, hours, description, protein g, sugar g, sodium mg, allergens
    ("mm1", "빅맥", "Big Mac", "burger", 5600, 7600, 583, _LATE, "패티 두 장과 특제 소스", 27, 11, 1010, ["밀", "우유", "계란", "소고기"]),
    ("mm2", "맥스파이시 상하이 버거", "McSpicy Shanghai Burger", "burger", 5900, 7900, 501, _LATE, "매콤한 통닭다리살 패티", 26, 8, 970, ["밀", "닭고기", "계란"]),
    ("mm3", "더블 치즈버거", "Double Cheeseburger", "burger", 4900, 6900, 478, _LATE, "패티 두 장과 치즈 두 장", 28, 8, 1120, ["밀", "우유", "소고기"]),
    ("mm4", "새우 버거", "Shrimp Burger", "burger", 4700, 6700, 430, _LATE, "통새우가 들어간 패티", 16, 7, 830, ["밀", "새우", "계란"]),
    ("mm5", "에그 맥머핀", "Egg McMuffin", "breakfast", 3400, 4900, 310, "04:00-10:30", "계란과 치즈를 넣은 머핀", 19, 3, 750, ["밀", "우유", "계란", "돼지고기"]),
    ("mm6", "핫케이크 3조각", "Hotcakes", "breakfast", 3900, 5200, 590, "04:00-10:30", "시럽과 버터를 곁들인 핫케이크", 9, 45, 680, ["밀", "우유", "계란"]),
    ("mm7", "후렌치 후라이 M", "French Fries M", "side", 2600, None, 324, _ALL, "바삭한 감자튀김", 4, 0, 220, []),
    ("mm8", "맥너겟 10조각", "McNuggets 10 pcs", "side", 6500, None, 419, _LATE, "닭고기 너겟 10조각", 24, 0, 840, ["닭고기", "밀"]),
    ("mm9", "아이스 드립 커피 M", "Iced Drip Coffee M", "drink", 2500, None, 10, _ALL, "부드러운 아이스 커피", 0, 0, 10, []),
    ("mm10", "카페라떼 M", "Cafe Latte M", "drink", 3500, None, 160, _ALL, "에스프레소와 우유", 9, 12, 120, ["우유"]),
    ("mm11", "제로 콜라 M", "Zero Cola M", "drink", 2200, None, 0, _ALL, "설탕 없는 탄산음료", 0, 0, 15, []),
    ("mm12", "오레오 맥플러리", "Oreo McFlurry", "dessert", 3600, None, 345, _LATE, "쿠키를 섞은 아이스크림", 7, 42, 180, ["우유", "밀", "대두"]),
    ("mm13", "애플 파이", "Apple Pie", "dessert", 1800, None, 240, _ALL, "사과 속을 채운 따뜻한 파이", 2, 11, 190, ["밀"]),
]
_STORES = [
    ("md1", "맥도날드 신촌점", "서울 서대문구 신촌로 95", 37.5557, 126.9358, "24시간", ["딜리버리", "24시간"]),
    ("md2", "맥도날드 홍대점", "서울 마포구 양화로 176", 37.5572, 126.9250, "07:00-24:00", ["딜리버리"]),
    ("md3", "맥도날드 합정DT점", "서울 마포구 양화로 45", 37.5500, 126.9145, "24시간", ["맥드라이브", "딜리버리", "24시간", "주차"]),
    ("md4", "맥도날드 서울역점", "서울 중구 한강대로 400", 37.5540, 126.9715, "06:00-23:00", ["주차"]),
    ("md5", "맥도날드 강남점", "서울 강남구 테헤란로 107", 37.4992, 127.0300, "24시간", ["딜리버리", "24시간"]),
]
_COUPONS = [  # id, menu item, as set, coupon price, valid from, expires on, condition
    ("mc1", "mm1", True, 5900, "2026-12-14", "2026-12-20", "1회 1개"),
    ("mc2", "mm2", False, 4400, "2026-12-10", "2026-12-16", "1회 1개"),
    ("mc3", "mm5", True, 3500, "2026-12-01", "2026-12-31", "맥모닝 시간에만 사용"),
    ("mc4", "mm7", False, 1300, "2026-12-14", "2026-12-18", "버거 구매 시"),
    ("mc5", "mm8", False, 4500, "2026-12-07", "2026-12-27", "1회 1개"),
    ("mc6", "mm9", False, 1000, "2026-12-15", "2026-12-17", "1회 1개"),
    ("mc7", "mm12", False, 2500, "2026-12-01", "2026-12-24", "1회 1개"),
    ("mc8", "mm3", True, 5200, "2026-12-19", "2026-12-26", "주말 시작 쿠폰"),
    ("mc9", "mm13", False, 0, "2026-12-21", "2026-12-25", "10,000원 이상 구매 시"),
    ("mc10", "mm10", False, 2000, "2026-12-01", "2026-12-15", "1회 1개"),
]
_REWARDS = [("rw1", "mm13", 2000), ("rw2", "mm9", 2500), ("rw3", "mm7", 2800), ("rw4", "mm12", 4000), ("rw5", "mm1", 6000)]
_PROMOTIONS = [
    {"id": "pr1", "title": "평일 점심 세트 할인", "description": "평일 10:30-14:00에 버거 세트를 할인해요.", "starts_on": "2026-12-01", "ends_on": "2026-12-31"},
    {"id": "pr2", "title": "겨울 간식 할인", "description": "애플 파이와 커피를 낮은 가격에 만나요.", "starts_on": "2026-12-10", "ends_on": "2026-12-24"},
    {"id": "pr3", "title": "새해 포인트 두 배", "description": "앱 주문 포인트를 두 배로 드려요.", "starts_on": "2027-01-01", "ends_on": "2027-01-07"},
]


def _wallet() -> dict:
    return state("mcdonalds.wallet", {"points": 3200, "used": [], "coupons": _COUPONS})


def _lines(cart: dict) -> list[CartItem]:
    """Cart ids are the menu item id, plus "-set" for a set."""
    out = []
    for key, quantity in cart.items():
        m, is_set = find(_menu(), key.replace("-set", "")), key.endswith("-set")
        price = m["set_price"] if is_set else m["price"]
        out.append({"id": key, "name": m["name"] + (" 세트" if is_set else ""), "price": price, "quantity": quantity,
                    "subtotal": price * quantity})
    return out


def _menu() -> list[MenuItem]:
    return [dict(zip(MenuItem.__annotations__, m)) for m in _MENU]


def _orders() -> list[Order]:
    def past(oid, number, store, cart, date, time, ready):
        items = _lines(cart)
        total = sum(i["subtotal"] for i in items)
        return {"id": oid, "order_number": number, "store_name": store, "method": "in_store", "items": items, "delivery_fee": 0,
                "discount": 0, "total_price": total, "coupon_id": None, "points_earned": total // 100 * 5, "date": date,
                "time": time, "ready_time": ready, "status": "completed"}
    return state("mcdonalds.orders", [
        past("mo1", "218", "맥도날드 신촌점", {"mm1-set": 1, "mm12": 1}, "2026-12-11", "18:20", "18:27"),
        past("mo2", "074", "맥도날드 홍대점", {"mm5-set": 2}, "2026-12-03", "08:15", "08:21")])


def search_menu_items(query: str = "", category: Optional[Category] = None, max_price: Optional[int] = None,
                      max_kcal: Optional[int] = None, limit: int = 12) -> list[MenuItem]:
    """Search the menu by Korean or English name, category, price and calories."""
    return [m for m in _menu() if query.lower() in f"{m['name']} {m['name_en']}".lower() and category in (None, m["category"])
            and (max_price is None or m["price"] <= max_price) and (max_kcal is None or m["kcal"] <= max_kcal)][:limit]


def get_menu_item(menu_item_id: str) -> MenuItemDetail:
    """Get a menu item's description, serving hours, nutrition and allergens."""
    m = next((m for m in _MENU if m[0] == menu_item_id), None)
    if m is None:
        raise ValueError(f"unknown menu_item_id: {menu_item_id}")
    return {**find(_menu(), menu_item_id), "description": m[8], "hours": m[7], "protein_g": m[9], "sugar_g": m[10],
            "sodium_mg": m[11], "allergens": m[12], "image_url": f"/img/mcdonalds/{menu_item_id}.jpg"}


def search_stores(query: str = "", service: Optional[Service] = None) -> list[Store]:
    """Search stores by name, address or service (맥드라이브, 딜리버리, 24시간, 주차), nearest to the user first."""
    found = [{"id": i, "name": n, "category": "패스트푸드", "address": a, "lat": la, "lng": ln, "distance_m": distance_m(la, ln),
              "hours": h, "phone": f"02-0000-{rng('md', i).randint(1000, 9999)}", "services": s}
             for i, n, a, la, ln, h, s in _STORES if query in n + a and (service is None or service in s)]
    return sorted(found, key=lambda s: s["distance_m"])


def list_coupons(date: str = TODAY, category: Optional[Category] = None,
                 sort: Literal["expires_on", "discount_percent"] = "expires_on") -> list[Coupon]:
    """List the member's unused coupons usable on a date: expiring soonest or biggest discount first."""
    found, w = [], _wallet()
    for i, item_id, as_set, price, start, end, condition in w["coupons"]:
        m = find(_menu(), item_id)
        regular = m["set_price"] if as_set else m["price"]
        if start <= date <= end and category in (None, m["category"]) and i not in w["used"]:
            found.append({"id": i, "title": m["name"] + (" 세트" if as_set else ""), "category": m["category"],
                          "menu_item_id": item_id, "as_set": as_set, "regular_price": regular, "coupon_price": price,
                          "discount_percent": round(100 * (regular - price) / regular), "valid_from": start, "expires_on": end,
                          "hours": get_menu_item(item_id)["hours"], "condition": condition})
    return sorted(found, key=lambda x: x[sort], reverse=sort == "discount_percent")


@write
def use_coupon(coupon_id: str) -> Receipt:
    """Use a coupon at the counter or kiosk today: issues the code to enter there."""
    c = find(list_coupons(), coupon_id)
    _wallet()["used"].append(coupon_id)
    return receipt("coupon", f"{c['title']} {c['coupon_price']:,}원 쿠폰 사용, 쿠폰 번호 {rng(coupon_id).randrange(10**8):08d}, "
                             f"사용 가능 시간 {c['hours']}", id=coupon_id)


def get_cart() -> Cart:
    """Get the items in the mobile order cart, total price and calories (sets count the main item only)."""
    cart = state("mcdonalds.cart", {})
    items = _lines(cart)
    return {"items": items, "total_price": sum(i["subtotal"] for i in items),
            "total_kcal": sum(find(_menu(), k.replace("-set", ""))["kcal"] * q for k, q in cart.items())}


@write
def add_cart_item(menu_item_id: str, quantity: int = 1, as_set: bool = False) -> Receipt:
    """Add a menu item to the mobile order cart, alone or as a set with fries and a drink."""
    m, cart = find(_menu(), menu_item_id), state("mcdonalds.cart", {})
    if quantity < 1 or (as_set and m["set_price"] is None):
        raise ValueError(f"{m['name']}: not sold as a set or wrong quantity")
    key = menu_item_id + ("-set" if as_set else "")
    cart[key] = cart.get(key, 0) + quantity
    return receipt("cart", f"{_lines({key: quantity})[0]['name']} {quantity}개 담기", id=key)


@write
def update_cart_item(cart_item_id: str, quantity: int) -> Receipt:
    """Change the quantity of a cart item; 0 removes it."""
    cart = state("mcdonalds.cart", {})
    if cart_item_id not in cart or quantity < 0:
        raise ValueError(f"not in the cart or wrong quantity: {cart_item_id}, {quantity}")
    name = _lines({cart_item_id: 1})[0]["name"]
    if quantity:
        cart[cart_item_id] = quantity
    else:
        del cart[cart_item_id]
    return receipt("cart", f"{name} {f'{quantity}개로 변경' if quantity else '삭제'}", id=cart_item_id)


@write
def order_cart(store_id: str, method: Method = "in_store", coupon_id: Optional[str] = None, address: str = USER["home"]) -> Receipt:
    """Order the cart for in-store pickup, drive-thru or delivery to an address; payment is approved in the McDonald's app."""
    store, cart, wallet = find(search_stores(), store_id), state("mcdonalds.cart", {}), _wallet()
    items = _lines(cart)
    price = sum(i["subtotal"] for i in items)
    if not items:
        raise ValueError("the cart is empty")
    needed = {"drive_thru": "맥드라이브", "delivery": "딜리버리"}.get(method)
    if needed and needed not in store["services"]:
        raise ValueError(f"{store['name']} has no {needed}")
    if method == "delivery" and (price < 12000 or not address.strip()):
        raise ValueError("delivery needs an address and at least 12,000 won")
    discount, ordered = 0, [find(_menu(), k.replace("-set", "")) for k in cart]
    if coupon_id:
        c = find(list_coupons(), coupon_id)
        if c["menu_item_id"] + ("-set" if c["as_set"] else "") not in cart:
            raise ValueError(f"the coupon is for {c['title']}, which is not in the cart")
        if c["condition"] == "버거 구매 시" and not any(m["category"] == "burger" for m in ordered):
            raise ValueError("the coupon needs a burger in the cart")
        discount = c["regular_price"] - c["coupon_price"]
        wallet["used"].append(coupon_id)
    _orders()
    oid, fee = new_id("mcorder"), 3000 if method == "delivery" else 0
    total, number = price + fee - discount, f"{rng(store_id, oid).randint(100, 999)}"
    opens = any(get_menu_item(m["id"])["hours"] == _LATE for m in ordered)  # burgers start at 10:30, after breakfast
    ready = after(30 if method == "delivery" else 6, TODAY + "T10:30" if opens else NOW)
    _orders().insert(0, {"id": oid, "order_number": number, "store_name": store["name"], "method": method, "items": items,
                         "delivery_fee": fee, "discount": discount, "total_price": total, "coupon_id": coupon_id,
                         "points_earned": total // 100 * 5, "date": TODAY, "time": NOW[11:], "ready_time": ready, "status": "received"})
    wallet["points"] += total // 100 * 5
    cart.clear()
    where = {"in_store": "매장 픽업", "drive_thru": "맥드라이브", "delivery": f"배달, {address}"}[method]
    return receipt("mcorder", f"주문 번호 {number}, {store['name']} {where}, {items[0]['name']} {items[0]['quantity']}개"
                              + (f" 외 {len(items) - 1}건" if len(items) > 1 else "") + f", {total:,}원, {ready} 예정",
                   handoff="mcdonalds", id=oid)


def list_orders(status: Optional[OrderStatus] = None) -> list[Order]:
    """List the user's mobile orders, newest first, with items, prices, ready time and status."""
    return [dict(o) for o in _orders() if status in (None, o["status"])]


@write
def cancel_order(order_id: str) -> Receipt:
    """Cancel an order that is not prepared yet; its coupon comes back and its points are taken back."""
    o, wallet = find(_orders(), order_id), _wallet()
    if o["status"] != "received":
        raise ValueError(f"order is {o['status']}")
    o["status"] = "canceled"
    wallet["points"] = max(0, wallet["points"] - o["points_earned"])
    if o["coupon_id"]:
        wallet["used"].remove(o["coupon_id"])
    return receipt("mcorder", f"주문 번호 {o['order_number']} 취소, {o['total_price']:,}원 환불", id=order_id)


def get_points() -> Points:
    """Get the member's points and the points that expire soon."""
    points = _wallet()["points"]
    return {"points": points, "expiring_points": min(300, points), "expiring_on": "2026-12-31", "earn_rule": "앱 주문 100원마다 5포인트"}


def list_rewards(available_only: bool = False) -> list[Reward]:
    """List free menu items that points can be exchanged for."""
    points = _wallet()["points"]
    rows = [{"id": i, "name": find(_menu(), m)["name"], "points_needed": p, "available": points >= p} for i, m, p in _REWARDS]
    return [r for r in rows if r["available"] or not available_only]


@write
def exchange_points(reward_id: str) -> Receipt:
    """Exchange points for a free-item coupon, which then appears in the coupon list."""
    r, wallet = find(list_rewards(), reward_id), _wallet()
    if not r["available"]:
        raise ValueError(f"{r['name']} needs {r['points_needed']} points, the user has {wallet['points']}")
    wallet["points"] -= r["points_needed"]
    cid, item_id = new_id("coupon"), next(m for i, m, _ in _REWARDS if i == reward_id)
    wallet["coupons"].append((cid, item_id, False, 0, TODAY, "2027-01-15", "포인트 교환 쿠폰"))
    return receipt("coupon", f"{r['points_needed']:,}포인트로 {r['name']} 무료 쿠폰 교환", id=cid)


def list_promotions(date: str = TODAY) -> list[Promotion]:
    """List promotions running on a date."""
    return [dict(p) for p in _PROMOTIONS if p["starts_on"] <= date <= p["ends_on"]]
