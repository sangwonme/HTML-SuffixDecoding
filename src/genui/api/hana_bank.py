"""하나은행: accounts, spending, transfers, automatic transfers and savings."""
from __future__ import annotations

import datetime as dt
from typing import Literal, Optional, TypedDict

from . import _finance as f
from ._core import TODAY, Receipt, new_id, receipt, state, write
from ._finance import Account, AccountEntry, Category, Recipient, SpendingSummary

SavingsType = Literal["적금", "예금"]


class HanaAccount(Account):
    type: Literal["입출금", "적금", "예금"]
    annual_rate: float            # percent
    maturity_date: Optional[str]  # savings only


class Transaction(TypedDict):
    date: str
    merchant: str
    category: Category
    amount: int


class AutoTransfer(TypedDict):
    id: str
    to_name: str
    amount: int
    day_of_month: int
    next_date: str
    from_account_id: str


class SavingsProduct(TypedDict):
    id: str
    name: str
    type: SavingsType      # 적금: monthly deposits; 예금: one deposit
    annual_rate: float     # percent
    min_months: int
    max_months: int
    min_amount: int
    max_amount: int
    description: str


class SavingsEstimate(TypedDict):
    product_name: str
    type: SavingsType
    amount: int            # per month for 적금, once for 예금
    months: int
    annual_rate: float
    total_deposit: int
    interest: int
    tax: int               # 15.4% of the interest
    total_received: int
    maturity_date: str


_IDS = {"ha1": "hana", "ha2": "hana_savings"}
_TERMS = {"ha1": ("입출금", 0.1, None), "ha2": ("적금", 3.4, "2027-01-10")}  # type, rate, maturity
_AUTO = [  # recipient, its OWN id or savings account, amount, day
    {"id": "au1", "to_name": "하나 정기적금", "target": "ha2", "amount": 300000, "day_of_month": 10, "from_account_id": "ha1"},
    {"id": "au2", "to_name": "내 토스뱅크 통장", "target": "tr7", "amount": 140000, "day_of_month": 2, "from_account_id": "ha1"},
    {"id": "au3", "to_name": "내 KB 생활비통장", "target": "tr9", "amount": 450000, "day_of_month": 26, "from_account_id": "ha1"},
]
_PRODUCTS: list[SavingsProduct] = [
    {"id": i, "name": n, "type": t, "annual_rate": r, "min_months": a, "max_months": b, "min_amount": lo, "max_amount": hi, "description": d}
    for i, n, t, r, a, b, lo, hi, d in [
        ("hs1", "하나 차곡차곡 적금", "적금", 3.6, 6, 36, 10000, 500000, "매달 같은 금액을 모으는 기본 적금"),
        ("hs2", "하나 청년 목돈 적금", "적금", 4.5, 12, 24, 10000, 300000, "만 19-34세를 위한 높은 금리 적금"),
        ("hs3", "하나 단기 적금", "적금", 3.0, 1, 6, 10000, 300000, "짧게 모으는 1-6개월 적금"),
        ("hs4", "하나 정기예금", "예금", 2.9, 3, 36, 1000000, 100000000, "목돈을 한 번에 맡기는 예금"),
        ("hs5", "하나 모바일 예금", "예금", 3.1, 6, 12, 100000, 50000000, "앱에서만 가입하는 예금"),
    ]]


def _ids() -> dict:
    return state("hana_bank.ids", _IDS)


def _terms() -> dict:
    return state("hana_bank.terms", _TERMS)


def _auto() -> list:
    return state("hana_bank.auto", _AUTO)


def list_accounts() -> list[HanaAccount]:
    """List the user's Hana accounts with current balances; the first is the everyday account."""
    return [{**f.view(i, k), **dict(zip(("type", "annual_rate", "maturity_date"), _terms()[i]))} for i, k in _ids().items()]


def list_transactions(month: str = TODAY[:7], category: Optional[Category] = None, limit: int = 12) -> list[Transaction]:
    """List purchases paid from the everyday account in a month (YYYY-MM), newest first, optionally in one category."""
    return [t for t in f.spending("hana", month) if category in (None, t["category"])][:limit]


def get_spending_summary(month: str = TODAY[:7]) -> SpendingSummary:
    """Get total spending in a month (YYYY-MM) and the amount per category, largest first."""
    return f.summarize(f.spending("hana", month), month)


def list_account_history(account_id: str = "ha1", month: Optional[str] = None, query: str = "",
                         direction: Optional[Literal["in", "out"]] = None, limit: int = 10) -> list[AccountEntry]:
    """List all money in and out of an account with the balance after each entry: salary, transfers, bills and purchases."""
    return f.history(f.key_of(_ids(), account_id), month, query, direction, limit)


def list_recipients(name: str = "") -> list[Recipient]:
    """List saved recipients (people and the user's accounts at other banks), optionally by name."""
    return [r for r in f.search_recipients("hana_bank", name) if f.OWN.get(r["id"]) != "hana"]


@write
def transfer_money(recipient_id: str, amount: int, from_account_id: str = "ha1", memo: str = "") -> Receipt:
    """Send won to a saved recipient, or to one of the user's own Hana accounts by its account id."""
    if f.key_of(_ids(), from_account_id) != "hana":
        raise ValueError("money can only be sent from the everyday account; close a savings account to withdraw it")
    if recipient_id not in _ids():
        entry_id, text = f.transfer("hana_bank", recipient_id, amount, "hana", memo)
        return receipt("transfer", text, "hana_bank", id=entry_id)
    if _terms()[recipient_id][0] == "예금":
        raise ValueError("a 예금 takes only one deposit")
    entry_id = f.move_between("hana", _ids()[recipient_id], amount, memo, "저축")
    return receipt("transfer", f"{f.accounts()[_ids()[recipient_id]]['name']}에 {amount:,}원 이체", "hana_bank", id=entry_id)


def list_auto_transfers() -> list[AutoTransfer]:
    """List monthly automatic transfers, next date first."""
    rows = [{**{k: v for k, v in a.items() if k != "target"}, "next_date": f.next_day_of_month(a["day_of_month"])} for a in _auto()]
    return sorted(rows, key=lambda a: a["next_date"])


def _add_auto(target: str, name: str, amount: int, day: int) -> str:
    aid = new_id("auto")
    _auto().append({"id": aid, "to_name": name, "target": target, "amount": amount, "day_of_month": day, "from_account_id": "ha1"})
    return aid


@write
def create_auto_transfer(recipient_id: str, amount: int, day_of_month: int) -> Receipt:
    """Send a fixed amount from the everyday account to a saved recipient on the same day every month."""
    f.positive(amount)
    if not 1 <= day_of_month <= 31:
        raise ValueError("day_of_month must be 1-31")
    name = f.find(list_recipients(), recipient_id, "recipient_id")["name"]
    return receipt("auto", f"{name}에게 매월 {day_of_month}일 {amount:,}원 자동이체 등록", "hana_bank", id=_add_auto(recipient_id, name, amount, day_of_month))


@write
def cancel_auto_transfer(auto_transfer_id: str) -> Receipt:
    """Stop a monthly automatic transfer."""
    a = f.find(_auto(), auto_transfer_id, "auto_transfer_id")
    _auto().remove(a)
    return receipt("auto", f"{a['to_name']} 매월 {a['day_of_month']}일 {a['amount']:,}원 자동이체 해지", id=auto_transfer_id)


def list_savings_products(type: Optional[SavingsType] = None, months: Optional[int] = None) -> list[SavingsProduct]:
    """List savings products, highest rate first; filter by type (적금 monthly, 예금 one deposit) and period in months."""
    rows = [p for p in _PRODUCTS if type in (None, p["type"]) and (months is None or p["min_months"] <= months <= p["max_months"])]
    return sorted(rows, key=lambda p: -p["annual_rate"])


def _months_later(months: int) -> str:
    n = int(TODAY[:4]) * 12 + int(TODAY[5:7]) - 1 + months
    month = f"{n // 12}-{n % 12 + 1:02d}"
    return min(f"{month}-{TODAY[8:]}", f.month_end(month))


def calculate_savings(product_id: str, amount: int, months: int) -> SavingsEstimate:
    """Calculate interest, tax and the amount received at maturity (amount per month for 적금, once for 예금)."""
    p = f.find(_PRODUCTS, product_id, "product_id")
    if not p["min_amount"] <= amount <= p["max_amount"] or not p["min_months"] <= months <= p["max_months"]:
        raise ValueError(f"{p['name']}: {p['min_amount']:,}-{p['max_amount']:,}원, {p['min_months']}-{p['max_months']} months")
    monthly = p["type"] == "적금"
    interest = int(amount * p["annual_rate"] / 1200 * (months * (months + 1) / 2 if monthly else months))
    deposit, tax = amount * (months if monthly else 1), int(interest * 0.154)
    return {"product_name": p["name"], "type": p["type"], "amount": amount, "months": months, "annual_rate": p["annual_rate"],
            "total_deposit": deposit, "interest": interest, "tax": tax, "total_received": deposit + interest - tax, "maturity_date": _months_later(months)}


@write
def create_savings_account(product_id: str, amount: int, months: int) -> Receipt:
    """Open a savings account with the first deposit from the everyday account; a 적금 also sets up the monthly automatic transfer."""
    e = calculate_savings(product_id, amount, months)
    if f.accounts()["hana"]["balance"] < amount:
        raise ValueError(f"insufficient balance: {f.accounts()['hana']['balance']:,}원")
    sid = new_id("savings")
    f.accounts()[sid] = {"bank": "하나은행", "name": e["product_name"], "number": f"62{sid[-1]}-******-5{sid[-1]}0", "balance": 0}
    _ids()[sid] = sid
    _terms()[sid] = (e["type"], e["annual_rate"], e["maturity_date"])
    f.move_between("hana", sid, amount, category="저축")
    if e["type"] == "적금":
        _add_auto(sid, e["product_name"], amount, dt.date.fromisoformat(TODAY).day)
    return receipt("savings", f"{e['product_name']} 가입: {'매월 ' if e['type'] == '적금' else ''}{amount:,}원, {months}개월, 연 {e['annual_rate']}%", "hana_bank", id=sid)


@write
def cancel_savings_account(account_id: str) -> Receipt:
    """Close a savings account early: its balance returns to the everyday account without the promised interest."""
    key = f.key_of(_ids(), account_id)
    if key == "hana":
        raise ValueError("the everyday account cannot be closed here")
    name, balance = f.accounts()[key]["name"], f.accounts()[key]["balance"]
    f.move_between(key, "hana", balance, "중도해지")
    del _ids()[account_id]
    _auto()[:] = [a for a in _auto() if a["target"] != account_id]
    return receipt("savings", f"{name} 중도해지, {balance:,}원을 하나 주거래통장으로 입금", "hana_bank", id=account_id)
