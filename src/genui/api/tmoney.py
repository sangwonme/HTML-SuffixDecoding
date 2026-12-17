"""모바일 티머니: transit card balance, top-ups, trips, passes and mileage."""
from __future__ import annotations

import datetime as dt
from typing import Literal, Optional, TypedDict

from . import _finance as f
from ._core import NOW, TODAY, Receipt, new_id, receipt, state, write

Amount = Literal[5000, 10000, 20000, 30000, 50000]


class AutoCharge(TypedDict):
    enabled: bool
    threshold: int  # charges when the balance falls below this
    amount: int


class TransitCard(TypedDict):
    name: str
    number: str               # masked
    balance: int
    last_used_at: str
    last_used_for: str
    top_up_options: list[int]
    payment_method: str       # charged for top-ups
    auto_charge: AutoCharge


class Trip(TypedDict):
    date: str
    time: str
    mode: Literal["subway", "bus"]
    line: str
    board_at: str
    get_off_at: str
    fare: int


class TripSummary(TypedDict):
    month: str
    through_date: str
    trip_count: int
    total_fare: int
    subway_fare: int
    bus_fare: int
    average_per_day: int  # over days with trips


class TopUp(TypedDict):
    date: str
    time: str
    amount: int
    paid_with: str


class PassProduct(TypedDict):
    id: str
    name: str
    days: int
    price: int
    covers: str


class TransitPass(TypedDict):
    id: str
    name: str
    price: int
    start_date: str
    end_date: str
    status: Literal["upcoming", "active", "expired", "canceled"]


class MileageEntry(TypedDict):
    date: str
    description: str
    points: int  # negative = used


class Mileage(TypedDict):
    balance: int
    history: list[MileageEntry]  # newest first


_CARD = {"name": "모바일 티머니", "number": "1010-****-****-5837", "balance": f.TMONEY_BALANCE,
         "auto_charge": {"enabled": False, "threshold": 3000, "amount": 20000}}
_OPTIONS = [5000, 10000, 20000, 30000, 50000]
_PAY = f"신한카드 (•••• {f.CARDS['shinhan']['last4']})"
_REFUND_FEE = 500
_TOP_UPS = [{"date": d, "time": t, "amount": a, "paid_with": _PAY} for d, t, a in reversed(f.TOP_UPS)]
_PRODUCTS: list[PassProduct] = [
    {"id": i, "name": f"기후동행카드 {n}", "days": d, "price": p, "covers": c} for i, n, d, p, c in [
        ("tp1", "1일권", 1, 5000, "서울 지하철, 버스"), ("tp2", "2일권", 2, 8000, "서울 지하철, 버스"), ("tp3", "3일권", 3, 10000, "서울 지하철, 버스"),
        ("tp5", "5일권", 5, 15000, "서울 지하철, 버스"), ("tp7", "7일권", 7, 20000, "서울 지하철, 버스"),
        ("tp30", "30일권", 30, 62000, "서울 지하철, 버스"), ("tp31", "30일권 (따릉이 포함)", 30, 65000, "서울 지하철, 버스, 따릉이")]]
_PASSES = [{"id": "tk1", "name": "기후동행카드 2일권", "price": f.PASS_PURCHASE[1], "start_date": "2026-10-17", "end_date": "2026-10-18", "canceled": False}]
_MILEAGE: list[MileageEntry] = [
    {"date": d, "description": t, "points": p} for d, t, p in [
        ("2026-12-01", "11월 이용 적립", 640), ("2026-11-12", "제휴 이벤트", 500), ("2026-11-01", "10월 이용 적립", 660),
        ("2026-10-20", "편의점에서 사용", -2000), ("2026-10-01", "9월 이용 적립", 620), ("2026-09-01", "8월 이용 적립", 2300)]]


def _card() -> dict:
    return state("tmoney.card", _CARD)


def _top_up(amount: int, paid_with: str) -> None:
    _card()["balance"] += amount
    state("tmoney.top_ups", _TOP_UPS).insert(0, {"date": TODAY, "time": NOW[11:], "amount": amount, "paid_with": paid_with})


def get_transit_card() -> TransitCard:
    """Get the user's transit card: balance, last ride, top-up amounts and automatic top-up setting."""
    c, last = _card(), f.TRIPS[-1]
    return {**c, "last_used_at": f"{last['date']}T{last['time']}",
            "last_used_for": f"{'지하철' if last['mode'] == 'subway' else '버스'} {last['line']} {last['board_at']}",
            "top_up_options": _OPTIONS, "payment_method": _PAY}


@write
def charge_transit_card(amount: Amount) -> Receipt:
    """Top up the transit card with won; the user approves the payment in Mobile Tmoney."""
    if amount not in _OPTIONS:
        raise ValueError(f"amount must be one of {_OPTIONS}")
    if _card()["balance"] + amount > 500000:
        raise ValueError("the balance cannot be over 500,000 won")
    payment_id = f.charge_card("shinhan", "모바일 티머니 충전", amount, "교통", "tmoney")
    _top_up(amount, _PAY)
    return receipt("charge", f"{_card()['name']} {amount:,}원 충전, {_PAY} 결제", "tmoney", id=payment_id)


def list_top_ups(month: Optional[str] = None, limit: int = 10) -> list[TopUp]:
    """List card top-ups, newest first, optionally in one month (YYYY-MM)."""
    if month:
        f.check_month(month)
    return [t for t in state("tmoney.top_ups", _TOP_UPS) if not month or t["date"][:7] == month][:limit]


@write
def update_auto_charge(enabled: bool, amount: Optional[Amount] = None, threshold: Optional[int] = None) -> Receipt:
    """Turn automatic top-up on or off and set its amount and the balance that triggers it."""
    if amount is not None and amount not in _OPTIONS or threshold is not None and not 1000 <= threshold <= 50000:
        raise ValueError(f"amount must be one of {_OPTIONS} and threshold 1,000-50,000")
    a = _card()["auto_charge"]
    a.update(enabled=enabled, amount=amount or a["amount"], threshold=threshold or a["threshold"])
    text = f"자동충전 켜기: 잔액 {a['threshold']:,}원 미만이면 {a['amount']:,}원 충전, {_PAY}" if enabled else "자동충전 끄기"
    return receipt("auto", text, "tmoney" if enabled else None)


@write
def request_refund() -> Receipt:
    """Refund the whole card balance, minus a 500 won fee, to the user's Toss Bank account."""
    back = _card()["balance"] - _REFUND_FEE
    if back <= 0:
        raise ValueError("the balance is too small to refund")
    entry_id = f.move("toss", back, "티머니 잔액 환불", "입금")
    _card()["balance"] = 0
    return receipt("refund", f"티머니 잔액 환불 {back:,}원 (수수료 {_REFUND_FEE}원), 입금 {f.accounts()['toss']['name']}", "tmoney", id=entry_id)


def list_trips(month: Optional[str] = None, date: Optional[str] = None, mode: Optional[Literal["subway", "bus"]] = None, limit: int = 10) -> list[Trip]:
    """List rides, newest first, by month (YYYY-MM), date or mode, with line, stops and fare."""
    if month:
        f.check_month(month)
    return [t for t in reversed(f.TRIPS) if (not month or t["date"][:7] == month) and date in (None, t["date"]) and mode in (None, t["mode"])][:limit]


def get_trip_summary(month: str = TODAY[:7]) -> TripSummary:
    """Get the number of rides and the total subway and bus fare in a month (YYYY-MM)."""
    f.check_month(month)
    rows = [t for t in f.TRIPS if t["date"][:7] == month]
    total, bus = sum(t["fare"] for t in rows), sum(t["fare"] for t in rows if t["mode"] == "bus")
    return {"month": month, "through_date": min(TODAY, f.month_end(month)), "trip_count": len(rows), "total_fare": total,
            "subway_fare": total - bus, "bus_fare": bus, "average_per_day": round(total / max(1, len({t["date"] for t in rows})))}


def list_pass_products(max_days: Optional[int] = None) -> list[PassProduct]:
    """List unlimited-ride passes (기후동행카드) with price and number of days."""
    return [p for p in _PRODUCTS if max_days is None or p["days"] <= max_days]


def list_passes(status: Optional[Literal["upcoming", "active", "expired", "canceled"]] = None) -> list[TransitPass]:
    """List the user's unlimited-ride passes, newest first."""
    out = []
    for p in state("tmoney.passes", _PASSES):
        now = "canceled" if p["canceled"] else "upcoming" if p["start_date"] > TODAY else "expired" if p["end_date"] < TODAY else "active"
        out.append({**{k: v for k, v in p.items() if k != "canceled"}, "status": now})
    return [p for p in out if status in (None, p["status"])]


@write
def order_pass(product_id: str, start_date: str = TODAY) -> Receipt:
    """Buy an unlimited-ride pass that starts today or within 5 days; the user approves the payment in Mobile Tmoney."""
    p, start = f.find(_PRODUCTS, product_id, "product_id"), dt.date.fromisoformat(start_date)
    if not 0 <= (start - dt.date.fromisoformat(TODAY)).days <= 5:
        raise ValueError("start_date must be within 5 days from today")
    end = (start + dt.timedelta(p["days"] - 1)).isoformat()
    if any(x["status"] in ("active", "upcoming") and x["start_date"] <= end and start_date <= x["end_date"] for x in list_passes()):
        raise ValueError("another pass already covers these days")
    f.charge_card("shinhan", p["name"], p["price"], "교통", "tmoney")
    pid = new_id("pass")
    state("tmoney.passes", _PASSES).insert(0, {"id": pid, "name": p["name"], "price": p["price"], "start_date": start_date, "end_date": end, "canceled": False})
    return receipt("pass", f"{p['name']} {start_date}부터 {end}까지, {p['price']:,}원, {_PAY} 결제", "tmoney", id=pid)


@write
def cancel_pass(pass_id: str) -> Receipt:
    """Cancel a pass that has not started yet and refund its price to the card."""
    p = f.find(list_passes(), pass_id, "pass_id")
    if p["status"] != "upcoming":
        raise ValueError(f"pass is {p['status']}")
    f.find(state("tmoney.passes", _PASSES), pass_id, "pass_id")["canceled"] = True
    f.charge_card("shinhan", f"{p['name']} 취소", -p["price"], "교통", "tmoney")
    return receipt("pass", f"{p['name']} 취소, {p['price']:,}원 환불", "tmoney", id=pass_id)


def get_mileage() -> Mileage:
    """Get the T-mileage balance (1 point = 1 won) and how it was earned and used."""
    rows = state("tmoney.mileage", _MILEAGE)
    return {"balance": sum(m["points"] for m in rows), "history": list(rows)}


@write
def use_mileage(points: int) -> Receipt:
    """Top up the transit card with T-mileage."""
    f.positive(points)
    if points > get_mileage()["balance"]:
        raise ValueError(f"only {get_mileage()['balance']} points left")
    state("tmoney.mileage", _MILEAGE).insert(0, {"date": TODAY, "description": "교통카드 충전에 사용", "points": -points})
    _top_up(points, "T마일리지")
    return receipt("mileage", f"T마일리지 {points:,}P로 교통카드 충전", "tmoney")
