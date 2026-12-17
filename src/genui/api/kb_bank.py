"""국민은행: accounts, transfers, currency exchange with a foreign wallet, cash pickup, rate alerts and loans."""
from __future__ import annotations

import datetime as dt
import math
from typing import Literal, Optional, TypedDict

from . import _finance as f
from ._core import NOW, TODAY, Place, Receipt, new_id, receipt, rng, state, write
from ._finance import Account, AccountEntry, Recipient, positive

Currency = Literal["USD", "EUR", "JPY", "CNY", "GBP", "THB"]


class ExchangeRate(TypedDict):
    currency: Currency
    name: str
    unit: int        # the rate is won per this many units (100 for JPY)
    rate_krw: float
    updated_at: str


class RatePoint(TypedDict):
    date: str
    rate_krw: float


class RateHistory(TypedDict):
    currency: Currency
    unit: int
    lowest: float
    highest: float
    average: float
    points: list[RatePoint]  # oldest first, the last one is today


class ExchangeEstimate(TypedDict):
    currency: Currency
    amount_krw: int        # total withdrawn, fee included
    unit: int
    rate_krw: float        # won per `unit`
    fee_krw: int
    foreign_amount: float  # what the user receives
    withdraw_account: str


class WalletBalance(TypedDict):
    currency: Currency
    name: str
    amount: float
    value_krw: int  # at today's base rate


class Branch(Place):
    open_time: str
    close_time: str
    open_on_weekend: bool


class Pickup(TypedDict):
    id: str
    branch_name: str
    currency: Currency
    amount: float
    date: str
    status: Literal["reserved", "picked_up", "canceled"]


class RateAlert(TypedDict):
    id: str
    currency: Currency
    condition: Literal["below", "above"]
    target_rate: float
    current_rate: float


class Loan(TypedDict):
    id: str
    name: str
    principal: int
    remaining: int
    annual_rate: float  # percent
    monthly_payment: int
    remaining_months: int
    next_payment_date: str
    payment_account: str


class LoanEstimate(TypedDict):
    principal: int
    annual_rate: float
    months: int
    monthly_payment: int
    total_interest: int
    total_payment: int


_IDS = {"kb1": "kb", "kb2": "kb_housing"}
_RATES = {"USD": ("미국 달러", 1, 1392.5), "EUR": ("유로", 1, 1618.2), "JPY": ("일본 엔", 100, 921.4),
          "CNY": ("중국 위안", 1, 194.3), "GBP": ("영국 파운드", 1, 1853.6), "THB": ("태국 바트", 1, 42.8)}
_FEE = 0.00175  # 1.75% spread with the 90% mobile discount
_WALLET = {"USD": 120.0, "JPY": 15000.0}
_PERIODS = {"1w": (7, 1), "1m": (30, 3), "3m": (90, 9)}  # days back, step
_BRANCHES: list[Branch] = [
    {"id": i, "name": n, "category": "은행", "address": a, "lat": la, "lng": ln, "open_time": o, "close_time": c, "open_on_weekend": w}
    for i, n, a, la, ln, o, c, w in [
        ("br1", "KB국민은행 신촌점", "서울 서대문구 신촌로 83", 37.5563, 126.9379, "09:00", "16:00", False),
        ("br2", "KB국민은행 홍대입구역점", "서울 마포구 양화로 160", 37.5569, 126.9236, "09:00", "16:00", False),
        ("br3", "KB국민은행 강남역점", "서울 강남구 강남대로 396", 37.4981, 127.0282, "09:00", "16:00", False),
        ("br4", "KB국민은행 김포공항 환전소", "서울 강서구 하늘길 112", 37.5587, 126.8028, "06:30", "20:00", True),
        ("br5", "KB국민은행 인천공항 1터미널 환전소", "인천 중구 공항로 272", 37.4492, 126.4510, "05:30", "22:00", True),
        ("br6", "KB국민은행 인천공항 2터미널 환전소", "인천 중구 제2터미널대로 446", 37.4692, 126.4335, "05:30", "22:00", True),
    ]]
_PICKUPS = [{"id": "pk1", "branch_name": "KB국민은행 신촌점", "currency": "JPY", "amount": 30000.0, "date": "2026-07-22", "status": "picked_up"}]
_ALERTS = [{"id": "ra1", "currency": "JPY", "condition": "below", "target_rate": 900.0}]


def _rate(currency: str) -> tuple:
    if currency not in _RATES:
        raise ValueError(f"unknown currency: {currency}")
    return _RATES[currency]


def _wallet() -> dict:
    return state("kb_bank.wallet", _WALLET)


def _take_foreign(currency: str, amount: float) -> None:
    positive(amount)
    have = _wallet().get(currency, 0)
    if amount > have:
        raise ValueError(f"only {have:,.2f} {currency} in the foreign wallet")
    _wallet()[currency] = round(have - amount, 2)


def list_accounts() -> list[Account]:
    """List the user's KB accounts with balances; the first is the everyday account."""
    return [f.view(i, k) for i, k in _IDS.items()]


def list_transactions(account_id: str = "kb1", month: Optional[str] = None, query: str = "",
                      direction: Optional[Literal["in", "out"]] = None, limit: int = 10) -> list[AccountEntry]:
    """List money in and out of an account with the balance after each entry, newest first."""
    return f.history(f.key_of(_IDS, account_id), month, query, direction, limit)


def list_recipients(name: str = "") -> list[Recipient]:
    """List saved recipients (people and the user's accounts at other banks), optionally by name."""
    return [r for r in f.search_recipients("kb_bank", name) if f.OWN.get(r["id"]) != "kb"]


@write
def transfer_money(recipient_id: str, amount: int, memo: str = "") -> Receipt:
    """Send won from the everyday account to a saved recipient; the user approves it in KB Star Banking."""
    entry_id, text = f.transfer("kb_bank", recipient_id, amount, "kb", memo)
    return receipt("transfer", text, "kb_bank", id=entry_id)


def list_exchange_rates() -> list[ExchangeRate]:
    """List the currencies the user can buy with today's base rates in won."""
    return [{"currency": c, "name": n, "unit": u, "rate_krw": r, "updated_at": NOW} for c, (n, u, r) in _RATES.items()]


def get_exchange_rate_history(currency: Currency = "USD", period: Literal["1w", "1m", "3m"] = "1m") -> RateHistory:
    """Get how a currency's rate moved over the last week, month or three months."""
    _, unit, rate = _rate(currency)
    r, daily = rng("fx", currency), [rate]
    for _ in range(90):
        daily.append(daily[-1] * (1 + r.uniform(-0.006, 0.006)))
    days, step = _PERIODS[period]
    today, rates = dt.date.fromisoformat(TODAY), [round(x, 1) for x in daily[:days + 1]]
    return {"currency": currency, "unit": unit, "lowest": min(rates), "highest": max(rates), "average": round(sum(rates) / len(rates), 1),
            "points": [{"date": (today - dt.timedelta(n)).isoformat(), "rate_krw": rates[n]} for n in range(days, -1, -1) if n % step == 0]}


def estimate_exchange(amount_krw: Optional[int] = None, currency: Currency = "USD", foreign_amount: Optional[float] = None) -> ExchangeEstimate:
    """Estimate rate, fee and result from an amount of won, or the won needed for a foreign amount (give one of them)."""
    _, unit, rate = _rate(currency)
    if (amount_krw is None) == (foreign_amount is None):
        raise ValueError("give either amount_krw or foreign_amount")
    if amount_krw is None:
        positive(foreign_amount)
        amount_krw = math.ceil(foreign_amount * rate / unit / (1 - _FEE))
    positive(amount_krw)
    fee = round(amount_krw * _FEE)
    a = f.accounts()["kb"]
    return {"currency": currency, "amount_krw": amount_krw, "unit": unit, "rate_krw": rate, "fee_krw": fee,
            "foreign_amount": round((amount_krw - fee) / rate * unit, 2), "withdraw_account": f"{a['name']} {a['number']}"}


@write
def exchange_money(amount_krw: int, currency: Currency = "USD") -> Receipt:
    """Exchange won to a foreign currency and keep it in the foreign wallet; the user approves it in KB Star Banking."""
    e = estimate_exchange(amount_krw, currency)
    entry_id = f.move("kb", -amount_krw, f"{currency} {e['foreign_amount']:,.2f} 환전", "환전")
    _wallet()[currency] = round(_wallet().get(currency, 0) + e["foreign_amount"], 2)
    return receipt("exchange", f"{amount_krw:,}원 → {e['foreign_amount']:,.2f} {currency} 환전, 수수료 {e['fee_krw']:,}원", "kb_bank", id=entry_id)


@write
def exchange_to_won(currency: Currency, foreign_amount: float) -> Receipt:
    """Sell money from the foreign wallet back to won into the everyday account."""
    _, unit, rate = _rate(currency)
    krw = int(foreign_amount * rate / unit * (1 - _FEE))
    _take_foreign(currency, foreign_amount)
    entry_id = f.move("kb", krw, f"{currency} {foreign_amount:,.2f} 원화 환전", "환전")
    return receipt("exchange", f"{foreign_amount:,.2f} {currency} → {krw:,}원 환전, 입금 {f.accounts()['kb']['name']}", "kb_bank", id=entry_id)


def list_wallet_balances() -> list[WalletBalance]:
    """List foreign money in the user's foreign wallet and its value in won."""
    return [{"currency": c, "name": _RATES[c][0], "amount": a, "value_krw": round(a * _RATES[c][2] / _RATES[c][1])}
            for c, a in _wallet().items() if a > 0]


def list_branches(query: str = "", open_on_weekend: Optional[bool] = None) -> list[Branch]:
    """List branches where foreign cash can be picked up, by name or address (신촌, 공항) and weekend opening."""
    return [b for b in _BRANCHES if query in b["name"] + b["address"] and open_on_weekend in (None, b["open_on_weekend"])]


@write
def reserve_pickup(branch_id: str, currency: Currency, amount: float, date: str) -> Receipt:
    """Reserve a cash pickup from the foreign wallet at a branch on a future date."""
    branch = f.find(_BRANCHES, branch_id, "branch_id")
    if dt.date.fromisoformat(f.check_future(date)).weekday() >= 5 and not branch["open_on_weekend"]:
        raise ValueError(f"{branch['name']} is closed on weekends")
    _take_foreign(currency, amount)
    pid = new_id("pickup")
    state("kb_bank.pickups", _PICKUPS).insert(0, {"id": pid, "branch_name": branch["name"], "currency": currency, "amount": float(amount),
                                                  "date": date, "status": "reserved"})
    return receipt("pickup", f"{branch['name']} {date}, {amount:,.2f} {currency} 현찰 수령 예약", "kb_bank", id=pid)


def list_pickups(status: Optional[Literal["reserved", "picked_up", "canceled"]] = None) -> list[Pickup]:
    """List foreign cash pickups, newest first."""
    return [p for p in state("kb_bank.pickups", _PICKUPS) if status in (None, p["status"])]


@write
def cancel_pickup(pickup_id: str) -> Receipt:
    """Cancel a reserved cash pickup; the money returns to the foreign wallet."""
    p = f.find(state("kb_bank.pickups", _PICKUPS), pickup_id, "pickup_id")
    if p["status"] != "reserved":
        raise ValueError(f"pickup is already {p['status']}")
    p["status"] = "canceled"
    _wallet()[p["currency"]] = round(_wallet().get(p["currency"], 0) + p["amount"], 2)
    return receipt("pickup", f"{p['branch_name']} {p['date']} 수령 예약 취소, {p['amount']:,.2f} {p['currency']} 지갑으로 반환", id=pickup_id)


@write
def create_rate_alert(currency: Currency, target_rate: float, condition: Literal["below", "above"] = "below") -> Receipt:
    """Notify the user when a currency's rate falls below or rises above a target (won per unit, per 100 for JPY)."""
    positive(target_rate)
    _rate(currency)
    aid = new_id("alert")
    state("kb_bank.alerts", _ALERTS).append({"id": aid, "currency": currency, "condition": condition, "target_rate": float(target_rate)})
    return receipt("alert", f"{currency} 환율이 {target_rate:,}원 {'이하' if condition == 'below' else '이상'}이면 알림", id=aid)


def list_rate_alerts() -> list[RateAlert]:
    """List exchange rate alerts with the current rate."""
    return [{**a, "current_rate": _RATES[a["currency"]][2]} for a in state("kb_bank.alerts", _ALERTS)]


@write
def delete_rate_alert(alert_id: str) -> Receipt:
    """Delete an exchange rate alert."""
    rows = state("kb_bank.alerts", _ALERTS)
    a = f.find(rows, alert_id, "alert_id")
    rows.remove(a)
    return receipt("alert", f"{a['currency']} {a['target_rate']:,}원 환율 알림 삭제", id=alert_id)


def _opening_loan() -> dict:
    pay, left = f.loan_payment(f.LOAN["principal"], f.LOAN["annual_rate"], f.LOAN["months"]), f.LOAN["principal"]
    for _ in range(f.LOAN["paid"]):
        left = round(left * (1 + f.LOAN["annual_rate"] / 1200)) - pay
    return {"id": "ln1", "name": "KB 신용대출", "principal": f.LOAN["principal"], "remaining": left, "annual_rate": f.LOAN["annual_rate"], "monthly_payment": pay}


def _loans() -> list:
    return state("kb_bank.loans", [_opening_loan()])


def list_loans() -> list[Loan]:
    """List the user's loans with the remaining amount, monthly payment and next payment date."""
    out = []
    for x in _loans():
        r = x["annual_rate"] / 1200
        months = math.ceil(round(-math.log(1 - x["remaining"] * r / x["monthly_payment"]) / math.log(1 + r), 2))
        out.append({**x, "remaining_months": months, "next_payment_date": f.next_day_of_month(20), "payment_account": f.accounts()["kb"]["name"]})
    return out


@write
def pay_loan(loan_id: str, amount: int) -> Receipt:
    """Repay part or all of a loan early from the everyday account; the monthly payment stays and the loan ends sooner."""
    positive(amount)
    x = f.find(_loans(), loan_id, "loan_id")
    if amount > x["remaining"]:
        raise ValueError(f"only {x['remaining']:,}원 is left")
    entry_id = f.move("kb", -amount, f"{x['name']} 중도상환", "대출")
    x["remaining"] -= amount
    if x["remaining"] == 0:
        _loans().remove(x)
    return receipt("loan", f"{x['name']} {amount:,}원 중도상환, 남은 금액 {x['remaining']:,}원", "kb_bank", id=entry_id)


def calculate_loan(principal: int, annual_rate: float, months: int) -> LoanEstimate:
    """Calculate the equal monthly payment and total interest of a loan (annual_rate in percent)."""
    positive(principal)
    if not 0 <= annual_rate <= 30 or not 1 <= months <= 480:
        raise ValueError("annual_rate must be 0-30 and months 1-480")
    pay = f.loan_payment(principal, annual_rate, months)
    return {"principal": principal, "annual_rate": annual_rate, "months": months, "monthly_payment": pay,
            "total_interest": max(pay * months - principal, 0), "total_payment": max(pay * months, principal)}
