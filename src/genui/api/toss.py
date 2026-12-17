"""토스: transfers, scheduled transfers, linked accounts and cards, spending, credit score and points."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from . import _finance as f
from ._core import TODAY, Receipt, new_id, receipt, state, write
from ._finance import Account, AccountEntry, Recipient, SpendingSummary

Repeat = Literal["once", "weekly", "monthly"]


class ScheduledTransfer(TypedDict):
    id: str
    recipient_id: str
    recipient_name: str
    amount: int
    next_date: str
    repeat: Repeat
    from_account_id: str
    memo: str


class LinkedCard(TypedDict):
    id: str
    name: str
    type: Literal["credit", "check"]
    last4: str
    month_total: int               # used so far this month
    next_bill_amount: int          # credit cards: charged on next_bill_date; check cards: 0
    next_bill_date: Optional[str]


class CardCharge(TypedDict):
    date: str
    merchant: str
    category: str
    amount: int


class CardStatement(TypedDict):
    card_name: str
    month: str
    total: int
    due_date: Optional[str]  # None for a check card
    is_paid: bool
    charge_count: int
    charges: list[CardCharge]  # newest first, at most 12


class CreditScorePoint(TypedDict):
    month: str
    score: int


class CreditScore(TypedDict):
    score: int
    max_score: int
    top_percent: int
    change: int                      # since last month
    history: list[CreditScorePoint]  # oldest first
    tips: list[str]


class PointEntry(TypedDict):
    date: str
    description: str
    points: int  # negative = used


class Points(TypedDict):
    balance: int
    history: list[PointEntry]  # newest first


_IDS = {"ta1": "toss", "ta2": "hana", "ta3": "kb"}
_CARDS = {"tc1": "hyundai", "tc2": "shinhan", "tc3": "kb_check"}
_SCHEDULED = [("tr6", 550000, "2026-12-31", "monthly", "ta2", ""), ("tr5", 100000, "2027-01-01", "monthly", "ta1", "용돈")]
_SCORES = [("2026-07", 861), ("2026-08", 866), ("2026-09", 864), ("2026-10", 872), ("2026-11", 879), ("2026-12", 886)]
_POINTS: list[PointEntry] = [
    {"date": d, "description": t, "points": p} for d, t, p in [
        ("2026-12-16", "출석 체크", 10), ("2026-12-15", "만보기 5,000걸음", 20), ("2026-12-14", "만보기 10,000걸음", 40),
        ("2026-12-12", "친구와 함께 토스 켜기", 150), ("2026-12-09", "행운 복권", 320), ("2026-12-01", "내 계좌로 보내기", -1000),
        ("2026-11-27", "브랜드 퀴즈", 180), ("2026-11-20", "카드 혜택 적립", 1650)]]


def _scheduled() -> list:
    names = {r[0]: r[1] for r in f.RECIPIENTS}
    return state("toss.scheduled", [
        {"id": f"ts{n}", "recipient_id": i, "recipient_name": names[i], "amount": a, "next_date": d, "repeat": r, "from_account_id": acc, "memo": m}
        for n, (i, a, d, r, acc, m) in enumerate(_SCHEDULED, 1)])


def search_recipients(name: str = "") -> list[Recipient]:
    """Search saved recipients (people and the user's own accounts), pinned and recent first; an empty name lists everyone."""
    return f.search_recipients("toss", name)


@write
def add_recipient(name: str, bank: str, account_number: str) -> Receipt:
    """Save a new recipient's bank account so that money can be sent to it."""
    digits = "".join(c for c in account_number if c.isdigit())
    if not name.strip() or not bank.strip() or not 8 <= len(digits) <= 16:
        raise ValueError("a recipient needs a name, a bank and an account number of 8-16 digits")
    rid = new_id("recipient")
    f.saved_recipients("toss").append({"id": rid, "name": name, "bank": bank, "account_number": f"{digits[:4]}-****-{digits[-3:]}", "pinned": False})
    return receipt("recipient", f"받는 사람 추가: {name} ({bank} {digits[:4]}-****-{digits[-3:]})", id=rid)


@write
def pin_recipient(recipient_id: str, pinned: bool = True) -> Receipt:
    """Pin a recipient to the top of the list, or unpin with pinned=False."""
    r = f.find(f.saved_recipients("toss"), recipient_id, "recipient_id")
    r["pinned"] = pinned
    return receipt("recipient", f"{r['name']} 즐겨찾기 {'추가' if pinned else '해제'}", id=recipient_id)


def list_accounts() -> list[Account]:
    """List the user's linked bank accounts with balances; the first is the default."""
    return [f.view(i, k) for i, k in _IDS.items()]


def list_transactions(account_id: str = "ta1", query: str = "", month: Optional[str] = None,
                      direction: Optional[Literal["in", "out"]] = None, limit: int = 10) -> list[AccountEntry]:
    """List money in and out of a linked account, newest first; filter by name or memo, month (YYYY-MM) and direction."""
    return f.history(f.key_of(_IDS, account_id), month, query, direction, limit)


@write
def transfer_money(recipient_id: str, amount: int, from_account_id: str = "ta1", memo: str = "") -> Receipt:
    """Send won to a recipient now from one of the user's accounts; the user approves it in Toss."""
    entry_id, text = f.transfer("toss", recipient_id, amount, f.key_of(_IDS, from_account_id), memo)
    return receipt("transfer", text, "toss", id=entry_id)


@write
def create_scheduled_transfer(recipient_id: str, amount: int, date: str, repeat: Repeat = "once", from_account_id: str = "ta1",
                              memo: str = "") -> Receipt:
    """Schedule a transfer for a future date, once or repeating from that date; the user approves it in Toss."""
    f.positive(amount)
    f.key_of(_IDS, from_account_id)
    name, rows, sid = f.find(f.recipients("toss"), recipient_id, "recipient_id")["name"], _scheduled(), new_id("scheduled")
    rows.append({"id": sid, "recipient_id": recipient_id, "recipient_name": name, "amount": amount, "next_date": f.check_future(date),
                 "repeat": repeat, "from_account_id": from_account_id, "memo": memo})
    return receipt("scheduled", f"{name}에게 {date} {amount:,}원 예약 송금 ({repeat})", "toss", id=sid)


def list_scheduled_transfers() -> list[ScheduledTransfer]:
    """List scheduled and repeating transfers, next date first."""
    return sorted(_scheduled(), key=lambda s: s["next_date"])


@write
def update_scheduled_transfer(scheduled_id: str, amount: Optional[int] = None, date: Optional[str] = None,
                              repeat: Optional[Repeat] = None) -> Receipt:
    """Change the amount, next date or repetition of a scheduled transfer."""
    s = f.find(_scheduled(), scheduled_id, "scheduled_id")
    if amount is not None:
        f.positive(amount)
    new = {"amount": amount or s["amount"], "next_date": f.check_future(date) if date else s["next_date"], "repeat": repeat or s["repeat"]}
    s.update(new)
    return receipt("scheduled", f"{s['recipient_name']} 예약 송금 변경: {s['next_date']} {s['amount']:,}원 ({s['repeat']})", "toss", id=scheduled_id)


@write
def cancel_scheduled_transfer(scheduled_id: str) -> Receipt:
    """Cancel a scheduled or repeating transfer."""
    s = f.find(_scheduled(), scheduled_id, "scheduled_id")
    _scheduled().remove(s)
    return receipt("scheduled", f"{s['recipient_name']} {s['amount']:,}원 예약 송금 취소", id=scheduled_id)


def get_spending_summary(month: str = TODAY[:7]) -> SpendingSummary:
    """Get total spending of all linked accounts and cards in a month (YYYY-MM) and the amount per category."""
    rows = [t for key in _IDS.values() for t in f.spending(key, month)]
    return f.summarize(rows + [c for c in f.charges() if c["date"][:7] == month], month)


def _charges(card: str, month: str) -> list:
    return [c for c in reversed(f.charges()) if c["card"] == card and c["date"][:7] == month]


def list_cards() -> list[LinkedCard]:
    """List linked cards with this month's usage and the next bill."""
    out = []
    for i, key in _CARDS.items():
        c, credit = f.CARDS[key], f.CARDS[key]["account"] is None
        used = sum(x["amount"] for x in _charges(key, TODAY[:7]))
        # December's bill day (14th) has passed, so the next bill is for this month's usage
        out.append({"id": i, "name": c["name"], "type": "credit" if credit else "check", "last4": c["last4"], "month_total": used,
                    "next_bill_amount": used if credit else 0, "next_bill_date": f.next_day_of_month(f.BILL_DAY) if credit else None})
    return out


def get_card_statement(card_id: str, month: str = TODAY[:7]) -> CardStatement:
    """Get a card's charges, total and payment date for a month of use (YYYY-MM)."""
    key = f.key_of(_CARDS, card_id)
    rows, credit = _charges(key, f.check_month(month)), f.CARDS[key]["account"] is None
    due = f"{f.next_month(month)}-{f.BILL_DAY}" if credit else None
    return {"card_name": f.CARDS[key]["name"], "month": month, "total": sum(c["amount"] for c in rows), "due_date": due,
            "is_paid": due is None or due <= TODAY, "charge_count": len(rows),
            "charges": [{k: c[k] for k in ("date", "merchant", "category", "amount")} for c in rows[:12]]}


def get_credit_score() -> CreditScore:
    """Get the user's credit score, its change over six months and tips to raise it."""
    return {"score": _SCORES[-1][1], "max_score": 1000, "top_percent": 34, "change": _SCORES[-1][1] - _SCORES[-2][1],
            "history": [{"month": m, "score": s} for m, s in _SCORES],
            "tips": ["통신비 납부 내역을 제출하면 점수가 오를 수 있어요", "카드 대금을 연체 없이 내면 점수가 유지돼요"]}


def get_points() -> Points:
    """Get the Toss point balance (1 point = 1 won) and how points were earned and used."""
    rows = state("toss.points", _POINTS)
    return {"balance": sum(p["points"] for p in rows), "history": list(rows)}


@write
def transfer_points(points: int, to_account_id: str = "ta1") -> Receipt:
    """Turn Toss points into won in one of the user's accounts."""
    f.positive(points)
    if points > get_points()["balance"]:
        raise ValueError(f"only {get_points()['balance']} points left")
    key = f.key_of(_IDS, to_account_id)
    entry_id = f.move(key, points, "토스포인트 전환", "입금")
    state("toss.points", _POINTS).insert(0, {"date": TODAY, "description": "내 계좌로 보내기", "points": -points})
    return receipt("points", f"토스포인트 {points:,}P를 {f.accounts()[key]['name']}으로 보내기", "toss", id=entry_id)
