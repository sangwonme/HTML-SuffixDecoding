"""One ledger for all finance apps: the same bank accounts and cards show up in several apps, so every balance and history agrees.

Account keys: toss, hana, hana_savings, kb, kb_housing, kakaopay (wallet). Card keys: hyundai, shinhan, kb_check.
The opening data (2026-01 to now) is generated once; move() and charge_card() change the session copy.
"""
from __future__ import annotations

import calendar
import datetime as dt
from typing import Literal, Optional, TypedDict, get_args

from ._core import NOW, TODAY, new_id, rng, state

Category = Literal["식비", "카페", "쇼핑", "교통", "문화", "생활", "의료"]
FIRST_MONTH = "2026-01"


class Account(TypedDict):
    id: str
    bank: str
    name: str
    number: str   # masked
    balance: int


class AccountEntry(TypedDict):
    id: str
    date: str
    time: str
    description: str
    memo: str
    category: str
    amount: int         # negative = money out
    balance_after: int


class Recipient(TypedDict):
    id: str
    name: str
    bank: str
    account_number: str       # masked
    last_sent: Optional[str]
    pinned: bool


class CategorySpending(TypedDict):
    category: Category
    amount: int
    percent: float


class SpendingSummary(TypedDict):
    month: str
    through_date: str  # last day counted
    total: int
    categories: list[CategorySpending]  # largest first


ACCOUNTS = {
    "toss": {"bank": "토스뱅크", "name": "토스뱅크 통장", "number": "1000-****-4821", "balance": 342500},
    "hana": {"bank": "하나은행", "name": "하나 주거래통장", "number": "620-******-307", "balance": 1284300},
    "hana_savings": {"bank": "하나은행", "name": "하나 정기적금", "number": "621-******-914", "balance": 3600000},
    "kb": {"bank": "국민은행", "name": "KB 생활비통장", "number": "9413**-**-***052", "balance": 862000},
    "kb_housing": {"bank": "국민은행", "name": "KB 주택청약종합저축", "number": "2815**-**-***776", "balance": 2400000},
    "kakaopay": {"bank": "카카오페이", "name": "카카오페이머니", "number": "", "balance": 84600},
}
CARDS = {  # account: where a check card takes the money at once; credit cards are billed on the 14th of the next month
    "hyundai": {"name": "현대카드 M", "network": "Mastercard", "last4": "4092", "account": None},
    "shinhan": {"name": "신한카드 Deep Dream", "network": "Visa", "last4": "7715", "account": None},
    "kb_check": {"name": "KB국민 노리2 체크카드", "network": "Mastercard", "last4": "2360", "account": "kb"},
}
BILL_ACCOUNT, BILL_DAY = "hana", 14
OWN = {"tr7": "toss", "tr8": "hana", "tr9": "kb"}  # recipients that are the user's own accounts
RECIPIENTS = [
    ("tr1", "Jaeseung", "카카오뱅크", "3333-**-***7214"), ("tr2", "Caitlin", "신한은행", "110-***-***863"),
    ("tr3", "Geonwoo", "국민은행", "8021**-**-***419"), ("tr4", "Jiho", "토스뱅크", "1000-****-9035"),
    ("tr5", "엄마", "농협은행", "302-****-****-51"), ("tr6", "월세", "우리은행", "1002-***-***680"),
    *[(i, "내 " + ACCOUNTS[k]["name"], ACCOUNTS[k]["bank"], ACCOUNTS[k]["number"]) for i, k in OWN.items()]]
LOAN = {"principal": 5000000, "annual_rate": 4.2, "months": 36, "paid": 11}  # first payment 2026-01-20
PASS_PURCHASE = ("2026-10-16", 8000)  # Tmoney 2-day pass, also listed in tmoney.py
MERCHANTS = [  # merchant, category, min and max in 100 won
    ("동네마트", "식비", 120, 480), ("한식당", "식비", 90, 320), ("배달 주문", "식비", 150, 360), ("분식집", "식비", 50, 140),
    ("카페", "카페", 45, 130), ("베이커리", "카페", 60, 180), ("온라인 쇼핑몰", "쇼핑", 190, 890), ("의류 매장", "쇼핑", 290, 790),
    ("고속버스 예매", "교통", 100, 300), ("택시", "교통", 60, 210), ("영화관", "문화", 140, 300), ("서점", "문화", 120, 350),
    ("생활용품점", "생활", 50, 250), ("약국", "의료", 40, 150),
]
_SHOPS = [("편의점", "식비", 20, 90), ("햄버거 가게", "식비", 60, 130), ("동네 카페", "카페", 45, 90), ("빵집", "카페", 50, 140),
          ("꽃집", "쇼핑", 150, 350), ("문구점", "쇼핑", 30, 150), ("전시회 입장권", "문화", 120, 200), ("세탁소", "생활", 60, 180)]
_WALLET = [  # KakaoPay: date, time, description, amount, category, memo; "충전" also leaves the KB account
    ("2026-10-05", "12:10", "충전", 50000, "충전", ""), ("2026-10-09", "15:32", "동네 카페", -6500, "결제", ""),
    ("2026-10-17", "21:04", "편의점", -4800, "결제", ""), ("2026-10-24", "18:20", "Geonwoo", -12000, "송금", "영화표"),
    ("2026-11-08", "11:45", "충전", 50000, "충전", ""), ("2026-11-13", "18:37", "분식집", -8500, "결제", ""),
    ("2026-11-20", "09:01", "충전", 50000, "충전", ""), ("2026-11-20", "09:02", "전기요금", -28950, "청구서", "11월"),
    ("2026-11-22", "13:15", "Jiho", 14500, "받음", "택시비"), ("2026-11-24", "10:30", "도시가스 요금", -36110, "청구서", "11월"),
    ("2026-12-07", "19:12", "충전", 30000, "충전", ""), ("2026-12-09", "20:45", "Jiho", -8500, "송금", "카페"),
    ("2026-12-10", "22:08", "편의점", -3200, "결제", ""), ("2026-12-13", "14:26", "Jaeseung", 9000, "받음", "떡볶이"),
    ("2026-12-14", "16:50", "서점", -12600, "결제", "")]


def month_end(month: str) -> str:
    return f"{month}-{calendar.monthrange(int(month[:4]), int(month[5:]))[1]}"


def next_month(month: str) -> str:
    return (dt.date.fromisoformat(month_end(month)) + dt.timedelta(1)).isoformat()[:7]


def next_day_of_month(day: int) -> str:
    """Next date after today on this day of the month (29-31 become the last day)."""
    month = TODAY[:7] if min(f"{TODAY[:7]}-{day:02d}", month_end(TODAY[:7])) > TODAY else next_month(TODAY[:7])
    return min(f"{month}-{day:02d}", month_end(month))


def loan_payment(principal: int, annual_rate: float, months: int) -> int:
    """Equal monthly payment."""
    r = annual_rate / 1200
    return round(principal / months if r == 0 else principal * r / (1 - (1 + r) ** -months))


# ---------- opening data ----------
def _trips(opening: int) -> tuple:
    """Commuting by transit card, topped up with 20,000 won when the balance gets low."""
    trips, top_ups, balance, day = [], [], opening, dt.date(2026, 1, 2)
    while day.isoformat() <= TODAY:
        date, r = day.isoformat(), rng("trips", day)
        rides = []
        if day.weekday() < 5:
            rides = [(f"08:{42 if date == TODAY else r.randint(33, 55)}", "subway", "2호선", "신촌역", "을지로입구역", 1550)]
            rides.append((f"18:{r.randint(10, 50)}", *(("bus", "273", "종로2가", "신촌역", 1500) if r.random() < 0.4
                                                       else ("subway", "2호선", "을지로입구역", "신촌역", 1550))))
        elif r.random() < 0.3:
            rides = [(f"13:{r.randint(10, 50)}", "subway", "2호선", "신촌역", "강남역", 1750),
                     (f"19:{r.randint(10, 50)}", "subway", "2호선", "강남역", "신촌역", 1750)]
        for time, mode, line, start, end, fare in rides:
            if f"{date}T{time}" > NOW:
                continue
            if balance < fare + 1500:
                balance += 20000
                top_ups.append((date, f"{time[:3]}{int(time[3:]) - 3:02d}", 20000))
            balance -= fare
            trips.append({"date": date, "time": time, "mode": mode, "line": line, "board_at": start, "get_off_at": end, "fare": fare})
        day += dt.timedelta(1)
    return trips, top_ups, balance


TMONEY_BALANCE = 8450
TRIPS, TOP_UPS, _end = _trips((TMONEY_BALANCE - _trips(0)[2]) % 20000)
assert _end == TMONEY_BALANCE


def _seed_charges() -> list:
    rows = [("shinhan", d, t, "모바일 티머니 충전", "교통", a, "tmoney") for d, t, a in TOP_UPS]
    rows.append(("shinhan", PASS_PURCHASE[0], "20:14", "기후동행카드 2일권", "교통", PASS_PURCHASE[1], "tmoney"))
    for m in range(1, 13):
        month, r = f"2026-{m:02d}", rng("cards", m)
        rows.append(("shinhan", f"{month}-12", "03:00", "음악 스트리밍 구독", "문화", 10900, ""))
        for card, count in (("hyundai", 5), ("shinhan", 1), ("kb_check", 4)):
            for day in r.sample(range(1, 29), count):
                shop, cat, low, high = r.choice(_SHOPS)
                rows.append((card, f"{month}-{day:02d}", f"{r.randint(11, 20)}:{r.randint(10, 59)}", shop, cat,
                             r.randint(low, high) * 100, "apple_pay" if r.random() < 0.6 else ""))
    rows = sorted((r for r in rows if f"{r[1]}T{r[2]}" <= NOW), key=lambda r: r[1:3])
    return [dict(zip(("id", "card", "date", "time", "merchant", "category", "amount", "via"), (f"c{n}", *r))) for n, r in enumerate(rows, 1)]


def _seed_entries() -> list:
    rows = []  # account, date, time, description, amount, category, memo, recipient id

    def add(account, date, time, description, amount, category="이체", memo="", to=None):
        rows.append((account, date, time, description, amount, category, memo, to))

    def own(source, target, date, time, amount):
        to = next((i for i, k in OWN.items() if k == target), None)
        add(source, date, time, ACCOUNTS[target]["name"], -amount, "저축" if to is None else "이체", "", to)
        add(target, date, time, ACCOUNTS[source]["name"], amount, "입금")

    friends = [("tr1", "Jaeseung"), ("tr2", "Caitlin"), ("tr3", "Geonwoo"), ("tr4", "Jiho")]
    for m in range(1, 13):
        month, r, t = f"2026-{m:02d}", rng("hana", f"2026-{m:02d}"), rng("ledger", m)
        for day in sorted(r.sample(range(1, 29), 20), reverse=True):
            shop, cat, low, high = r.choice(MERCHANTS)
            add("hana", f"{month}-{day:02d}", f"{t.randint(11, 20)}:{t.randint(10, 59)}", shop, -r.randint(low, high) * 100, cat)
        add("hana", f"{month}-25", "09:00", "급여", 2110000, "입금")
        add("hana", month_end(month), "09:00", "월세", -550000, "이체", "", "tr6")
        own("hana", "toss", f"{month}-02", "08:00", 140000)
        own("hana", "hana_savings", f"{month}-10", "08:00", 300000)
        own("hana", "kb", f"{month}-26", "08:00", 450000)
        own("kb", "kb_housing", f"{month}-27", "08:00", 100000)
        add("kb", f"{month}-20", "07:00", "KB 신용대출 상환", -loan_payment(LOAN["principal"], LOAN["annual_rate"], LOAN["months"]), "대출")
        add("kb", f"{month}-22", "07:00", "관리비", -t.randint(780, 940) * 100, "생활비")
        add("toss", f"{month}-01", "09:00", "엄마", -100000, "이체", "용돈", "tr5")
        add("toss", f"{month}-15", "04:00", "통장 이자", t.randint(400, 700), "입금")
        if m < 11:
            to, name = t.choice(friends)
            add("toss", f"{month}-{t.randint(3, 27):02d}", "19:30", name, -t.randint(8, 38) * 1000, "이체", t.choice(["저녁값", "택시비", "영화표"]), to)
    for date, to, name, amount, memo in [("2026-11-15", "tr4", "Jiho", 30000, "생일 선물"), ("2026-11-28", "tr3", "Geonwoo", 18000, "점심값"),
                                         ("2026-12-04", "tr2", "Caitlin", 23500, "공연 굿즈"), ("2026-12-11", "tr1", "Jaeseung", 12000, "택시비")]:
        add("toss", date, "20:15", name, -amount, "이체", memo, to)
    add("kb", "2026-07-15", "10:05", "JPY 30,000.00 환전", -281492, "환전")
    add("kb", "2026-09-04", "11:20", "USD 120.00 환전", -168295, "환전")
    add("kb", "2026-10-12", "10:40", "JPY 15,000.00 환전", -139744, "환전")
    for date, time, text, amount, cat, memo in _WALLET:
        add("kakaopay", date, time, text, amount, cat, memo)
        if text == "충전":
            add("kb", date, time, "카카오페이 충전", -amount, "이체")
    for c in CHARGES:
        if CARDS[c["card"]]["account"]:
            add(CARDS[c["card"]]["account"], c["date"], c["time"], c["merchant"], -c["amount"], "카드")
    for card in ("hyundai", "shinhan"):
        for m in range(1, 12):
            bill = sum(c["amount"] for c in CHARGES if c["card"] == card and c["date"][:7] == f"2026-{m:02d}")
            add(BILL_ACCOUNT, f"2026-{m + 1:02d}-{BILL_DAY}", "06:00", f"{CARDS[card]['name']} 대금", -bill, "카드대금")
    rows = sorted((r for r in rows if f"{r[1]}T{r[2]}" <= NOW), key=lambda r: r[1:3])
    return [dict(zip(("id", "account", "date", "time", "description", "amount", "category", "memo", "to"), (f"tx{n}", *r)))
            for n, r in enumerate(rows, 1)]


CHARGES = _seed_charges()
ENTRIES = _seed_entries()


# ---------- session data ----------
def find(items: list, item_id: str, kind: str) -> dict:
    for x in items:
        if x["id"] == item_id:
            return x
    raise ValueError(f"unknown {kind}: {item_id}")


def positive(amount: float) -> None:
    if amount <= 0:
        raise ValueError("amount must be positive")


def check_month(month: str) -> str:
    year, _, mon = month.partition("-")
    if not (len(month) == 7 and year.isdigit() and mon.isdigit() and 1 <= int(mon) <= 12):
        raise ValueError(f"month must be YYYY-MM: {month}")
    if not FIRST_MONTH <= month <= TODAY[:7]:
        raise ValueError(f"month must be from {FIRST_MONTH} to {TODAY[:7]}: {month}")
    return month


def check_future(date: str) -> str:
    if dt.date.fromisoformat(date).isoformat() <= TODAY:
        raise ValueError(f"date must be after today ({TODAY}): {date}")
    return date


def accounts() -> dict:
    return state("finance.accounts", ACCOUNTS)


def entries() -> list:
    return state("finance.entries", ENTRIES)


def charges() -> list:
    return state("finance.charges", CHARGES)


def view(account_id: str, key: str) -> Account:
    """An account as one app shows it, under that app's id."""
    a = accounts()[key]
    return {"id": account_id, "bank": a["bank"], "name": a["name"], "number": a["number"], "balance": a["balance"]}


def key_of(ids: dict, account_id: str) -> str:
    if account_id not in ids:
        raise ValueError(f"unknown account id: {account_id}")
    return ids[account_id]


def move(account: str, amount: int, description: str, category: str = "이체", memo: str = "", to: Optional[str] = None) -> str:
    """Add (or, if negative, take) money now and return the new entry's id."""
    a = accounts()[account]
    if a["balance"] + amount < 0:
        raise ValueError(f"insufficient balance in {a['name']}: {a['balance']:,}원")
    a["balance"] += amount
    entry_id = new_id("transaction")
    entries().append({"id": entry_id, "account": account, "date": TODAY, "time": NOW[11:], "description": description,
                      "amount": amount, "category": category, "memo": memo, "to": to})
    return entry_id


def move_between(source: str, target: str, amount: int, memo: str = "", category: str = "이체", to: Optional[str] = None) -> str:
    """Move money between two of the user's accounts and return the sending entry's id."""
    positive(amount)
    if source == target:
        raise ValueError("both accounts are the same")
    entry_id = move(source, -amount, accounts()[target]["name"], category, memo, to)
    move(target, amount, accounts()[source]["name"], "입금", memo)
    return entry_id


def history(account: str, month: Optional[str] = None, query: str = "", direction: Optional[str] = None, limit: int = 10) -> list[AccountEntry]:
    """Newest first; balance_after is counted back from the current balance."""
    if month:
        check_month(month)
    balance, rows = accounts()[account]["balance"], []
    for e in reversed(entries()):
        if e["account"] == account:
            rows.append({**{k: e[k] for k in ("id", "date", "time", "description", "memo", "category", "amount")}, "balance_after": balance})
            balance -= e["amount"]
    return [r for r in rows if (not month or r["date"][:7] == month) and query.lower() in f"{r['description']} {r['memo']} {r['category']}".lower()
            and (direction is None or (r["amount"] > 0) == (direction == "in"))][:limit]


def top_up_wallet(amount: int) -> str:
    """Move money from the linked bank account to the KakaoPay wallet."""
    move("kb", -amount, "카카오페이 충전")
    return move("kakaopay", amount, "충전", "충전")


def pay_from_wallet(amount: int, description: str, category: str, memo: str = "") -> str:
    """Pay with KakaoPay; a shortage is topped up from the linked account in units of 10,000 won, like the real app."""
    positive(amount)
    short = amount - accounts()["kakaopay"]["balance"]
    if short > 0:
        top_up_wallet(-(-short // 10000) * 10000)
    return move("kakaopay", -amount, description, category, memo)


def charge_card(card: str, merchant: str, amount: int, category: str, via: str) -> str:
    """Pay with a card now; a check card also takes the money from its account."""
    account = CARDS.get(card, {}).get("account")
    if account:
        move(account, -amount, merchant, "카드")
    charge_id = new_id("payment")
    charges().append({"id": charge_id, "card": card, "date": TODAY, "time": NOW[11:], "merchant": merchant, "category": category,
                      "amount": amount, "via": via})
    return charge_id


def spending(account: str, month: str) -> list:
    """Purchases paid straight from an account in a month, newest first (no transfers, bills or card payments)."""
    check_month(month)
    return [{"date": e["date"], "merchant": e["description"], "category": e["category"], "amount": -e["amount"]}
            for e in reversed(entries()) if e["account"] == account and e["date"][:7] == month and e["category"] in get_args(Category)]


def summarize(rows: list, month: str) -> SpendingSummary:
    sums: dict = {}
    for t in rows:
        sums[t["category"]] = sums.get(t["category"], 0) + t["amount"]
    total = sum(sums.values())
    return {"month": month, "through_date": min(TODAY, month_end(month)), "total": total,
            "categories": [{"category": c, "amount": a, "percent": round(a / total * 100, 1)} for c, a in sorted(sums.items(), key=lambda x: -x[1])]}


def saved_recipients(app: str) -> list:
    return state(f"{app}.recipients", [{"id": i, "name": n, "bank": b, "account_number": a, "pinned": i in ("tr1", "tr5")} for i, n, b, a in RECIPIENTS])


def recipients(app: str) -> list:
    """The app's saved recipients with the date money was last sent to them."""
    last = {e["to"]: e["date"] for e in entries() if e["to"]}
    return [{**r, "last_sent": last.get(r["id"])} for r in saved_recipients(app)]


def search_recipients(app: str, name: str) -> list[Recipient]:
    rows = [r for r in recipients(app) if name.lower() in r["name"].lower()]
    return sorted(sorted(rows, key=lambda r: r["last_sent"] or "", reverse=True), key=lambda r: not r["pinned"])


def transfer(app: str, recipient_id: str, amount: int, source: str, memo: str = "") -> tuple:
    """Send money to a saved recipient; returns (entry id, summary)."""
    positive(amount)
    to, acc = find(recipients(app), recipient_id, "recipient_id"), accounts()[source]
    if recipient_id in OWN:
        entry_id = move_between(source, OWN[recipient_id], amount, memo, to=recipient_id)
    else:
        entry_id = move(source, -amount, to["name"], "이체", memo, recipient_id)
    return entry_id, (f"{to['name']} ({to['bank']} {to['account_number']})에게 {amount:,}원 송금, 출금 {acc['name']} {acc['number']}"
                      + (f", 메모: {memo}" if memo else ""))
