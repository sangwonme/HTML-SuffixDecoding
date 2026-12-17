"""Stand-in for Gemma while the UI and the executor are developed: looks up the closest written use case.

It only proves that the pieces are connected. Never report its accuracy or speed as a result.
"""
from __future__ import annotations

import json
import re
from html import escape
from pathlib import Path

CASES = []  # (request text, plan lines, taps that can follow, use case, follow-up or None)
for _p in sorted((Path(__file__).parent / "api" / "usecases").glob("*.json")):
    for _c in json.loads(_p.read_text(encoding="utf-8")):
        _next = [t for t in _c.get("followups", []) if "setup" not in t]  # setup = something this demo session has not done
        CASES.append((_c["request"], _c["plan"], _next, _c, None))
        CASES += [(f"{t['tap']} ({_c['request']})", t["plan"], [], _c, t) for t in _c.get("followups", [])]
TITLE = ("name", "title", "item_name", "headline", "restaurant_name", "product_name", "movie_title", "subject", "question", "summary", "text")


def _grams(text: str) -> set:
    t = re.sub(r"\s+", " ", text.lower())
    return {t[i:i + 2] for i in range(len(t) - 1)}


def closest(request: str):
    """Best use case by shared letter pairs, or None if nothing is similar."""
    exact = [c for c in CASES if c[0] == request]
    if exact:
        return exact[0]
    g = _grams(request)
    score, best = max(((2 * len(g & _grams(c[0])) / max(1, len(g) + len(_grams(c[0]))), i) for i, c in enumerate(CASES)))
    return CASES[best] if score > 0.35 else None


def _value(v) -> str:
    if isinstance(v, bool):
        return "예" if v else "아니오"
    if isinstance(v, int) and abs(v) >= 10000:
        return f"{v:,}"
    if isinstance(v, list):
        return ", ".join(_value(x) for x in v[:6])
    if isinstance(v, dict):
        return " · ".join(_value(x) for x in list(v.values())[:4])
    return "" if v is None else str(v)


def _card(row: dict, tag: str) -> str:
    title = next((k for k in TITLE if row.get(k)), None)
    image = next((v for k, v in row.items() if isinstance(v, str) and v.startswith("/img/")), None)
    facts = [f"<small>{escape(k.replace('_', ' '))}</small> {escape(_value(v))}" for k, v in row.items()
             if k not in (title, "id", "lat", "lng", "handoff") and not k.endswith("_id") and "/img/" not in str(v) and v not in (None, [], "")]
    return (f"<{tag}>" + (f'<img src="{escape(image)}" alt="">' if image else "")
            + (f"<h3>{escape(_value(row[title]))}</h3>" if title else "") + f"<p>{'<br>'.join(facts[:6])}</p></{tag}>")


def stub(stage: str, prompt: str, context: dict) -> str:
    case = closest(context["request"])
    if stage == "apps":
        return ", ".join(dict.fromkeys(re.findall(r"= ([a-z0-9_]+)\.", "\n".join(case[1])))) if case else "none"
    if stage == "plan":
        return "\n".join(case[1])
    request = context["request"].split(" (")[0]
    parts = [f"<section><h1>{escape(request)}</h1>"]
    for item in context["data"][:-3:-1]:  # newest result first
        if "waiting_for_confirmation" in item:
            parts.append(f"<h2>{escape(item['summary'])}</h2>")
            continue
        result = item["result"]
        rows = result if isinstance(result, list) else [result]
        if not rows or isinstance(result, str):
            parts.append("<p class=\"muted\">찾은 결과가 없어요.</p>")
        elif isinstance(result, list):
            parts.append("<ul>" + "".join(_card(r, "li") for r in rows[:6]) + "</ul>")
        else:
            parts.append(_card(result, "p").replace("<p><h3>", "<h3>").replace("</p></p>", "</p>"))
    # offer only taps that fit what is confirmed so far: "cancel it" after the booking, "another time" before it
    waiting = any("waiting_for_confirmation" in d for d in context["data"])
    done = sum(isinstance(d.get("result"), dict) and "handoff" in d["result"] for d in context["data"])
    taps = [t["tap"] for t in case[2] if (t.get("after_writes") == done if waiting else "after_writes" not in t)]
    parts += [f'<button name="request" value="{escape(t)} ({escape(case[0])})">{escape(t)}</button>' for t in taps[:4]]
    text = "".join(parts) + "</section>"
    for i in range(0, len(text) if "partial" in context else 0, 40):
        context["partial"](text[:i])
    return text
