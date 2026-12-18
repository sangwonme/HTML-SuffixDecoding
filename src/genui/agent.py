"""Request -> choose apps -> plan API calls -> run them -> write the screen as HTML.

The language model is any callable model(stage, prompt, context) -> text, stage in "apps" | "plan" | "ui".
A real model uses only the prompt; context is for the stub. Every turn runs inside one user's session store.
"""
from __future__ import annotations

import html
import json
import re
import time
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path

from . import plan
from .api import _core

TURNS_KEPT = 3
# small models cannot work out "this Saturday" themselves
DAYS = ", ".join(f"{d:%a} {d:%Y-%m-%d}" for d in (date.fromisoformat(_core.NOW[:10]) + timedelta(i) for i in range(14)))
RESULT_CHARS = 6000  # ponytail: results are cut by characters per call; summarize instead if screens miss data

APPS_PROMPT = """Choose the apps needed for the user's request. Answer with app names separated by commas, at most 4, or "none".

Apps:
{apps}
{history}
User: {request}
Apps:"""

PLAN_PROMPT = """Write all API calls needed to answer the user's request, one per line and nothing else. Example for a shop:
r1 = shop.search_items(query="milk", max_price=3000)
r2 = shop.list_reviews(item_id=r1[0].id)
Every line is one function call. A result that is a list needs an index: r1[0].id. A single object does not: r1.id. Call only the functions below, written exactly as they are listed.
Functions marked [WRITE] change something; the user confirms them before they run. Use them only if the user asked for that action.
Now: {now}. Dates: {days}. User: {user}, home {home}.

{apis}
{history}
User: {request}
{error}Calls:"""

UI_PROMPT = """Write one mobile screen that answers the user's request. Keep it short: a title, at most one short sentence, then the content.
Use only these tags: section h1 h2 p strong small ul li img form label input select option button.
No styles, scripts or links. class may be: big, good, bad, muted. Start with <section> and end with </section>, all on one line.
Show only the values from the data that answer the request: no ids, no tables, no fields the user did not ask for, at most 5 items.
A button does one next request; put the id it needs in it. Put inputs that belong to a button in the same form, with a name. For a web or app link use <button name="open" value="URL">.

Examples:
Answer: <section><h1>Tomorrow in Seoul</h1><p class="big">3° / -4°</p><p>Snow, 60% chance</p><button name="day" value="2026-12-18">Hourly forecast</button></section>
List: <section><h1>Korean restaurants</h1><ul><li><strong>Onggi</strong> <small>4.6 · 18,000 won</small><button name="restaurant_id" value="ct1">Book</button></li><li><strong>Hanok</strong> <small>4.3 · 22,000 won</small><button name="restaurant_id" value="ct4">Book</button></li></ul></section>
Waiting for confirmation (the system adds the final button): <section><h1>Send money</h1><p>To <strong>Jaeseung</strong></p><p class="big">15,000 won</p><form><label>Memo <input name="memo" value="dinner"></label><button name="edit" value="t1">Edit</button></form></section>
Done: <section><h1 class="good">Sent</h1><p>15,000 won to Jaeseung</p><button name="open" value="toss://history">See history</button></section>
Nothing found: <section><h1>No posts found</h1><p class="muted">Try another word.</p></section>
{app_examples}{confirm}
Write in {lang}.
User: {request}
Data:
{data}
Screen:"""

EXAMPLES_FILE = Path(__file__).resolve().parents[2] / "data" / "ui_examples.json"  # one teacher-written screen per app
APP_EXAMPLES = {a: e["html"] for a, e in json.loads(EXAMPLES_FILE.read_text(encoding="utf-8")).items()} if EXAMPLES_FILE.exists() else {}

CONFIRM_NOTE = ("The last item in the data is waiting for the user's confirmation and has NOT happened yet. Show what will happen "
                "and let the user edit it. Do not add a final send, pay or confirm button: the system shows it below your screen.")
DONE_NOTE = ("The user confirmed and this is already done: {summary}. Say that it is done and show its result. "
             "Do not ask whether to do it and do not show a form or button that would do it again.")

# ---------------------------------------------------------------- sanitizer: the model's HTML is untrusted
TAGS = set("section h1 h2 h3 p strong small ul ol li img table tr th td progress form label input select option textarea button br".split())
VOID = {"img", "input", "br"}
DROP = {"script", "style", "template", "iframe", "object", "svg", "math", "noscript", "title", "head"}
ATTRS = {"img": {"src", "alt"}, "input": {"type", "name", "value", "placeholder", "min", "max", "step", "checked"},
         "select": {"name"}, "option": {"value", "selected"}, "textarea": {"name", "placeholder"}, "button": {"name", "value"},
         "progress": {"value", "max"}}
INPUTS = set("text search number range date time month week radio checkbox tel email".split())  # no password, file or hidden
CLASSES = {"big", "good", "bad", "muted"}


class _Clean(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.open, self.skip = [], [], []

    def handle_starttag(self, tag, attrs):
        if self.skip or tag in DROP:
            if tag in DROP:
                self.skip.append(tag)
            return
        if tag not in TAGS:
            return
        a = {k: v or "" for k, v in attrs}
        keep = {k: v for k, v in a.items() if k in ATTRS.get(tag, ())}
        cls = " ".join(c for c in a.get("class", "").split() if c in CLASSES)
        if cls:
            keep["class"] = cls
        if tag == "input" and keep.get("type", "text") not in INPUTS:
            return
        if tag == "img" and not re.fullmatch(r"/img/[\w./%-]+", keep.get("src", "")):
            keep["src"] = "/img/placeholder"
        if tag == "button":
            keep["type"] = "button"
        self.out.append("<" + tag + "".join(f' {k}="{html.escape(v, quote=True)}"' for k, v in keep.items()) + ">")
        if tag not in VOID:
            self.open.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self.skip:
            if tag == self.skip[-1]:
                self.skip.pop()
            return
        if tag in self.open:
            while True:
                t = self.open.pop()
                self.out.append(f"</{t}>")
                if t == tag:
                    break

    def handle_data(self, data):
        if not self.skip:
            self.out.append(html.escape(data, quote=False))


def sanitize(text: str) -> str:
    """Keep the first <section> and only allowed tags and attributes; close what is left open."""
    start = re.search(r"<section\b", text, re.I)
    text = text[start.start():] if start else text
    end = re.search(r"</section\s*>", text, re.I)
    p = _Clean()
    p.feed(text[:end.end()] if end else text)
    p.close()
    body = "".join(p.out) + "".join(f"</{t}>" for t in reversed(p.open))
    return body if body.startswith("<section") else f"<section>{body}</section>"


def app_title(name: str) -> str:
    return plan.app(name).__doc__.split(":")[0].strip()


def message(title: str, text: str = "") -> str:
    """A fixed screen that needs no model."""
    return f"<section><h1>{html.escape(title)}</h1>{f'<p>{html.escape(text)}</p>' if text else ''}</section>"


# ---------------------------------------------------------------- session and turns
class Session:
    def __init__(self):
        self.store, self.history = {}, []   # API state; finished turns as prompt text
        self.request, self.run = "", None   # run is set while a write waits for confirmation


def _short(value, limit: int) -> str:
    text = json.dumps(value, ensure_ascii=False)
    return text if len(text) <= limit else text[:limit] + " ...(cut)"


class Agent:
    def __init__(self, model):
        self.model = model

    def _ask(self, stage: str, prompt: str, log: dict, emit, **context) -> str:
        """emit(event) tells the page what is happening; while the screen is written it gets the part that exists so far."""
        emit({"step": stage})
        shown = [0.0]

        def partial(text):
            if time.perf_counter() - shown[0] > 0.12:
                shown[0] = time.perf_counter()
                emit({"html": sanitize(re.sub(r"<[^>]*$", "", text))})
        if stage == "ui":
            context["partial"] = partial
        t = time.perf_counter()
        out = self.model(stage, prompt, context)
        log["ms"][stage] = round(log["ms"].get(stage, 0) + (time.perf_counter() - t) * 1000, 1)
        log["model_calls"].append({"stage": stage, "prompt_chars": len(prompt), "output": out, "timing": getattr(self.model, "last", None)})
        return out

    def turn(self, s: Session, request: str, emit=lambda event: None) -> dict:
        """Answer a typed request or a tap on the last screen."""
        log = {"request": request, "ms": {}, "model_calls": [], "apps": [], "plan": "", "error": None}
        if s.run:  # the user did something else instead of confirming: the write is dropped, what was shown is remembered
            s.history.append(self._past(s) + f"\nNot confirmed, so not done: {s.run.calls[s.run.pos]['line']}")
        s.request, s.run = request, None
        history = "\n".join(["", "Earlier in this conversation:", *s.history[-TURNS_KEPT:]]) if s.history else ""
        old = _core.use(s.store)
        try:
            names = plan.app_names()
            listing = "\n".join(f"{n}: {plan.app(n).__doc__.strip().splitlines()[0]}" for n in names)
            answer = self._ask("apps", APPS_PROMPT.format(apps=listing, history=history, request=request), log, emit, request=request)
            line = next((x for x in answer.replace("Apps:", "").splitlines() if x.strip()), "")  # the rest may be an explanation
            log["apps"] = [a for a in dict.fromkeys(re.findall(r"[a-z0-9_]+", line.lower())) if a in names][:4]
            if not log["apps"]:
                return self._screen(s, log, message("어떤 앱을 쓸지 모르겠어요", "\"무신사에서 검은색 후드티 보여줘\"처럼 앱 이름을 넣어 다시 말해 주세요."))
            emit({"step": "apps", "done": [app_title(a) for a in log["apps"]], "ms": log["ms"]["apps"]})
            error = ""
            for attempt in (1, 2):  # one chance to fix a wrong plan
                log["plan"] = self._ask("plan", PLAN_PROMPT.format(
                    now=_core.NOW.replace("T", " "), days=DAYS, user=_core.USER["name"], home=_core.USER["home"], history=history, request=request,
                    apis="\n\n".join(plan.describe(a) for a in log["apps"]), error=error), log, emit, request=request, attempt=attempt)
                try:
                    t = time.perf_counter()
                    run = plan.Run(log["plan"])
                    run.run()
                    log["ms"]["api"] = round((time.perf_counter() - t) * 1000, 1)
                    log["error"] = None
                    break
                except plan.PlanError as e:
                    log["error"] = str(e)
                    error = f"Your last calls failed:\n{log['plan']}\nError: {e}\nWrite corrected calls.\n"
            else:
                return self._screen(s, log, message("요청을 처리하지 못했어요", "조금 다르게 말해 주세요."))
            emit({"step": "plan", "done": [c["line"] for c in run.calls], "ms": log["ms"]["plan"]})
            return self._show(s, run, log, emit)
        finally:
            _core.use(old)

    def confirm(self, s: Session, yes: bool, emit=lambda event: None) -> dict:
        """Answer to the confirmation sheet. Only this method executes writes."""
        log = {"request": "(confirm)" if yes else "(cancel)", "ms": {}, "model_calls": [], "apps": [], "plan": "", "error": None}
        run = s.run
        if run is None or run.pending is None:
            return self._screen(s, log, message("확인할 작업이 없어요"))
        log["write"] = {k: run.pending[k] for k in ("app", "function", "arguments")}
        summary = run.pending["preview"]["summary"]
        if not yes:
            s.run = None
            s.history.append(f"User: {s.request}\nThe user declined {run.pending['app']}.{run.pending['function']}; nothing changed.")
            return self._screen(s, log, message("취소했어요", "아무것도 바뀌지 않았어요."))
        old = _core.use(s.store)
        try:
            run.confirm()
            return self._show(s, run, log, emit, DONE_NOTE.format(summary=summary))
        except plan.PlanError as e:
            log["error"], s.run = str(e), None
            done = run.results[-1]["result"] if run.results else None  # the confirmed write itself may have succeeded
            return self._screen(s, log, message("여기까지만 처리했어요", done["summary"] if isinstance(done, dict) and "summary" in done else "다시 시도해 주세요."))
        finally:
            _core.use(old)

    def _show(self, s: Session, run: plan.Run, log: dict, emit, note="") -> dict:
        data = [{"call": r["call"], "result": r["result"]} for r in run.results]
        if run.empty:
            data.append({"call": run.empty, "result": "not run: an earlier result was empty, so tell the user nothing was found"})
        if run.refused:
            data.append({**run.refused, "note": "this was NOT done; tell the user why and offer what the data allows"})
        if run.pending:
            p = run.pending
            data.append({"waiting_for_confirmation": f"{p['app']}.{p['function']}", "arguments": p["arguments"], "summary": p["preview"]["summary"]})
        text = "\n".join(_short(d, RESULT_CHARS) for d in data)
        page = self._ask("ui", UI_PROMPT.format(request=s.request, data=text, confirm=CONFIRM_NOTE if run.pending else note,
                                                lang="Korean" if re.search("[가-힣]", s.request) else "English",
                                                app_examples="".join(f"Example for {a}: {APP_EXAMPLES[a]}\n" for a in dict.fromkeys(c["app"] for c in run.calls) if a in APP_EXAMPLES)), log, emit,
                         request=s.request, data=data)
        s.run = run
        if not run.pending:
            s.history.append(self._past(s))
            s.run = None
        sheet = run.pending and {"app": run.pending["app"], "app_title": app_title(run.pending["app"]),
                                 "function": run.pending["function"], "summary": run.pending["preview"]["summary"],
                                 "handoff": run.pending["preview"]["handoff"]}
        log["results"] = data
        return self._screen(s, log, sanitize(page), sheet)

    @staticmethod
    def _past(s: Session) -> str:
        return f"User: {s.request}\n" + "\n".join(f"{r['call']}  -> {_short(r['result'], 500)}" for r in s.run.results)

    @staticmethod
    def _screen(s: Session, log: dict, page: str, sheet=None) -> dict:
        log["ms"]["total"] = round(sum(log["ms"].values()), 1)
        return {"html": page, "confirm": sheet or None, "log": log}
