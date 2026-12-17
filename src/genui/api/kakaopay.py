"""카카오페이: wallet money, sending, splitting and requesting money, bills and memberships."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from . import _finance as f, kakaotalk
from ._core import TODAY, Receipt, new_id, receipt, state, write
from ._finance import AccountEntry, positive


class BillSplit(TypedDict):
    total_amount: int
    people: int             # friends, plus the user when include_me
    friends: list[str]
    amount_per_friend: int  # what each friend is asked for
    my_amount: int          # the user's share, including any won left over by rounding


class Wallet(TypedDict):
    money_balance: int
    linked_account: str          # source of top-ups
    linked_account_balance: int
    pay_barcode_url: str


class FriendPayment(TypedDict):
    name: str
    paid: bool


class SentRequest(TypedDict):
    id: str
    date: str
    memo: str
    amount_per_friend: int
    friends: list[FriendPayment]
    collected_amount: int
    remaining_amount: int
    status: Literal["waiting", "completed", "canceled"]
    reminders_sent: int


class ReceivedRequest(TypedDict):
    id: str
    date: str
    friend: str
    amount: int
    memo: str
    status: Literal["waiting", "paid", "rejected"]


class Bill(TypedDict):
    id: str
    name: str
    month: str
    amount: int
    due_date: str
    status: Literal["unpaid", "paid"]
    paid_date: Optional[str]


class Membership(TypedDict):
    id: str
    name: str
    number: str  # masked
    points: int
    barcode_url: str


_LINKED = "kb"
_SENT = [
    {"id": "sr1", "date": "2026-12-12", "memo": "떡볶이", "amount_per_friend": 9000, "reminders_sent": 0, "canceled": False,
     "friends": [{"name": "Jaeseung", "paid": True}, {"name": "Caitlin", "paid": False}, {"name": "Geonwoo", "paid": False}]},
    {"id": "sr2", "date": "2026-11-21", "memo": "택시비", "amount_per_friend": 14500, "reminders_sent": 1, "canceled": False,
     "friends": [{"name": "Jiho", "paid": True}]},
]
_RECEIVED: list[ReceivedRequest] = [
    {"id": i, "date": d, "friend": n, "amount": a, "memo": m, "status": s} for i, d, n, a, m, s in [
        ("rr1", "2026-12-15", "Geonwoo", 20000, "생일 선물", "waiting"), ("rr2", "2026-12-14", "Caitlin", 13000, "전시회 티켓", "waiting"),
        ("rr3", "2026-12-09", "Jiho", 8500, "카페", "paid")]]
_BILLS: list[Bill] = [
    {"id": i, "name": n, "month": m, "amount": a, "due_date": d, "status": "paid" if p else "unpaid", "paid_date": p} for i, n, m, a, d, p in [
        ("kb1", "휴대폰 요금", "2026-12", 39000, "2026-12-21", None), ("kb2", "전기요금", "2026-12", 31420, "2026-12-25", None),
        ("kb3", "도시가스 요금", "2026-12", 42870, "2026-12-28", None), ("kb4", "도시가스 요금", "2026-11", 36110, "2026-11-28", "2026-11-24"),
        ("kb5", "전기요금", "2026-11", 28950, "2026-11-25", "2026-11-20")]]
_MEMBERSHIPS = [("km1", "한강마트 포인트", "2304-****-****-118", 4820), ("km2", "동네서점 멤버십", "7781-****-****-642", 1350),
                ("km3", "빵굽는집 스탬프", "5520-****-****-097", 7), ("km4", "시네마 클럽", "9016-****-****-233", 2600)]


def _check_friends(friends: list[str]) -> None:
    known = {n for c in kakaotalk.list_chats() for n in c["members"]}
    unknown = [n for n in friends if n not in known]
    if not friends or unknown or len(set(friends)) < len(friends):
        raise ValueError(f"friends must be different names from {sorted(known)}, got {friends}")


def _waiting(rows: list, request_id: str) -> dict:
    r = f.find(rows, request_id, "request_id")
    if r["status"] != "waiting":
        raise ValueError(f"request is already {r['status']}")
    return r


def get_wallet() -> Wallet:
    """Get the KakaoPay money balance, the linked bank account and the payment barcode."""
    a = f.accounts()[_LINKED]
    return {"money_balance": f.accounts()["kakaopay"]["balance"], "linked_account": f"{a['name']} {a['number']}",
            "linked_account_balance": a["balance"], "pay_barcode_url": "/img/kakaopay/barcode.png"}


@write
def charge_wallet(amount: int) -> Receipt:
    """Top up KakaoPay money from the linked bank account."""
    positive(amount)
    return receipt("charge", f"카카오페이머니 {amount:,}원 충전, 출금 {f.accounts()[_LINKED]['name']}", "kakaopay", id=f.top_up_wallet(amount))


@write
def transfer_to_account(amount: int) -> Receipt:
    """Move KakaoPay money back to the linked bank account."""
    entry_id = f.move_between("kakaopay", _LINKED, amount)
    return receipt("transfer", f"카카오페이머니 {amount:,}원을 {f.accounts()[_LINKED]['name']}으로 보내기", "kakaopay", id=entry_id)


@write
def send_money(friend: str, amount: int, memo: str = "") -> Receipt:
    """Send KakaoPay money to a KakaoTalk friend by name, without an account number."""
    _check_friends([friend])
    entry_id = f.pay_from_wallet(amount, friend, "송금", memo)
    return receipt("send", f"{friend}에게 {amount:,}원 송금" + (f", 메모: {memo}" if memo else ""), "kakaopay", id=entry_id)


def list_transactions(query: str = "", month: Optional[str] = None, direction: Optional[Literal["in", "out"]] = None, limit: int = 10) -> list[AccountEntry]:
    """List KakaoPay money history (payments, transfers, top-ups), newest first; filter by text, month (YYYY-MM) and direction."""
    return f.history("kakaopay", month, query, direction, limit)


def calculate_split(total_amount: int, friends: list[str], include_me: bool = True) -> BillSplit:
    """Divide a bill equally between the named friends and, by default, the user."""
    positive(total_amount)
    _check_friends(friends)
    people = len(friends) + include_me
    each = total_amount // people
    return {"total_amount": total_amount, "people": people, "friends": friends, "amount_per_friend": each,
            "my_amount": total_amount - each * len(friends)}


@write
def request_money(friends: list[str], amount_per_friend: int, memo: str = "") -> Receipt:
    """Ask each named friend for the same amount of won; the user approves it in KakaoPay."""
    positive(amount_per_friend)
    _check_friends(friends)
    rid = new_id("request")
    state("kakaopay.sent", _SENT).insert(0, {"id": rid, "date": TODAY, "memo": memo, "amount_per_friend": amount_per_friend, "reminders_sent": 0,
                                             "canceled": False, "friends": [{"name": n, "paid": False} for n in friends]})
    return receipt("request", f"{', '.join(friends)}에게 각각 {amount_per_friend:,}원 요청"
                              + (f", 메모: {memo}" if memo else ""), "kakaopay", id=rid)


def _sent() -> list:
    out = []
    for r in state("kakaopay.sent", _SENT):
        paid = sum(p["paid"] for p in r["friends"])
        status = "canceled" if r["canceled"] else "completed" if paid == len(r["friends"]) else "waiting"
        out.append({**{k: v for k, v in r.items() if k != "canceled"}, "collected_amount": paid * r["amount_per_friend"],
                    "remaining_amount": 0 if status == "canceled" else (len(r["friends"]) - paid) * r["amount_per_friend"], "status": status})
    return out


def list_sent_requests(status: Optional[Literal["waiting", "completed", "canceled"]] = None) -> list[SentRequest]:
    """List money the user asked friends for: who paid, who has not, and the remaining amount."""
    return [r for r in _sent() if status in (None, r["status"])]


@write
def send_request_reminder(request_id: str) -> Receipt:
    """Remind the friends who have not paid a sent request yet."""
    r = _waiting(_sent(), request_id)
    f.find(state("kakaopay.sent", _SENT), request_id, "request_id")["reminders_sent"] += 1
    return receipt("reminder", f"{', '.join(p['name'] for p in r['friends'] if not p['paid'])}에게 {r['amount_per_friend']:,}원 다시 요청", id=request_id)


@write
def cancel_sent_request(request_id: str) -> Receipt:
    """Cancel a sent request that is not fully paid."""
    r = _waiting(_sent(), request_id)
    f.find(state("kakaopay.sent", _SENT), request_id, "request_id")["canceled"] = True
    return receipt("request", f"{r['memo'] or '송금'} 요청 취소", id=request_id)


def list_received_requests(status: Optional[Literal["waiting", "paid", "rejected"]] = None) -> list[ReceivedRequest]:
    """List money that friends asked the user for, newest first."""
    return [r for r in state("kakaopay.received", _RECEIVED) if status in (None, r["status"])]


@write
def pay_received_request(request_id: str) -> Receipt:
    """Pay a friend's money request."""
    r = _waiting(state("kakaopay.received", _RECEIVED), request_id)
    f.pay_from_wallet(r["amount"], r["friend"], "송금", r["memo"])
    r["status"] = "paid"
    return receipt("pay", f"{r['friend']}에게 {r['amount']:,}원 송금, {r['memo']}", "kakaopay", id=request_id)


@write
def reject_received_request(request_id: str) -> Receipt:
    """Decline a friend's money request."""
    r = _waiting(state("kakaopay.received", _RECEIVED), request_id)
    r["status"] = "rejected"
    return receipt("request", f"{r['friend']}의 {r['amount']:,}원 요청 거절", id=request_id)


def list_bills(status: Optional[Literal["unpaid", "paid"]] = None) -> list[Bill]:
    """List household bills (phone, electricity, gas) with amounts and due dates."""
    return [b for b in state("kakaopay.bills", _BILLS) if status in (None, b["status"])]


@write
def pay_bill(bill_id: str) -> Receipt:
    """Pay an unpaid bill with KakaoPay money."""
    b = f.find(state("kakaopay.bills", _BILLS), bill_id, "bill_id")
    if b["status"] == "paid":
        raise ValueError("bill is already paid")
    f.pay_from_wallet(b["amount"], b["name"], "청구서", f"{int(b['month'][5:])}월")
    b.update(status="paid", paid_date=TODAY)
    return receipt("pay", f"{b['name']} {b['month']} {b['amount']:,}원 납부", "kakaopay", id=bill_id)


def list_memberships(name: str = "") -> list[Membership]:
    """List store membership cards with points and barcodes."""
    return [{"id": i, "name": n, "number": no, "points": p, "barcode_url": f"/img/kakaopay/{i}.png"} for i, n, no, p in _MEMBERSHIPS if name in n]
