"""Apple Pay and Wallet: checkouts, cards, payment history, passes and settings."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from . import _finance as f
from . import coupang
from ._core import USER, Receipt, new_id, receipt, state, write
from ._finance import find

Network = Literal["Visa", "Mastercard", "Amex"]
PassType = Literal["boarding_pass", "event_ticket", "coupon", "membership"]


class Card(TypedDict):
    id: str
    name: str
    network: str
    last4: str
    is_default: bool


class CheckoutItem(TypedDict):
    name: str
    quantity: int
    price: int  # for the whole line


class Checkout(TypedDict):
    id: str
    merchant: str
    items: list[CheckoutItem]
    shipping_fee: int
    total: int


class Payment(TypedDict):
    id: str
    date: str
    time: str
    merchant: str
    category: str
    amount: int
    card_name: str
    card_last4: str


class Pass(TypedDict):
    id: str
    type: PassType
    title: str
    organization: str
    date: Optional[str]  # day of the flight or event, or expiry date
    time: Optional[str]


class PassField(TypedDict):
    label: str
    value: str


class PassDetail(Pass):
    fields: list[PassField]
    barcode_url: str


class WalletSettings(TypedDict):
    default_card: str
    express_transit_card: Optional[str]  # works without Face ID on buses and subways
    shipping_address: str
    contact_phone: str  # masked
    double_click_side_button: bool


_CARDS = [{"id": i, "key": k, "name": f.CARDS[k]["name"], "network": f.CARDS[k]["network"], "last4": f.CARDS[k]["last4"]}
          for i, k in (("ac1", "hyundai"), ("ac2", "shinhan"), ("ac3", "kb_check"))]
_CHECKOUTS = [  # id, merchant, search aliases, items, shipping fee
    ("ap2", "골목분식", "alley snack bar", [("떡볶이 세트", 2, 19000)], 3000),
    ("ap3", "들꽃화원", "wildflower garden", [("겨울 꽃다발", 1, 16500), ("메시지 카드", 1, 4900)], 2500),
    ("ap4", "모퉁이서점", "corner bookstore", [("천문학 그림책 세트", 1, 45900)], 0),
]
_PASSES = [  # id, type, title, organization, date, time, fields
    ("ps1", "boarding_pass", "GMP → CJU", "Blue Sky Air", "2026-12-24", "09:20",
     [("Flight", "BS 1027"), ("Gate", "7"), ("Boarding", "08:50"), ("Seat", "14A"), ("Passenger", "Minseo")]),
    ("ps2", "event_ticket", "Winter Indie Concert", "Hongdae Live Hall", "2026-12-20", "19:00",
     [("Section", "B"), ("Row", "5"), ("Seat", "12"), ("Doors open", "18:00")]),
    ("ps3", "event_ticket", "Light and Shadow Exhibition", "City Art Center", "2026-12-27", "14:00", [("Entry", "14:00-15:00"), ("Admit", "2")]),
    ("ps4", "coupon", "Free Size Upgrade", "Corner Coffee", "2026-12-31", None, [("Offer", "One free size upgrade"), ("Code", "UP-4471")]),
    ("ps5", "membership", "Gym Membership", "Sinchon Fitness", "2027-03-31", None, [("Member", "Minseo"), ("Level", "Standard"), ("Number", "****-2085")]),
]
_SETTINGS = {"default_card_id": "ac1", "express_card_id": None, "shipping_address": USER["home"], "contact_phone": "010-****-2741",
             "double_click_side_button": True}


def _cards() -> list:
    return state("apple_pay.cards", _CARDS)


def _settings() -> dict:
    return state("apple_pay.settings", _SETTINGS)


def list_checkouts(merchant: str = "") -> list[Checkout]:
    """List orders waiting for payment, optionally for one merchant (Korean or English name)."""
    orders = [(f"ap-{o['order_id']}", "쿠팡", "coupang", [(o["item_name"], o["quantity"], o["total_price"])], 0)
              for o in coupang.list_orders(status="payment_pending")]
    return [{"id": i, "merchant": m, "items": [{"name": n, "quantity": q, "price": p} for n, q, p in items],
             "shipping_fee": fee, "total": sum(p for _, _, p in items) + fee}
            for i, m, alias, items, fee in orders + _CHECKOUTS
            if merchant.lower() in f"{m} {alias}" and i not in state("apple_pay.paid", [])]


@write
def pay_checkout(checkout_id: str, card_id: Optional[str] = None) -> Receipt:
    """Pay a waiting order with a Wallet card (the default card if none is given); the user approves it with Face ID on iPhone."""
    order, card = find(list_checkouts(), checkout_id, "checkout_id"), find(_cards(), card_id or _settings()["default_card_id"], "card_id")
    payment_id = f.charge_card(card["key"], order["merchant"], order["total"], "식비" if checkout_id == "ap2" else "쇼핑", "apple_pay")
    state("apple_pay.paid", []).append(checkout_id)
    mark_paid = getattr(coupang, "_mark_paid", None)
    if order["merchant"] == "쿠팡" and mark_paid:
        mark_paid(checkout_id[len("ap-"):])
    return receipt("pay", f"{order['merchant']} {order['total']:,}원, {card['name']} (•••• {card['last4']}) 결제", "apple_pay", id=payment_id)


def list_transactions(card_id: Optional[str] = None, merchant: str = "", month: Optional[str] = None, limit: int = 10) -> list[Payment]:
    """List Apple Pay payments, newest first; filter by card, merchant and month (YYYY-MM)."""
    cards = {c["key"]: c for c in state("apple_pay.removed", []) + _cards()}
    key = find(_cards(), card_id, "card_id")["key"] if card_id else None
    if month:
        f.check_month(month)
    return [{**{k: c[k] for k in ("id", "date", "time", "merchant", "category", "amount")}, "card_name": cards[c["card"]]["name"],
             "card_last4": cards[c["card"]]["last4"]}
            for c in reversed(f.charges()) if c["via"] == "apple_pay" and key in (None, c["card"]) and merchant in c["merchant"]
            and (not month or c["date"][:7] == month)][:limit]


def list_cards() -> list[Card]:
    """List the payment cards in the user's Wallet, default card first."""
    default = _settings()["default_card_id"]
    rows = [{"id": c["id"], "name": c["name"], "network": c["network"], "last4": c["last4"], "is_default": c["id"] == default} for c in _cards()]
    return sorted(rows, key=lambda c: not c["is_default"])


@write
def add_card(name: str, network: Network, last4: str) -> Receipt:
    """Add a card to Wallet; the user scans the full number on iPhone, so only the last 4 digits are passed."""
    if not name.strip() or len(last4) != 4 or not last4.isdigit():
        raise ValueError("a card needs a name and exactly 4 last digits")
    if last4 in {c["last4"] for c in _cards()}:
        raise ValueError(f"a card ending in {last4} is already in Wallet")
    cid = new_id("card")
    _cards().append({"id": cid, "key": cid, "name": name, "network": network, "last4": last4})
    return receipt("card", f"{name} (•••• {last4}) 추가", "apple_pay", id=cid)


@write
def remove_card(card_id: str) -> Receipt:
    """Remove a card from Wallet; if it was the default, the next card becomes the default."""
    c = find(_cards(), card_id, "card_id")
    if len(_cards()) == 1:
        raise ValueError("the last card cannot be removed")
    _cards().remove(c)
    state("apple_pay.removed", []).append(c)
    s = _settings()
    if s["default_card_id"] == card_id:
        s["default_card_id"] = _cards()[0]["id"]
    if s["express_card_id"] == card_id:
        s["express_card_id"] = None
    return receipt("card", f"{c['name']} (•••• {c['last4']}) 삭제", id=card_id)


@write
def set_default_card(card_id: str) -> Receipt:
    """Choose the card that Apple Pay uses first."""
    c = find(_cards(), card_id, "card_id")
    _settings()["default_card_id"] = card_id
    return receipt("card", f"기본 카드: {c['name']} (•••• {c['last4']})", id=card_id)


def list_passes(type: Optional[PassType] = None) -> list[Pass]:
    """List boarding passes, event tickets, coupons and membership cards in Wallet, earliest date first."""
    removed = state("apple_pay.removed_passes", [])
    rows = [{"id": i, "type": t, "title": n, "organization": o, "date": d, "time": h} for i, t, n, o, d, h, _ in _PASSES if i not in removed]
    return sorted((p for p in rows if type in (None, p["type"])), key=lambda p: p["date"])


def get_pass(pass_id: str) -> PassDetail:
    """Get a pass with its seat, gate or code and its barcode."""
    p = find(list_passes(), pass_id, "pass_id")
    fields = next(x[-1] for x in _PASSES if x[0] == pass_id)
    return {**p, "fields": [{"label": a, "value": b} for a, b in fields], "barcode_url": f"/img/apple_pay/{pass_id}.png"}


@write
def remove_pass(pass_id: str) -> Receipt:
    """Remove a pass from Wallet."""
    p = find(list_passes(), pass_id, "pass_id")
    state("apple_pay.removed_passes", []).append(pass_id)
    return receipt("pass", f"{p['title']} ({p['organization']}) 삭제", id=pass_id)


def get_settings() -> WalletSettings:
    """Get the default card, express transit card, shipping address and other Apple Pay settings."""
    s, names = _settings(), {c["id"]: f"{c['name']} (•••• {c['last4']})" for c in _cards()}
    return {"default_card": names[s["default_card_id"]], "express_transit_card": names.get(s["express_card_id"]),
            "shipping_address": s["shipping_address"], "contact_phone": s["contact_phone"], "double_click_side_button": s["double_click_side_button"]}


@write
def update_settings(express_transit_card_id: Optional[str] = None, shipping_address: Optional[str] = None,
                    double_click_side_button: Optional[bool] = None) -> Receipt:
    """Change the express transit card, shipping address or side-button shortcut; leave out what stays the same."""
    if express_transit_card_id:
        find(_cards(), express_transit_card_id, "card_id")
    new = {"express_card_id": express_transit_card_id, "shipping_address": shipping_address, "double_click_side_button": double_click_side_button}
    new = {k: v for k, v in new.items() if v is not None}
    if not new:
        raise ValueError("nothing to change")
    _settings().update(new)
    return receipt("settings", "Apple Pay 설정 변경: " + ", ".join(f"{k}={v}" for k, v in new.items()))
