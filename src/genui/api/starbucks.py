"""스타벅스: stores, menu, Siren Order (order ahead, pick up in store), card, stars, coupons and gifts."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from ._core import CONTACTS, NOW, TODAY, Place, Receipt, new_id, receipt, rng, state, write
from ._food import after, distance_m, find

Temperature = Literal["hot", "iced"]
Size = Literal["tall", "grande", "venti"]
Service = Literal["드라이브 스루", "리저브", "주차", "반려동물 동반"]
Reward = Literal["size_up", "tall_americano", "any_drink"]


class Store(Place):
    distance_m: int
    open_until: str
    wait_minutes: int


class StoreDetail(Store):
    open_time: str
    phone: str
    services: list[Service]
    image_url: str


class SizePrice(TypedDict):
    size: Size
    volume_ml: int
    price: int


class Drink(TypedDict):
    id: str
    name: str
    name_en: str
    category: str
    temperatures: list[Temperature]
    sizes: list[SizePrice]


class Food(TypedDict):
    id: str
    name: str
    name_en: str
    category: str
    price: int


class Nutrition(TypedDict):
    item_id: str
    name: str
    serving: str
    kcal: int
    sugar_g: int
    protein_g: int
    caffeine_mg: int
    allergens: list[str]


class Order(TypedDict):
    id: str
    order_number: str
    store_name: str
    item: str
    quantity: int
    total_price: int
    coupon_id: Optional[str]
    date: str
    time: str
    ready_time: str
    status: Literal["preparing", "picked_up", "canceled"]


class MyMenu(TypedDict):
    id: str
    nickname: str
    drink_id: str
    drink_name: str
    temperature: Temperature
    size: Size
    price: int


class Card(TypedDict):
    name: str
    card_number: str
    balance: int


class RewardOption(TypedDict):
    reward: Reward
    name: str
    stars_needed: int
    available: bool


class Rewards(TypedDict):
    level: str
    level_until: str
    stars: int
    options: list[RewardOption]


class Coupon(TypedDict):
    id: str
    name: str
    max_discount: int
    expires_on: str


class Gift(TypedDict):
    id: str
    direction: Literal["received", "sent"]
    friend: str
    item: str
    message: str
    date: str


_STORES = [
    ("sb1", "스타벅스 신촌점", "서울 서대문구 연세로 10", 37.5563, 126.9372, "22:00", 6, ["리저브"]),
    ("sb2", "스타벅스 이대점", "서울 서대문구 이화여대길 24", 37.5578, 126.9460, "21:30", 4, ["반려동물 동반"]),
    ("sb3", "스타벅스 홍대입구점", "서울 마포구 양화로 160", 37.5568, 126.9237, "23:00", 12, ["리저브", "주차"]),
    ("sb4", "스타벅스 서울역점", "서울 중구 한강대로 405", 37.5547, 126.9707, "22:00", 9, ["주차"]),
    ("sb5", "스타벅스 강남점", "서울 강남구 강남대로 390", 37.4980, 127.0277, "23:00", 15, ["리저브", "주차"]),
    ("sb6", "스타벅스 망원DT점", "서울 마포구 월드컵로 90", 37.5560, 126.9060, "22:00", 8, ["드라이브 스루", "주차"]),
]
_DRINKS = [  # id, name, English name, category, temperatures, tall price, then per tall: kcal, sugar g, protein g, caffeine mg, allergens
    ("d1", "카페 아메리카노", "Caffe Americano", "에스프레소", ["hot", "iced"], 4700, 10, 0, 1, 150, []),
    ("d2", "카페 라떼", "Caffe Latte", "에스프레소", ["hot", "iced"], 5200, 180, 13, 10, 75, ["우유"]),
    ("d3", "카라멜 마키아또", "Caramel Macchiato", "에스프레소", ["hot", "iced"], 6100, 200, 22, 8, 75, ["우유"]),
    ("d4", "디카페인 카페 아메리카노", "Decaf Caffe Americano", "에스프레소", ["hot", "iced"], 5000, 10, 0, 1, 5, []),
    ("d5", "콜드 브루", "Cold Brew", "콜드 브루", ["iced"], 4900, 5, 0, 0, 155, []),
    ("d6", "자바 칩 프라푸치노", "Java Chip Frappuccino", "프라푸치노", ["iced"], 6300, 340, 42, 6, 100, ["우유", "대두", "밀"]),
    ("d7", "얼 그레이 티", "Earl Grey Tea", "티", ["hot", "iced"], 4500, 0, 0, 0, 50, []),
    ("d8", "시그니처 초콜릿", "Signature Chocolate", "기타", ["hot", "iced"], 5700, 380, 40, 11, 15, ["우유", "대두"]),
    ("d9", "바닐라 크림 콜드 브루", "Vanilla Cream Cold Brew", "콜드 브루", ["iced"], 5800, 125, 11, 3, 150, ["우유"]),
    ("d10", "유자 민트 티", "Yuja Mint Tea", "티", ["hot", "iced"], 5900, 140, 30, 0, 0, []),
]
_FOODS = [  # id, name, English name, category, price, kcal, sugar g, protein g, allergens
    ("f1", "버터 크루아상", "Butter Croissant", "베이커리", 4500, 300, 5, 6, ["밀", "우유", "계란"]),
    ("f2", "블루베리 베이글", "Blueberry Bagel", "베이커리", 3500, 290, 9, 10, ["밀"]),
    ("f3", "햄 치즈 샌드위치", "Ham & Cheese Sandwich", "샌드위치", 5900, 420, 6, 21, ["밀", "우유", "돼지고기"]),
    ("f4", "닭가슴살 샐러드", "Chicken Breast Salad", "샐러드", 6900, 230, 5, 22, ["닭고기", "대두"]),
    ("f5", "클래식 치즈 케이크", "Classic Cheesecake", "케이크", 7200, 430, 25, 8, ["우유", "계란", "밀"]),
    ("f6", "초콜릿 쿠키", "Chocolate Cookie", "베이커리", 3300, 260, 18, 3, ["밀", "우유", "대두"]),
]
_REWARDS = {"size_up": ("사이즈업 쿠폰", 5, 600), "tall_americano": ("카페 아메리카노 Tall 쿠폰", 8, 4700),
            "any_drink": ("제조 음료 쿠폰", 12, 8000)}  # name, stars, largest discount
_COUPONS = [
    {"id": "sc1", "name": "Jiho님의 선물: 카페 라떼 Tall", "max_discount": 5200, "expires_on": "2027-03-10"},
    {"id": "sc2", "name": "겨울맞이 음료 1,000원 할인", "max_discount": 1000, "expires_on": "2026-12-31"},
]
_ORDERS = [
    {"id": "so1", "order_number": "A-08", "store_name": "스타벅스 신촌점", "item": "Iced 카페 라떼 Grande", "quantity": 1, "total_price": 5800,
     "coupon_id": None, "date": "2026-12-14", "time": "08:40", "ready_time": "08:47", "status": "picked_up"},
    {"id": "so2", "order_number": "B-12", "store_name": "스타벅스 홍대입구점", "item": "클래식 치즈 케이크", "quantity": 2, "total_price": 14400,
     "coupon_id": None, "date": "2026-12-06", "time": "15:10", "ready_time": "15:22", "status": "picked_up"},
]
_GIFTS = [
    {"id": "sg1", "direction": "received", "friend": "Jiho", "item": "카페 라떼 Tall", "message": "시험 끝난 거 축하해!", "date": "2026-12-10"},
    {"id": "sg2", "direction": "sent", "friend": "Caitlin", "item": "얼 그레이 티 Grande", "message": "생일 축하해", "date": "2026-11-03"},
]


def _card() -> Card:
    return state("starbucks.card", {"name": "겨울 하늘 카드", "card_number": "****-****-****-4821", "balance": 32400})


def _wallet() -> dict:
    return state("starbucks.wallet", {"stars": 14, "coupons": _COUPONS, "used": []})


def _my_menus() -> list[MyMenu]:
    return state("starbucks.my_menus", [{"id": "sm1", "nickname": "아침 커피", "drink_id": "d1", "drink_name": "카페 아메리카노",
                                         "temperature": "hot", "size": "grande", "price": 5300}])


def _price(drink_id: str, temperature: Temperature, size: Size) -> int:
    drink = find(search_drinks(), drink_id)
    if temperature not in drink["temperatures"]:
        raise ValueError(f"{drink['name']} is not available {temperature}")
    return next(s["price"] for s in drink["sizes"] if s["size"] == size)


def _order(store_id: str, item: str, unit_price: int, quantity: int, coupon_id: Optional[str] = None) -> Receipt:
    store, card, wallet = find(search_stores(), store_id), _card(), _wallet()
    if quantity < 1:
        raise ValueError("quantity must be at least 1")
    total = unit_price * quantity - (min(unit_price, find(list_coupons(), coupon_id)["max_discount"]) if coupon_id else 0)
    if total > card["balance"]:
        raise ValueError(f"the card balance is {card['balance']}원 but the order costs {total}원; charge the card first")
    card["balance"] -= total
    wallet["stars"] += 1
    if coupon_id:
        wallet["used"].append(coupon_id)
    oid = new_id("siren")
    number, ready = f"A-{rng(store_id, oid).randint(10, 99)}", after(store["wait_minutes"] + quantity - 1)
    state("starbucks.orders", _ORDERS).insert(0, {
        "id": oid, "order_number": number, "store_name": store["name"], "item": item, "quantity": quantity, "total_price": total,
        "coupon_id": coupon_id, "date": TODAY, "time": NOW[11:], "ready_time": ready, "status": "preparing"})
    return receipt("siren", f"주문 번호 {number}, {store['name']}, {item} {quantity}개, {total:,}원, 준비 예정 {ready}", id=oid)


def search_stores(query: str = "", service: Optional[Service] = None) -> list[Store]:
    """Search Siren Order stores by name, address or service, nearest to the user first."""
    found = [{"id": i, "name": n, "category": "카페", "address": a, "lat": la, "lng": ln, "distance_m": distance_m(la, ln),
              "open_until": o, "wait_minutes": w}
             for i, n, a, la, ln, o, w, s in _STORES if query in n + a and (service is None or service in s)]
    return sorted(found, key=lambda s: s["distance_m"])


def get_store(store_id: str) -> StoreDetail:
    """Get a store's opening hours, phone and services (드라이브 스루, 리저브, 주차, 반려동물 동반)."""
    services = {s[0]: s[7] for s in _STORES}
    return {**find(search_stores(), store_id), "open_time": "07:00", "phone": f"02-0000-{rng('sb', store_id).randint(1000, 9999)}",
            "services": services[store_id], "image_url": f"/img/starbucks/{store_id}.jpg"}


def search_drinks(query: str = "") -> list[Drink]:
    """Search drinks by Korean or English name or category (e.g. "Americano"), with the price of each size."""
    return [{"id": d[0], "name": d[1], "name_en": d[2], "category": d[3], "temperatures": d[4],
             "sizes": [{"size": "tall", "volume_ml": 355, "price": d[5]}, {"size": "grande", "volume_ml": 473, "price": d[5] + 600},
                       {"size": "venti", "volume_ml": 591, "price": d[5] + 1200}]}
            for d in _DRINKS if query.lower() in f"{d[1]} {d[2]} {d[3]}".lower()]


def search_foods(query: str = "") -> list[Food]:
    """Search bakery, sandwiches, salads and cakes by Korean or English name or category."""
    return [{"id": f[0], "name": f[1], "name_en": f[2], "category": f[3], "price": f[4]}
            for f in _FOODS if query.lower() in f"{f[1]} {f[2]} {f[3]}".lower()]


def get_nutrition(item_id: str, size: Size = "tall") -> Nutrition:
    """Get calories, sugar, protein, caffeine and allergens of a drink in a size, or of a food."""
    for d in _DRINKS:
        if d[0] == item_id:
            ml = {"tall": 355, "grande": 473, "venti": 591}[size]
            kcal, sugar, protein, caffeine = (round(v * ml / 355) for v in d[6:10])
            return {"item_id": item_id, "name": d[1], "serving": f"{size.capitalize()} {ml}ml", "kcal": kcal, "sugar_g": sugar,
                    "protein_g": protein, "caffeine_mg": caffeine, "allergens": d[10]}
    for f in _FOODS:
        if f[0] == item_id:
            return {"item_id": item_id, "name": f[1], "serving": "1개", "kcal": f[5], "sugar_g": f[6], "protein_g": f[7],
                    "caffeine_mg": 0, "allergens": f[8]}
    raise ValueError(f"unknown item_id: {item_id}")


@write
def order_drink(store_id: str, drink_id: str, temperature: Temperature, size: Size = "tall", quantity: int = 1,
                extra_shots: int = 0, personal_cup: bool = False, coupon_id: Optional[str] = None) -> Receipt:
    """Place a Siren Order for pickup; paid from the registered Starbucks card, the summary has order number and ready time."""
    price = _price(drink_id, temperature, size)
    if not 0 <= extra_shots <= 5:
        raise ValueError("extra_shots must be 0-5")
    item = f"{temperature.capitalize()} {find(search_drinks(), drink_id)['name']} {size.capitalize()}"
    options = ([f"샷 {extra_shots} 추가"] if extra_shots else []) + (["개인 컵"] if personal_cup else [])
    item += f" ({', '.join(options)})" if options else ""
    return _order(store_id, item, price + 800 * extra_shots - 400 * personal_cup, quantity, coupon_id)


@write
def order_food(store_id: str, food_id: str, quantity: int = 1) -> Receipt:
    """Order a food item for pickup, paid from the registered Starbucks card."""
    food = find(search_foods(), food_id)
    return _order(store_id, food["name"], food["price"], quantity)


def list_orders(status: Optional[Literal["preparing", "picked_up", "canceled"]] = None) -> list[Order]:
    """List the user's Siren Orders, newest first, with order number, ready time and status."""
    return [dict(o) for o in state("starbucks.orders", _ORDERS) if status in (None, o["status"])]


@write
def cancel_order(order_id: str) -> Receipt:
    """Cancel a Siren Order that is still being prepared; the card, star and coupon are restored."""
    o, wallet = find(state("starbucks.orders", _ORDERS), order_id), _wallet()
    if o["status"] != "preparing":
        raise ValueError(f"order is {o['status']}")
    o["status"] = "canceled"
    _card()["balance"] += o["total_price"]
    wallet["stars"] = max(0, wallet["stars"] - 1)
    if o["coupon_id"]:
        wallet["used"].remove(o["coupon_id"])
    return receipt("siren", f"주문 번호 {o['order_number']} 취소, {o['total_price']:,}원을 카드로 환불", id=order_id)


def list_my_menus() -> list[MyMenu]:
    """List the user's saved drinks (나만의 메뉴) with temperature, size and price."""
    return [dict(m) for m in _my_menus()]


@write
def save_my_menu(drink_id: str, temperature: Temperature, size: Size = "tall", nickname: str = "") -> Receipt:
    """Save a drink with its temperature and size to My Menu."""
    price, name, mid = _price(drink_id, temperature, size), find(search_drinks(), drink_id)["name"], new_id("mymenu")
    _my_menus().append({"id": mid, "nickname": nickname or name, "drink_id": drink_id, "drink_name": name,
                        "temperature": temperature, "size": size, "price": price})
    return receipt("mymenu", f"나만의 메뉴 저장: {temperature.capitalize()} {name} {size.capitalize()}", id=mid)


@write
def delete_my_menu(my_menu_id: str) -> Receipt:
    """Delete a drink from My Menu."""
    m = find(_my_menus(), my_menu_id)
    _my_menus().remove(m)
    return receipt("mymenu", f"나만의 메뉴 삭제: {m['nickname']}", id=my_menu_id)


def get_card() -> Card:
    """Get the registered Starbucks card and its balance."""
    return dict(_card())


@write
def charge_card(amount: int) -> Receipt:
    """Charge the Starbucks card with 10,000-550,000 won in steps of 1,000; payment is approved in the Starbucks app."""
    card = _card()
    if not 10000 <= amount <= 550000 or amount % 1000 or card["balance"] + amount > 550000:
        raise ValueError("charge 10,000-550,000 won in steps of 1,000; the balance can be at most 550,000")
    card["balance"] += amount
    return receipt("charge", f"{card['name']} {amount:,}원 충전, 충전 후 잔액 {card['balance']:,}원", handoff="starbucks")


def get_rewards() -> Rewards:
    """Get the membership level, number of stars and what the stars can be exchanged for."""
    stars = _wallet()["stars"]
    return {"level": "Gold", "level_until": "2027-08-31", "stars": stars,
            "options": [{"reward": k, "name": n, "stars_needed": s, "available": stars >= s} for k, (n, s, _) in _REWARDS.items()]}


@write
def exchange_stars(reward: Reward) -> Receipt:
    """Exchange stars for a coupon that order_drink accepts."""
    wallet, (name, stars, value) = _wallet(), _REWARDS[reward]
    if wallet["stars"] < stars:
        raise ValueError(f"{name} needs {stars} stars, the user has {wallet['stars']}")
    wallet["stars"] -= stars
    cid = new_id("coupon")
    wallet["coupons"].append({"id": cid, "name": name, "max_discount": value, "expires_on": "2027-01-15"})
    return receipt("coupon", f"별 {stars}개로 {name} 교환", id=cid)


def list_coupons() -> list[Coupon]:
    """List the user's unused drink coupons, including gifts; each takes up to max_discount off one drink."""
    return [dict(c) for c in _wallet()["coupons"] if c["id"] not in _wallet()["used"]]


def list_gifts(direction: Optional[Literal["received", "sent"]] = None) -> list[Gift]:
    """List gifts the user received from or sent to friends, newest first."""
    return [dict(g) for g in state("starbucks.gifts", _GIFTS) if direction in (None, g["direction"])]


@write
def send_gift(friend: str, drink_id: str, size: Size = "tall", message: str = "") -> Receipt:
    """Send a friend a drink coupon; payment is approved in the Starbucks app."""
    if friend not in CONTACTS:
        raise ValueError(f"unknown friend: {friend}")
    drink = find(search_drinks(), drink_id)
    item, price = f"{drink['name']} {size.capitalize()}", _price(drink_id, drink["temperatures"][0], size)
    gid = new_id("gift")
    state("starbucks.gifts", _GIFTS).insert(0, {"id": gid, "direction": "sent", "friend": friend, "item": item, "message": message,
                                                "date": TODAY})
    return receipt("gift", f"{friend}님에게 {item} 선물, {price:,}원" + (f", \"{message}\"" if message else ""), handoff="starbucks", id=gid)
