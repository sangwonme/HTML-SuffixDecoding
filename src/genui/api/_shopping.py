"""Shared by the shopping apps: types, and one Shop per app that keeps its cart, orders, returns, wishlist, coupons and reviews."""
from __future__ import annotations

from datetime import date as _date, timedelta
from typing import Callable, Literal, Optional, TypedDict, Union

from ._core import NOW, TODAY, USER, Receipt, new_id, receipt, rng, state

Status = Literal["payment_pending", "preparing", "ready_for_pickup", "shipping", "delivered", "canceled"]
ReviewSort = Literal["newest", "highest", "lowest"]
Resolution = Literal["refund", "exchange"]


class CartItem(TypedDict):
    product_id: str
    name: str
    option: Optional[str]  # chosen size or color; None if the product has no options
    price: int             # for one
    quantity: int
    line_total: int


class Cart(TypedDict):
    items: list[CartItem]
    subtotal: int
    coupon_discount: int
    delivery_fee: int
    free_delivery_minimum: Optional[int]
    total: int  # subtotal - coupon_discount + delivery_fee


class TrackingEvent(TypedDict):
    date: str
    time: str
    location: str
    description: str


class Order(TypedDict):
    order_id: str
    item_name: str     # first item, plus how many others
    quantity: int      # of the first item
    total_price: int
    status: Status
    ordered_date: str


class OrderDetail(Order):
    items: list[CartItem]
    subtotal: int
    coupon_discount: int
    delivery_fee: int
    payment_method: str
    delivery_type: str
    address: str                  # delivery address or pickup store
    delivery_note: str
    expected_date: Optional[str]  # None if unpaid or canceled
    expected_time: Optional[str]  # arrives by this time
    return_until: Optional[str]   # last day to request a return; None unless delivered
    tracking: list[TrackingEvent]  # newest first


class Return(TypedDict):
    return_id: str
    order_id: str
    product_id: str
    product_name: str
    resolution: Resolution
    reason: str
    new_option: Optional[str]  # for an exchange to another size or color
    status: Literal["requested", "completed"]
    requested_date: str
    pickup_date: str
    refund_amount: int  # 0 for an exchange


class Coupon(TypedDict):
    coupon_id: str
    name: str
    discount_type: Literal["percent", "amount"]
    discount_value: int
    max_discount: Optional[int]
    min_order_amount: int
    expires_date: str
    status: Literal["available", "used"]


class Review(TypedDict):
    review_id: str
    author: str
    rating: int
    text: str
    date: str


def matches(query: str, *fields: str) -> bool:
    """Every query word appears in the fields, ignoring case, spaces and a plural s."""
    text = "|".join(fields).lower().replace(" ", "")
    return all(w in text or (len(w) > 3 and w.endswith("s") and w[:-1] in text) for w in query.lower().split())


def find(rows: list, key: str, value: str) -> dict:
    """The row with this id, or ValueError."""
    for r in rows:
        if r[key] == value:
            return r
    raise ValueError(f"unknown {key}: {value}")


def pick(row: dict, kind: type) -> dict:
    """Only the fields of a TypedDict (catalog rows also hold private search words)."""
    return {k: row[k] for k in kind.__annotations__}


def days_after(days: int, start: str = TODAY) -> str:
    return (_date.fromisoformat(start) + timedelta(days=days)).isoformat()


def coupon(coupon_id: str, name: str, kind: str, value: int, minimum: int, expires: str, cap: Optional[int] = None) -> Coupon:
    return {"coupon_id": coupon_id, "name": name, "discount_type": kind, "discount_value": value, "max_discount": cap,
            "min_order_amount": minimum, "expires_date": expires, "status": "available"}


class Shop:
    """One app's catalog plus its session data. Lines are (product_id, option, quantity)."""

    def __init__(self, app: str, products: list, fee: Union[int, Callable], free_from: Optional[int], cart: list, saved: list, coupons: list,
                 reviews: list, return_days: int, option_key: Optional[str] = None, english: bool = False):
        self.app, self.products, self.fee, self.free_from = app, products, fee, free_from
        self.reviews_seed, self.return_days, self.option_key, self.english = reviews, return_days, option_key, english
        self._cart, self._saved, self._coupons = cart, saved, coupons
        self._orders: list = []   # filled by seed_order
        self._returns: list = []  # filled by seed_return

    # session data
    def lines(self) -> list:
        return state(f"{self.app}.cart", [list(x) for x in self._cart])

    def orders(self) -> list:
        return state(f"{self.app}.orders", self._orders)

    def returns(self) -> list:
        return state(f"{self.app}.returns", self._returns)

    def coupons(self) -> list:
        return state(f"{self.app}.coupons", self._coupons)

    def saved(self) -> list:
        return state(f"{self.app}.saved", self._saved)

    # lookups
    def product(self, product_id: str) -> dict:
        return find(self.products, "product_id", product_id)

    def order(self, order_id: str) -> dict:
        return find(self.orders(), "order_id", order_id)

    def say(self, korean: str, english: str) -> str:
        return english if self.english else korean

    def won(self, amount: int) -> str:
        return self.say(f"{amount:,}원", f"KRW {amount:,}")

    # cart and bill
    def line(self, product_id: str, quantity: int, option: Optional[str] = None) -> list:
        """A valid cart line, or ValueError."""
        p = self.product(product_id)
        choices = p[self.option_key] if self.option_key else []
        if option is None and len(choices) == 1:
            option = choices[0]
        if option not in (choices or [None]):
            raise ValueError(f"choose an option of {product_id}: {choices}" if choices else f"{product_id} has no options")
        if not 1 <= quantity <= p["stock"]:
            raise ValueError(f"quantity of {product_id} must be 1 to {p['stock']}")
        return [product_id, option, quantity]

    def chosen(self, product_ids: Optional[list]) -> list:
        """Cart lines of these products (default: all)."""
        for i in product_ids or []:
            find([{"product_id": x[0]} for x in self.lines()], "product_id", i)
        return [x for x in self.lines() if product_ids is None or x[0] in product_ids]

    def bill(self, lines: list, coupon_id: Optional[str] = None, fee: Optional[int] = None) -> Cart:
        items = []
        for product_id, option, quantity in lines:
            p = self.product(product_id)
            items.append({"product_id": product_id, "name": p["name"], "option": option, "price": p["price"],
                          "quantity": quantity, "line_total": p["price"] * quantity})
        subtotal, off = sum(i["line_total"] for i in items), 0
        if coupon_id:
            c = find(self.coupons(), "coupon_id", coupon_id)
            if c["status"] != "available" or subtotal < c["min_order_amount"]:
                raise ValueError(f"coupon {coupon_id} is {c['status']} and needs an order of {c['min_order_amount']} or more")
            off = c["discount_value"] if c["discount_type"] == "amount" else subtotal * c["discount_value"] // 1000 * 10
            off = min(off, c["max_discount"] or off, subtotal)
        if fee is None and callable(self.fee):
            fee = self.fee(lines)
        elif fee is None:
            fee = self.fee if self.free_from is None or subtotal < self.free_from else 0
        fee = fee if items else 0
        return {"items": items, "subtotal": subtotal, "coupon_discount": off, "delivery_fee": fee,
                "free_delivery_minimum": self.free_from, "total": subtotal - off + fee}

    def add(self, product_id: str, quantity: int, option: Optional[str] = None) -> Receipt:
        new = self.line(product_id, quantity, option)
        for x in self.lines():
            if x[:2] == new[:2]:
                x[2] = self.line(product_id, x[2] + quantity, new[1])[2]
                break
        else:
            self.lines().append(new)
        label = self.product(product_id)["name"] + (f" ({new[1]})" if new[1] else "")
        return receipt("cart", self.say(f"{label} {quantity}개를 장바구니에 담기", f"Add {quantity} x {label} to the cart"), id=product_id)

    def set_quantity(self, product_id: str, quantity: int, option: Optional[str] = None) -> Receipt:
        rows = [x for x in self.chosen([product_id]) if option in (None, x[1])]
        if len(rows) != 1:
            raise ValueError(f"choose which option of {product_id}: {[x[1] for x in self.chosen([product_id])]}")
        if quantity:
            rows[0][2] = self.line(product_id, quantity, rows[0][1])[2]
        else:
            self.lines().remove(rows[0])
        name, total = self.product(product_id)["name"], self.won(self.bill(self.lines())["total"])
        change = self.say(f"{quantity}개로 변경", f"quantity {quantity}") if quantity else self.say("삭제", "removed")
        return receipt("cart", self.say(f"{name} {change}, 장바구니 총 {total}", f"{name}: {change}, cart total {total}"), id=product_id)

    # orders
    def _record(self, order_id: str, lines: list, bill: Cart, status: str, ordered: str, kind: str, payment: str, expected: tuple,
                events: list, address: str, note: str = "", **extra) -> dict:
        name, n = self.product(lines[0][0])["name"], len(lines) - 1
        return {"order_id": order_id, "item_name": name + (self.say(f" 외 {n}건", f" and {n} more") if n else ""),
                "quantity": lines[0][2], "total_price": bill["total"], "status": status, "ordered_date": ordered,
                "items": bill["items"], "subtotal": bill["subtotal"], "coupon_discount": bill["coupon_discount"],
                "delivery_fee": bill["delivery_fee"], "payment_method": payment, "delivery_type": kind, "address": address,
                "delivery_note": note, "expected_date": expected[0], "expected_time": expected[1],
                "tracking": [{"date": d, "time": t, "location": where, "description": x} for d, t, where, x in events], **extra}

    def seed_order(self, order_id: str, lines: list, status: str, ordered: str, kind: str, payment: str, expected: tuple,
                   events: list, fee: Optional[int] = None, address: str = USER["home"], **extra) -> None:
        self._orders.append(self._record(order_id, lines, self.bill(lines, fee=fee), status, ordered, kind, payment, expected,
                                         events, address, **extra))

    def seed_return(self, return_id: str, order_id: str, product_id: str, resolution: str, reason: str, requested: str,
                    new_option: Optional[str] = None) -> None:
        o = find(self._orders, "order_id", order_id)
        self._returns.append(self._return(return_id, o, product_id, resolution, reason, new_option, requested, "completed"))

    def place(self, lines: list, kind: str, expected: tuple, origin: str, coupon_id: Optional[str] = None, fee: Optional[int] = None,
              address: str = USER["home"], note: str = "", payment: Optional[str] = None, unpaid: bool = False,
              arrival: str = "도착", **extra) -> Receipt:
        """Create an order; a paid one starts as preparing. Every order needs approval in the payment screen."""
        if not lines:
            raise ValueError("the cart is empty")
        if not address.strip():
            raise ValueError("address is empty")
        bill, oid = self.bill(lines, coupon_id, fee), new_id("order")
        if coupon_id:
            find(self.coupons(), "coupon_id", coupon_id)["status"] = "used"
        paid = [] if unpaid else [(TODAY, NOW[11:], origin, self.say("결제 완료, 상품 준비 중", "Payment received, preparing the order"))]
        o = self._record(oid, lines, bill, "payment_pending" if unpaid else "preparing", TODAY, kind,
                         payment or self.say("등록된 카드", "Saved card"), (None, None) if unpaid else expected, paid, address, note,
                         coupon_id=coupon_id, **extra)
        self.orders().insert(0, o)
        when = self.say(f", {expected[0]} {expected[1]}까지 {arrival} 예정", f", arrives by {expected[0]}")
        return receipt("order", self.say(f"{o['item_name']} 주문, 총 {self.won(bill['total'])}, {kind}, {address}{when}",
                                         f"Order {o['item_name']}, total {self.won(bill['total'])}, {kind}, {address}{when}"),
                       handoff="apple_pay" if unpaid else self.app, id=oid)

    def place_cart(self, product_ids: Optional[list], **kw) -> Receipt:
        """Order cart lines and take them out of the cart."""
        lines = self.chosen(product_ids)
        done = self.place([list(x) for x in lines], **kw)
        self.lines()[:] = [x for x in self.lines() if x not in lines]
        return done

    def list_orders(self, query: str, status: Optional[str], limit: int = 10) -> list:
        rows = [o for o in self.orders() if matches(query, *[i["name"] for i in o["items"]]) and status in (None, o["status"])]
        return [pick(o, Order) for o in sorted(rows, key=lambda o: o["ordered_date"], reverse=True)[:limit]]

    def _return_until(self, o: dict) -> Optional[str]:
        return days_after(self.return_days, o["tracking"][0]["date"]) if o["status"] == "delivered" else None

    def get_order(self, order_id: str) -> OrderDetail:
        o = self.order(order_id)
        return pick({**o, "return_until": self._return_until(o)}, OrderDetail)

    def cancel(self, order_id: str) -> Receipt:
        o = self.order(order_id)
        if o["status"] not in ("payment_pending", "preparing", "ready_for_pickup"):
            raise ValueError(f"{order_id} is {o['status']} and cannot be canceled")
        refund = 0 if o["status"] == "payment_pending" else o["total_price"]
        if o.get("coupon_id"):
            find(self.coupons(), "coupon_id", o["coupon_id"])["status"] = "available"
        where = o["tracking"][0]["location"] if o["tracking"] else ""
        event = {"date": TODAY, "time": NOW[11:], "location": where, "description": self.say("주문 취소", "Order canceled")}
        o.update(status="canceled", expected_date=None, expected_time=None, tracking=[event] + o["tracking"])
        return receipt("order", self.say(f"{o['item_name']} 주문 취소, 환불 {self.won(refund)}",
                                         f"Cancel {o['item_name']}, refund {self.won(refund)}"), id=order_id)

    # returns
    def _return(self, rid: str, o: dict, product_id: str, resolution: str, reason: str, new_option: Optional[str],
                requested: str, status: str) -> Return:
        rows = [i for i in o["items"] if i["product_id"] == product_id]
        paid = sum(i["line_total"] for i in rows)
        if not rows:
            raise ValueError(f"{product_id} is not in {o['order_id']}")
        refund = paid - round(o["coupon_discount"] * paid / o["subtotal"]) if resolution == "refund" else 0
        return {"return_id": rid, "order_id": o["order_id"], "product_id": product_id, "product_name": rows[0]["name"],
                "resolution": resolution, "reason": reason, "new_option": new_option, "status": status,
                "requested_date": requested, "pickup_date": days_after(1, requested), "refund_amount": refund}

    def request_return(self, order_id: str, product_id: str, reason: str, resolution: str, new_option: Optional[str] = None) -> Receipt:
        o = self.order(order_id)
        until = self._return_until(o)
        if until is None or until < TODAY:
            raise ValueError(f"{order_id} is {o['status']}" + (f"; returns closed on {until}" if until else ", not delivered"))
        if any((r["order_id"], r["product_id"]) == (order_id, product_id) for r in self.returns()):
            raise ValueError(f"a return of {product_id} from {order_id} was already requested")
        if new_option is not None:
            if resolution != "exchange":
                raise ValueError("a new option needs resolution='exchange'")
            self.line(product_id, 1, new_option)
        r = self._return("", o, product_id, resolution, reason, new_option, TODAY, "requested")
        r["return_id"] = new_id("return")
        self.returns().insert(0, r)
        result = (self.say(f"환불 {self.won(r['refund_amount'])}", f"refund {self.won(r['refund_amount'])}") if resolution == "refund"
                  else self.say("교환", "exchange") + (f" → {new_option}" if new_option else ""))
        return receipt("return", self.say(f"{r['product_name']} {result} 신청, {r['pickup_date']} 수거",
                                          f"Return {r['product_name']}, {result}, pickup on {r['pickup_date']}"), id=r["return_id"])

    # wishlist, coupons, reviews
    def save(self, product_id: str, saved: bool) -> Receipt:
        name, ids = self.product(product_id)["name"], self.saved()
        if product_id in ids:
            ids.remove(product_id)
        if saved:
            ids.insert(0, product_id)
        return receipt("saved", self.say(f"{name} {'찜하기' if saved else '찜 해제'}",
                                         f"{'Save' if saved else 'Unsave'} {name}"), id=product_id)

    def wishlist(self, kind: type) -> list:
        return [pick(self.product(i), kind) for i in self.saved()]

    def list_coupons(self, order_amount: Optional[int]) -> list:
        return [dict(c) for c in self.coupons() if c["status"] == "available"
                and (order_amount is None or c["min_order_amount"] <= order_amount)]

    def reviews(self, product_id: str, sort: str = "newest", limit: int = 5, kind: type = Review, **want) -> list:
        """Reviews of a product; want = extra fields that must match, e.g. size="M"."""
        self.product(product_id)
        g = rng(self.app, "review", product_id)
        rows = [{"review_id": f"{product_id}-r{n}", "date": days_after(-n * 9 - g.randint(0, 8)), **r}
                for n, r in enumerate(g.sample(self.reviews_seed, len(self.reviews_seed)), 0)]
        rows = [r for r in state(f"{self.app}.reviews", []) if r["product_id"] == product_id][::-1] + rows
        rows = [r for r in rows if all(v is None or r[k] == v for k, v in want.items())]
        if sort != "newest":
            rows.sort(key=lambda r: r["rating"], reverse=sort == "highest")
        return [pick(r, kind) for r in rows[:limit]]

    def post_review(self, order_id: str, product_id: str, rating: int, text: str, **extra) -> Receipt:
        o, mine = self.order(order_id), state(f"{self.app}.reviews", [])
        item = find(o["items"], "product_id", product_id)
        if o["status"] != "delivered" or not 1 <= rating <= 5 or not text.strip():
            raise ValueError("a review needs a delivered order, a rating of 1-5 and text")
        if any((r["order_id"], r["product_id"]) == (order_id, product_id) for r in mine):
            raise ValueError(f"{product_id} from {order_id} already has a review")
        rid = new_id("review")
        mine.append({"review_id": rid, "order_id": order_id, "product_id": product_id, "author": USER["name"], "rating": rating,
                     "text": text, "date": TODAY, **extra})
        return receipt("review", self.say(f"{item['name']} 리뷰 {rating}점: {text}", f"{item['name']}, {rating} stars: {text}"), id=rid)
