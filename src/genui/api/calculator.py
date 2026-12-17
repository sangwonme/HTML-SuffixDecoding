"""Calculator for ChatGPT/Claude: math with steps, conversions, statistics, dates, money and other exact tools."""
from __future__ import annotations

import ast
import math
import re
import statistics
from calendar import monthrange as _monthrange
from datetime import date as _date, datetime as _datetime, timedelta as _timedelta
from decimal import Decimal
from fractions import Fraction
from itertools import takewhile as _takewhile
from typing import Literal, Optional, TypedDict

from . import kb_bank as _kb
from ._core import NOW, TODAY
from ._productivity import check_dates as _check_dates, utc_offset as _utc_offset


class Step(TypedDict):
    explanation: str
    expression: str


class Solution(TypedDict):
    problem: str
    variable: Optional[str]
    result: str
    steps: list[Step]


class Point(TypedDict):
    x: float
    y: float


class Conversion(TypedDict):
    value: float
    from_unit: str
    result: float
    to_unit: str
    rate: float  # to_unit per one from_unit; for temperatures see formula
    formula: str


class CurrencyConversion(Conversion):
    rate_time: str
    source: str


class BaseConversion(TypedDict):
    value: str
    from_base: int
    result: str
    to_base: int
    decimal_value: int


class ZoneTime(TypedDict):
    from_city: str
    from_date: str
    from_time: str
    to_city: str
    to_date: str
    to_time: str
    difference_hours: float


class Percentage(TypedDict):
    question: str
    result: float
    is_percent: bool
    formula: str


class Statistics(TypedDict):
    count: int
    sum: float
    mean: float
    median: float
    modes: list[float]  # empty when every value is different
    minimum: float
    maximum: float
    range: float
    first_quartile: float
    third_quartile: float
    population_sd: float
    sample_sd: Optional[float]
    sorted_values: list[float]


class WeightedAverage(TypedDict):
    average: float
    total_weight: float
    formula: str


class Factorization(TypedDict):
    number: int
    is_prime: bool
    prime_factors: str
    divisors: list[int]


class NumberFacts(TypedDict):
    numbers: list[Factorization]
    greatest_common_divisor: int
    least_common_multiple: int


class Counting(TypedDict):
    n: int
    r: int
    permutations: int  # order matters
    combinations: int  # order does not matter
    formulas: list[str]


class Geometry(TypedDict):
    shape: str
    perimeter: Optional[float]
    area: Optional[float]  # surface area of a solid
    volume: Optional[float]
    formulas: list[str]


class DateInfo(TypedDict):
    date: str
    weekday: str
    days_from_today: int
    iso_week: int


class DateDifference(TypedDict):
    start: str
    end: str
    total_days: int  # negative if end is before start
    years: int
    months: int
    days: int
    weekdays: int    # Monday to Friday after start, up to end


class BalanceRow(TypedDict):
    month: int
    balance: int


class Loan(TypedDict):
    principal: int
    annual_rate_percent: float
    months: int
    monthly_payment: int
    total_payment: int
    total_interest: int
    balances: list[BalanceRow]


class Savings(TypedDict):
    total_deposits: int
    interest: int
    final_balance: int
    balances: list[BalanceRow]


class TextLength(TypedDict):
    characters: int
    characters_without_spaces: int
    words: int
    sentences: int
    paragraphs: int
    reading_minutes: float


_TOKEN = re.compile(r"\d+\.?\d*|\.\d+|sqrt|sin|cos|tan|log|ln|abs|pi|[a-z]|\*\*|[-+*/()]")
_FUNCTIONS = {"sin": lambda v: math.sin(math.radians(v)), "cos": lambda v: math.cos(math.radians(v)),
              "tan": lambda v: math.tan(math.radians(v)), "log": math.log10, "ln": math.log, "abs": abs}  # angles in degrees
_OPS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "×", ast.Div: "÷", ast.Pow: "^"}
# A polynomial is a list of Fractions, lowest power first; a plain number has length 1.


def _trim(p: list) -> list:
    while len(p) > 1 and p[-1] == 0:
        p = p[:-1]
    return p


def _add(a: list, b: list, sign: int = 1) -> list:
    n = max(len(a), len(b))
    return _trim([(a[i] if i < len(a) else Fraction(0)) + sign * (b[i] if i < len(b) else 0) for i in range(n)])


def _mul(a: list, b: list) -> list:
    out = [Fraction(0)] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] += x * y
    return _trim(out)


def _sqrt(v: Fraction) -> Optional[Fraction]:
    """Exact rational square root, or None."""
    r = Fraction(math.isqrt(v.numerator), math.isqrt(v.denominator))
    return r if r * r == v else None


def _root(v: Fraction) -> Decimal:
    return (Decimal(v.numerator) / v.denominator).sqrt()


def _num(v: Fraction) -> str:
    d = v.denominator
    while d % 2 == 0:
        d //= 2
    while d % 5 == 0:
        d //= 5
    if v.denominator == 1 or (d > 1 and v.denominator <= 10000):
        return str(v)
    text = f"{Decimal(v.numerator) / v.denominator:f}"
    if len(text.partition(".")[2]) <= 8:
        return text
    return f"{float(v):.6g}" if abs(v) < Fraction(1, 10**6) else f"{Decimal(v.numerator) / v.denominator:.8f}".rstrip("0").rstrip(".")


def _show(p: list, x: str) -> str:
    out = ""
    for i in range(len(p) - 1, -1, -1):
        if p[i] == 0 and len(p) > 1:
            continue
        name = "" if i == 0 else x if i == 1 else f"{x}^{i}"
        c = _num(abs(p[i]))
        c = "" if c == "1" and name else f"({c})" if "/" in c and name else c
        out += (" - " if p[i] < 0 else " + ") + c + name
    return out[3:] if out.startswith(" + ") else "-" + out[3:]


def _clean(text: str) -> str:
    """Lower case with Python operators; 15% becomes (15/100), √16 becomes sqrt(16)."""
    if len(text) > 200:
        raise ValueError("problem is too long")
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text.lower())
    for a, b in (("×", "*"), ("÷", "/"), ("−", "-"), ("²", "^2"), ("³", "^3"), ("π", "pi"), ("^", "**")):
        text = text.replace(a, b)
    text = re.sub(r"√\s*(\d+\.?\d*)", r"sqrt(\1)", text).replace("√", "sqrt")
    return re.sub(r"(\d+\.?\d*)\s*%(\s*of\b)?", lambda m: f"({m[1]}/100)" + ("*" if m[2] else ""), text)


def _names(text: str) -> list[str]:
    return sorted({t for t in _TOKEN.findall(text) if len(t) == 1 and t.isalpha()})


def _parse(text: str) -> ast.AST:
    tokens = _TOKEN.findall(text)
    if "".join(tokens) != re.sub(r"\s", "", text):
        raise ValueError(f"unsupported math: {text}")
    out = ""
    for prev, tok in zip([""] + tokens, tokens):  # 2x, 2(x+1), (x+1)(x-1) -> explicit *
        implicit = prev and prev not in ("sqrt", *_FUNCTIONS) and prev[-1] not in "+-*/(" and tok[0] not in "+-*/)"
        out += ("*" if implicit else "") + tok
    try:
        return ast.parse(out, mode="eval").body
    except SyntaxError:
        raise ValueError(f"cannot read: {text}")


def _eval(n: ast.AST, steps: list, env: dict) -> list:
    """Value of a parsed expression; env gives each variable as a polynomial."""
    if isinstance(n, ast.Constant) and type(n.value) in (int, float):
        return [Fraction(str(n.value))]
    if isinstance(n, ast.Name) and (n.id == "pi" or n.id in env):
        return [Fraction(str(math.pi))] if n.id == "pi" else env[n.id]
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
        v = _eval(n.operand, steps, env)
        return _mul([Fraction(-1)], v) if isinstance(n.op, ast.USub) else v
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and len(n.args) == 1:
        v, name = _eval(n.args[0], steps, env), n.func.id
        if len(v) > 1:
            raise ValueError(f"{name} of a variable is not supported")
        if name == "sqrt" and v[0] >= 0:
            exact = _sqrt(v[0])
            r, shown = exact if exact is not None else Fraction(f"{_root(v[0]):.12f}"), f"√{_num(v[0])}"
        elif name in _FUNCTIONS and not (name in ("log", "ln") and v[0] <= 0) and not (name == "tan" and v[0] % 180 == 90):
            r, shown = Fraction(f"{float(_FUNCTIONS[name](float(v[0]))):.12f}"), f"{name}({_num(v[0])})"
            exact = r if len(str(r)) < 8 else None
        else:
            raise ValueError(f"{name}({_num(v[0])}) has no value")
        steps.append({"explanation": "Square root" if name == "sqrt" else name, "expression": f"{shown} {'=' if exact is not None else '≈'} {_num(r)}"})
        return [r]
    if not isinstance(n, ast.BinOp) or type(n.op) not in _OPS:
        raise ValueError("unsupported math")
    a, b, op = _eval(n.left, steps, env), _eval(n.right, steps, env), _OPS[type(n.op)]
    if op in "+-":
        r = _add(a, b, 1 if op == "+" else -1)
    elif op == "×":
        r = _mul(a, b)
    elif op == "÷":
        if len(b) > 1 or b[0] == 0:
            raise ValueError("cannot divide by zero or by a variable")
        r = [x / b[0] for x in a]
    else:
        e = b[0]
        size = max(max(x.numerator.bit_length(), x.denominator.bit_length()) for x in a)
        if len(b) > 1 or e.denominator != 1 or size * abs(e) > 2000 or (len(a) - 1) * abs(e) > 10 or abs(e) > 1000:
            raise ValueError("powers must be whole numbers and not too large")
        if e < 0 and (len(a) > 1 or a[0] == 0):
            raise ValueError("negative power of zero or of a variable")
        r = [a[0] ** int(e)] if len(a) == 1 else [Fraction(1)]
        for _ in range(int(e) if len(a) > 1 else 0):
            r = _mul(r, a)
    if len(a) == len(b) == 1:
        names = {"+": "Add", "-": "Subtract", "×": "Multiply", "÷": "Divide", "^": "Power"}
        steps.append({"explanation": names[op], "expression": f"{_num(a[0])} {op} {_num(b[0])} = {_num(r[0])}"})
    return r


def _solve(left: list, right: list, x: str, steps: list) -> str:
    def step(text, lhs, rhs):
        steps.append({"explanation": text, "expression": f"{lhs} = {rhs}"})

    step("Start with the equation", _show(left, x), _show(right, x))
    p = _add(left, right, -1)
    if len(p) == 1:
        return "No solution" if p[0] else f"Every value of {x} works"
    if len(p) > 3:
        raise ValueError("only linear and quadratic equations are supported")
    if len(p) == 2:
        if len(left) > 2 or len(right) > 2:
            left, right = p, [Fraction(0)]
            step("Move everything to the left side", _show(left, x), "0")
        for i, side in ((1, right), (0, left)):  # variable to the left, number to the right
            v = side[i] if i < len(side) else 0
            if v:
                term = [Fraction(0)] * i + [v]
                left, right = _add(left, term, -1), _add(right, term, -1)
                word = "Subtract" if v > 0 else "Add"
                move = f"{word} {_show([abs(c) for c in term], x)} {'from' if v > 0 else 'to'} both sides"
                step(move, _show(left, x), _show(right, x))
        a, v = left[1], right[0] / left[1]
        if a != 1:
            step(f"Divide both sides by {_num(a)}", x, _num(v))
        return f"{x} = {_num(v)}"
    c, b, a = p
    d = b * b - 4 * a * c
    if right != [0]:
        step("Move everything to the left side", _show(p, x), "0")
    step("Find the discriminant b^2 - 4ac", "D", _num(d))
    if d < 0:
        return "No real solution"
    step("Use the quadratic formula", x, f"({_num(-b)} ± √{_num(d)}) / {_num(2 * a)}")
    r = _sqrt(d)
    if r is not None:
        return " or ".join(f"{x} = {_num(v)}" for v in sorted({(-b - r) / (2 * a), (-b + r) / (2 * a)}))
    s = Fraction(_root(d))
    return " or ".join(f"{x} ≈ {float(v):.4f}" for v in sorted([(-b - s) / (2 * a), (-b + s) / (2 * a)]))


def calculate_math(problem: str) -> Solution:
    """Solve '2x + 4 = 6', 'x^2 = 9' or '15% of 84000' with steps; one variable, + - * / ^ ( ) sqrt sin cos tan (degrees) log ln abs pi."""
    text = _clean(problem)
    names, sides = _names(text), text.split("=")
    if len(names) > 1 or len(sides) > 2:
        raise ValueError("use one variable and at most one '='")
    x, steps = names[0] if names else None, []
    vals = [_eval(_parse(s), steps, {x: [Fraction(0), Fraction(1)]}) for s in sides]
    if len(vals) == 2:
        if x is None:
            raise ValueError("an equation needs a variable")
        steps = []
        result = _solve(vals[0], vals[1], x, steps)
    else:
        result = _show(vals[0], x or "")
        if x:
            steps = [{"explanation": "Simplify", "expression": result}]
        elif "/" in result:
            result += f" (≈ {float(vals[0][0]):.4f})"
    return {"problem": problem, "variable": x, "result": result, "steps": steps}


def calculate_equation_system(equations: list[str]) -> Solution:
    """Solve 2 to 4 linear equations together, e.g. ["x + y = 10", "2x - y = 2"], with elimination steps."""
    texts = [_clean(e) for e in equations]
    names = _names(" ".join(texts))
    if not 2 <= len(texts) <= 4 or not names or any(t.count("=") != 1 for t in texts):
        raise ValueError("give 2 to 4 equations with one '=' each")
    sides = [[_parse(s) for s in t.split("=")] for t in texts]

    def value(pair, point):
        env = {n: [Fraction(v)] for n, v in zip(names, point)}
        return _eval(pair[0], [], env)[0] - _eval(pair[1], [], env)[0]
    rows, k, test = [], len(names), [3, 5, 7, 11]
    for pair in sides:
        zero = value(pair, [0] * k)
        row = [value(pair, [int(i == j) for j in range(k)]) - zero for i in range(k)]
        if sum(a * t for a, t in zip(row, test)) != value(pair, test[:k]) - zero:
            raise ValueError("only linear equations are supported")
        rows.append(row + [-zero])

    def show(row):
        terms = "".join(f" {'-' if a < 0 else '+'} {'' if abs(a) == 1 else _num(abs(a))}{n}" for a, n in zip(row, names) if a)
        return f"{terms[3:] if terms.startswith(' + ') else '-' + terms[3:] if terms else '0'} = {_num(row[-1])}"
    steps, done = [{"explanation": f"Equation {i}", "expression": show(r)} for i, r in enumerate(rows, 1)], 0
    for j, name in enumerate(names):
        pivot = next((i for i in range(done, len(rows)) if rows[i][j]), None)
        if pivot is None:
            continue
        rows[done], rows[pivot] = rows[pivot], rows[done]
        rows[done] = [a / rows[done][j] for a in rows[done]]
        for i, r in enumerate(rows):
            if i != done and r[j]:
                rows[i] = [a - r[j] * b for a, b in zip(r, rows[done])]
                steps.append({"explanation": f"Remove {name} from equation {i + 1}", "expression": show(rows[i])})
        done += 1
    if any(not any(r[:-1]) and r[-1] for r in rows):
        result = "No solution"
    elif done < k:
        result = "Infinitely many solutions"
    else:
        result = ", ".join(f"{n} = {_num(r[-1])}" for n, r in zip(names, rows))
    return {"problem": "; ".join(equations), "variable": ", ".join(names), "result": result, "steps": steps}


def list_graph_points(expression: str, x_min: float = -5, x_max: float = 5, count: int = 11) -> list[Point]:
    """List points of y = expression in x for drawing a graph; x values where it has no value are left out."""
    text = re.sub(r"^\s*(y|f\(x\))\s*=", "", _clean(expression))
    tree = _parse(text)
    if x_min >= x_max or not 2 <= count <= 50 or set(_names(text)) - {"x"}:
        raise ValueError("use the variable x, x_min < x_max and a count of 2 to 50")
    out = []
    for i in range(count):
        x = Fraction(str(x_min)) + (Fraction(str(x_max)) - Fraction(str(x_min))) * i / (count - 1)
        try:
            out.append({"x": round(float(x), 6), "y": round(float(_eval(tree, [], {"x": [x]})[0]), 6)})
        except ValueError:
            pass
    return out


# dimension | unit and its other names | size in the base unit
_UNITS = """length|mm millimeter 밀리미터|0.001
length|cm centimeter 센티미터|0.01
length|m meter metre 미터|1
length|km kilometer kilometre 킬로미터|1000
length|in inch inches 인치|0.0254
length|ft foot feet 피트|0.3048
length|yd yard 야드|0.9144
length|mi mile 마일|1609.344
mass|mg milligram|0.000001
mass|g gram 그램|0.001
mass|kg kilogram 킬로그램|1
mass|t ton tonne 톤|1000
mass|oz ounce 온스|0.028349523125
mass|lb lbs pound 파운드|0.45359237
volume|ml milliliter cc 밀리리터|0.001
volume|l liter litre 리터|1
volume|m3 m³|1000
volume|tsp teaspoon|0.00492892159375
volume|tbsp tablespoon|0.01478676478125
volume|cup 컵|0.2365882365
volume|floz fl_oz|0.0295735295625
volume|gal gallon 갤런|3.785411784
area|cm2 cm²|0.0001
area|m2 m² sqm 제곱미터|1
area|km2 km²|1000000
area|ha hectare|10000
area|acre 에이커|4046.8564224
area|ft2 ft² sqft|0.09290304
area|pyeong 평|3.305785
speed|m/s|1
speed|km/h kmh kph|0.2777777777777778
speed|mph|0.44704
speed|knot kn|0.5144444444444445
time|s sec second 초|1
time|min minute 분|60
time|h hr hour 시간|3600
time|day 일|86400
time|week 주|604800
data|byte b|1
data|kb kilobyte|1000
data|mb megabyte|1000000
data|gb gigabyte|1000000000
data|tb terabyte|1000000000000
energy|j joule|1
energy|kj kilojoule|1000
energy|cal calorie|4.184
energy|kcal kilocalorie 칼로리|4184
energy|kwh|3600000
temperature|c celsius °c 섭씨|0
temperature|f fahrenheit °f 화씨|0
temperature|k kelvin|0"""


def _unit(text: str) -> tuple:
    """(dimension, short name, size) of a unit."""
    t = text.strip().lower()
    for name in (t, t[:-1] if t.endswith("s") else t):
        for line in _UNITS.splitlines():
            dimension, names, size = line.split("|")
            if name in names.split():
                return dimension, names.split()[0], float(size)
    raise ValueError(f"unknown unit: {text}")


def _round(v: float) -> float:
    return float(f"{v:.8g}")


def convert_units(value: float, from_unit: str, to_unit: str) -> Conversion:
    """Convert length, mass, volume, area (pyeong too), speed, time, data, energy or temperature, e.g. "mile" to "km"."""
    (d1, u1, s1), (d2, u2, s2) = _unit(from_unit), _unit(to_unit)
    if d1 != d2:
        raise ValueError(f"cannot convert {d1} to {d2}")
    if d1 == "temperature":
        to_c = {"c": (1, 0), "f": (5 / 9, -32 * 5 / 9), "k": (1, -273.15)}  # °C = a * value + b
        (a1, b1), (a2, b2) = to_c[u1], to_c[u2]
        result, rate, names = (a1 * value + b1 - b2) / a2, a1 / a2, {"c": "°C", "f": "°F", "k": "K"}
        shift = _round((b1 - b2) / a2)
        return {"value": value, "from_unit": names[u1], "result": _round(round(result, 8)), "to_unit": names[u2], "rate": _round(rate),
                "formula": f"{names[u2]} = {names[u1]} × {_round(rate):g} {'-' if shift < 0 else '+'} {abs(shift):g}"}
    return {"value": value, "from_unit": u1, "result": _round(value * s1 / s2), "to_unit": u2, "rate": _round(s1 / s2),
            "formula": f"{value:g} {u1} × {_round(s1 / s2):.8g} = {_round(value * s1 / s2):.8g} {u2}"}


def convert_currency(amount: float, from_currency: Literal["KRW", "USD", "EUR", "JPY", "CNY", "GBP", "THB"],
                     to_currency: Literal["KRW", "USD", "EUR", "JPY", "CNY", "GBP", "THB"] = "KRW") -> CurrencyConversion:
    """Convert an amount with today's base rates, without a bank fee."""
    won = {"KRW": 1.0, **{r["currency"]: r["rate_krw"] / r["unit"] for r in _kb.list_exchange_rates()}}
    rate = won[from_currency] / won[to_currency]
    result = round(amount * rate, 0 if to_currency in ("KRW", "JPY") else 2)
    return {"value": amount, "from_unit": from_currency, "result": result, "to_unit": to_currency, "rate": _round(rate),
            "formula": f"{amount:,g} {from_currency} × {_round(rate):.8g} = {result:,.10g} {to_currency}", "rate_time": NOW, "source": "KB국민은행"}


def convert_time_zone(time: str, from_city: str, to_city: str, date: str = TODAY) -> ZoneTime:
    """Convert a local time in one city to another, e.g. "Seoul" to "New York", with daylight saving time."""
    _check_dates(date)
    start = _datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M")
    minutes = _utc_offset(to_city, date) - _utc_offset(from_city, date)
    end = start + _timedelta(minutes=minutes)
    return {"from_city": from_city, "from_date": date, "from_time": f"{start:%H:%M}", "to_city": to_city, "to_date": f"{end:%Y-%m-%d}",
            "to_time": f"{end:%H:%M}", "difference_hours": minutes / 60}


def convert_number_base(value: str, from_base: int = 10, to_base: int = 2) -> BaseConversion:
    """Convert a whole number between bases 2 to 36, such as decimal, binary and hexadecimal (16)."""
    if not 2 <= from_base <= 36 or not 2 <= to_base <= 36 or len(value) > 100:
        raise ValueError("bases are 2 to 36")
    n = int(value, from_base)
    left, digits = abs(n), ""
    while left or not digits:
        left, d = divmod(left, to_base)
        digits = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"[d] + digits
    return {"value": value, "from_base": from_base, "result": ("-" if n < 0 else "") + digits, "to_base": to_base, "decimal_value": n}


def calculate_percentage(kind: Literal["percent_of", "what_percent", "percent_change", "increase_by", "decrease_by"], x: float, y: float) -> Percentage:
    """Calculate x% of y, x as a percent of y, the change from x to y in percent, or x increased or decreased by y%."""
    if (kind == "what_percent" and y == 0) or (kind == "percent_change" and x == 0):
        raise ValueError("cannot divide by zero")
    question, result, formula = {
        "percent_of": lambda: (f"{x:,.10g}% of {y:,.10g}", y * x / 100, f"{y:,.10g} × {x:,.10g} / 100"),
        "what_percent": lambda: (f"{x:,.10g} as a percent of {y:,.10g}", x / y * 100, f"{x:,.10g} / {y:,.10g} × 100"),
        "percent_change": lambda: (f"Change from {x:,.10g} to {y:,.10g}", (y - x) / abs(x) * 100, f"({y:,.10g} - {x:,.10g}) / {abs(x):,.10g} × 100"),
        "increase_by": lambda: (f"{x:,.10g} increased by {y:,.10g}%", x * (100 + y) / 100, f"{x:,.10g} × (100 + {y:,.10g}) / 100"),
        "decrease_by": lambda: (f"{x:,.10g} decreased by {y:,.10g}%", x * (100 - y) / 100, f"{x:,.10g} × (100 - {y:,.10g}) / 100"),
    }[kind]()
    return {"question": question, "result": round(result, 4), "is_percent": kind in ("what_percent", "percent_change"), "formula": formula}


def calculate_statistics(numbers: list[float]) -> Statistics:
    """Calculate the mean, median, mode, quartiles, range and standard deviations of numbers."""
    if not 1 <= len(numbers) <= 1000:
        raise ValueError("give 1 to 1000 numbers")
    xs = sorted(numbers)
    half, top = len(xs) // 2, max(map(xs.count, xs))
    low, high = (xs[:half], xs[-half:]) if half else (xs, xs)  # quartiles as medians of the lower and upper half
    return {"count": len(xs), "sum": round(sum(xs), 4), "mean": round(statistics.fmean(xs), 4), "median": statistics.median(xs),
            "modes": [x for x in sorted(set(xs)) if xs.count(x) == top] if top > 1 else [], "minimum": xs[0], "maximum": xs[-1],
            "range": round(xs[-1] - xs[0], 4), "first_quartile": statistics.median(low), "third_quartile": statistics.median(high),
            "population_sd": round(statistics.pstdev(xs), 4), "sample_sd": round(statistics.stdev(xs), 4) if len(xs) > 1 else None,
            "sorted_values": xs}


def calculate_weighted_average(values: list[float], weights: list[float]) -> WeightedAverage:
    """Calculate a weighted average, such as a course grade from scores and their weights or a GPA from grades and credits."""
    if not values or len(values) != len(weights) or min(weights) < 0 or not sum(weights):
        raise ValueError("give one positive weight per value")
    terms = " + ".join(f"{v:g} × {w:g}" for v, w in zip(values, weights))
    return {"average": round(sum(v * w for v, w in zip(values, weights)) / sum(weights), 4), "total_weight": round(sum(weights), 4),
            "formula": f"({terms}) / {sum(weights):g}"}


def calculate_factors(numbers: list[int]) -> NumberFacts:
    """Find prime factors and divisors of whole numbers, and their greatest common divisor and least common multiple."""
    if not 1 <= len(numbers) <= 10 or not all(1 <= n <= 1_000_000 for n in numbers):
        raise ValueError("give 1 to 10 whole numbers from 1 to 1,000,000")
    rows, gcd, lcm = [], 0, 1
    for n in numbers:
        left, p, found = n, 2, []
        while left > 1:
            p = p if p * p <= left else left
            k = len(list(_takewhile(lambda i: left % p**i == 0, range(1, 21))))
            if k:
                found.append(f"{p}^{k}" if k > 1 else str(p))
                left //= p**k
            p += 1
        small = [d for d in range(1, math.isqrt(n) + 1) if n % d == 0]
        divisors = sorted({*small, *(n // d for d in small)})
        rows.append({"number": n, "is_prime": len(divisors) == 2, "prime_factors": " × ".join(found) or "1", "divisors": divisors})
        gcd = math.gcd(gcd, n)
        lcm = lcm * n // math.gcd(lcm, n)
    return {"numbers": rows, "greatest_common_divisor": gcd, "least_common_multiple": lcm}


def calculate_combinations(n: int, r: int) -> Counting:
    """Count the ways to choose r of n things with order (permutations) and without order (combinations)."""
    if not 0 <= r <= n <= 100:
        raise ValueError("use 0 <= r <= n <= 100")
    return {"n": n, "r": r, "permutations": math.perm(n, r), "combinations": math.comb(n, r),
            "formulas": [f"{n}P{r} = {n}! / {n - r}!", f"{n}C{r} = {n}! / ({r}! × {n - r}!)"]}


_SHAPES = {  # shape -> (names of its sizes, what is calculated)
    "circle": ("radius", lambda r: (2 * math.pi * r, math.pi * r**2, None), ["perimeter = 2πr", "area = πr²"]),
    "rectangle": ("width, height", lambda a, b: (2 * (a + b), a * b, None), ["perimeter = 2(w + h)", "area = wh"]),
    "triangle": ("side, side, side", lambda a, b, c: (a + b + c, math.sqrt(max(0, (a + b + c) * (b + c - a) * (a + c - b) * (a + b - c))) / 4, None),
                 ["perimeter = a + b + c", "s = (a + b + c) / 2", "area = √(s(s - a)(s - b)(s - c))"]),
    "right_triangle": ("leg, leg", lambda a, b: (a + b + math.hypot(a, b), a * b / 2, None), ["hypotenuse = √(a² + b²)", "area = ab / 2"]),
    "trapezoid": ("base, base, height", lambda a, b, h: (None, (a + b) * h / 2, None), ["area = (a + b)h / 2"]),
    "box": ("width, depth, height", lambda a, b, c: (None, 2 * (a * b + b * c + a * c), a * b * c), ["surface area = 2(wd + dh + wh)", "volume = wdh"]),
    "sphere": ("radius", lambda r: (None, 4 * math.pi * r**2, 4 / 3 * math.pi * r**3), ["surface area = 4πr²", "volume = 4πr³ / 3"]),
    "cylinder": ("radius, height", lambda r, h: (None, 2 * math.pi * r * (r + h), math.pi * r**2 * h), ["surface area = 2πr(r + h)", "volume = πr²h"]),
    "cone": ("radius, height", lambda r, h: (None, math.pi * r * (r + math.hypot(r, h)), math.pi * r**2 * h / 3),
             ["surface area = πr(r + √(r² + h²))", "volume = πr²h / 3"]),
}


def calculate_geometry(shape: Literal["circle", "rectangle", "triangle", "right_triangle", "trapezoid", "box", "sphere", "cylinder", "cone"],
                       sizes: list[float]) -> Geometry:
    """Calculate perimeter, area and volume; sizes: circle [radius], triangle [3 sides], box [w, d, h], cylinder or cone [radius, height]."""
    names, f, formulas = _SHAPES[shape]
    if len(sizes) != len(names.split(", ")) or min(sizes) <= 0 or (shape == "triangle" and 2 * max(sizes) >= sum(sizes)):
        raise ValueError(f"{shape} needs positive sizes [{names}]" + (" that form a triangle" if shape == "triangle" else ""))
    perimeter, area, volume = (v if v is None else round(v, 4) for v in f(*sizes))
    return {"shape": shape, "perimeter": perimeter, "area": area, "volume": volume, "formulas": formulas}


def _add_months(d: _date, months: int) -> _date:
    y, m = divmod(d.year * 12 + d.month - 1 + months, 12)
    return _date(y, m + 1, min(d.day, _monthrange(y, m + 1)[1]))


def calculate_date(date: str = TODAY, days: int = 0, weeks: int = 0, months: int = 0, years: int = 0) -> DateInfo:
    """Find the date and weekday some days, weeks, months or years after a date (negative numbers: before)."""
    d = _add_months(_date.fromisoformat(date), months + 12 * years) + _timedelta(days=days, weeks=weeks)
    return {"date": str(d), "weekday": d.strftime("%A"), "days_from_today": (d - _date.fromisoformat(TODAY)).days, "iso_week": d.isocalendar()[1]}


def compare_dates(end: str, start: str = TODAY) -> DateDifference:
    """Count the days, weekdays and years-months-days from start (today) to end, for a D-day, an age or a deadline; only total_days is negative for a past end."""
    a, b = _date.fromisoformat(start), _date.fromisoformat(end)
    first, last = min(a, b), max(a, b)
    months = (last.year - first.year) * 12 + last.month - first.month
    months -= _add_months(first, months) > last
    total = (last - first).days
    rest = sum((first + _timedelta(i)).weekday() < 5 for i in range(1, total % 7 + 1))
    return {"start": start, "end": end, "total_days": (b - a).days, "years": months // 12, "months": months % 12,
            "days": (last - _add_months(first, months)).days, "weekdays": total // 7 * 5 + rest}


def _check_money(amount: int, rate: float, months: int) -> None:
    if amount < 0 or not 0 <= rate <= 100 or not 1 <= months <= 600:
        raise ValueError("use a positive amount, a yearly rate of 0 to 100% and 1 to 600 months")


def _sample(balances: list[float]) -> list[BalanceRow]:
    """About 12 evenly spaced months, with the last one."""
    step = math.ceil(len(balances) / 12)
    return [{"month": m, "balance": round(balances[m - 1])} for m in sorted({*range(step, len(balances) + 1, step), len(balances)})]


def calculate_loan(principal: int, annual_rate_percent: float, months: int) -> Loan:
    """Calculate equal monthly payments, total interest and the remaining balance of a loan."""
    _check_money(principal, annual_rate_percent, months)
    r = annual_rate_percent / 1200
    pay = principal * r / (1 - (1 + r) ** -months) if r else principal / months
    left, balances = float(principal), []
    for _ in range(months):
        left = max(0.0, left * (1 + r) - pay)
        balances.append(left)
    return {"principal": principal, "annual_rate_percent": annual_rate_percent, "months": months, "monthly_payment": round(pay),
            "total_payment": round(pay * months), "total_interest": round(pay * months) - principal, "balances": _sample(balances)}


def calculate_savings(monthly_deposit: int, annual_rate_percent: float, months: int, initial_deposit: int = 0) -> Savings:
    """Calculate the balance of savings with a deposit at the start of every month and monthly compound interest, before tax."""
    _check_money(monthly_deposit, annual_rate_percent, months)
    _check_money(initial_deposit, 0, 1)
    total, balances = float(initial_deposit), []
    for _ in range(months):
        total = (total + monthly_deposit) * (1 + annual_rate_percent / 1200)
        balances.append(total)
    paid = initial_deposit + monthly_deposit * months
    return {"total_deposits": paid, "interest": round(total) - paid, "final_balance": round(total), "balances": _sample(balances)}


def calculate_text_length(text: str) -> TextLength:
    """Count characters, words, sentences and paragraphs of a text, and estimate its reading time."""
    words = len(text.split())
    return {"characters": len(text), "characters_without_spaces": len(re.sub(r"\s", "", text)), "words": words,
            "sentences": len([s for s in re.split(r"[.!?。]+(?:\s|$)", text) if s.strip()]),
            "paragraphs": len([p for p in text.split("\n") if p.strip()]), "reading_minutes": round(words / 200, 1)}
