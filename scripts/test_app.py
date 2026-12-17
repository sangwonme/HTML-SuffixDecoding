"""Checks for the executor, confirmation, sanitizer and server. Usage: python3 scripts/test_app.py"""
import copy
import json
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import check_api  # noqa: E402
import eval_plans  # noqa: E402
import serve_app  # noqa: E402
from genui import plan  # noqa: E402
from genui.agent import Agent, Session, sanitize  # noqa: E402
from genui.stub_model import CASES, stub  # noqa: E402


def is_write(line):
    call = plan.parse(line)[0]
    return getattr(call["f"], "is_write", False)


def test_every_use_case():
    """All written plans run through the agent; each write happens only after its own confirmation, exactly as previewed."""
    total, real_preview = 0, plan.Run._preview

    def checked_preview(self, c, kw):
        before = copy.deepcopy(plan._core.current())
        out = real_preview(self, c, kw)
        assert plan._core.current() == before, f"preview changed the session: {c['line']}"
        return out

    plan.Run._preview = checked_preview
    try:
        for request, lines, _, case, followup in CASES:
            apps = ", ".join(sorted({x.split("= ")[1].split(".")[0] for x in lines}))
            answers = {"apps": apps, "plan": "\n".join(lines)}
            agent, s = Agent(lambda stage, prompt, context: answers.get(stage) or stub(stage, prompt, context)), Session()
            check_api.prepare(case, followup)
            s.store = copy.deepcopy(plan._core.current())
            out, confirmed = agent.turn(s, request), 0
            while True:
                assert out["log"]["error"] is None, (request, out["log"]["error"])
                assert sum(is_write(r["call"]) for r in out["log"]["results"] if "call" in r) == confirmed, f"unconfirmed write: {request}"
                assert out["html"].startswith("<section>") and out["html"].endswith("</section>")
                if not out["confirm"]:
                    break
                run, n, preview = s.run, len(s.run.results), s.run.pending["preview"]
                out = agent.confirm(s, True)
                confirmed += 1
                assert run.results[n]["result"] == preview, f"{request}: previewed {preview}, did {run.results[n]['result']}"
            assert confirmed == sum(map(is_write, lines)), request
            total += confirmed
    finally:
        plan.Run._preview = real_preview
    print(f"ok  {len(CASES)} plans end to end, {total} writes, each after its confirmation")


def test_confirm_and_cancel():
    agent, s = Agent(stub), Session()
    out = agent.turn(s, "온기식당 이번 토요일 저녁 6시에 4명 예약해줘")
    assert out["confirm"]["function"] == "reserve_table"
    assert "온기식당" not in json.dumps(s.store.get("catchtable.reservations", []), ensure_ascii=False)
    assert agent.confirm(s, False)["confirm"] is None and s.run is None
    assert "온기식당" not in json.dumps(s.store.get("catchtable.reservations", []), ensure_ascii=False), "a canceled write happened"
    agent.confirm(s, True)  # nothing is waiting any more
    assert "온기식당" not in json.dumps(s.store.get("catchtable.reservations", []), ensure_ascii=False)
    agent.turn(s, "온기식당 이번 토요일 저녁 6시에 4명 예약해줘")
    agent.confirm(s, True)
    agent.confirm(s, True)  # double tap
    assert json.dumps(s.store["catchtable.reservations"], ensure_ascii=False).count("온기식당") == 1
    agent.turn(s, "온기식당 이번 토요일 저녁 6시에 4명 예약해줘")
    agent.turn(s, "What's the weather this weekend?")  # moving on drops the waiting write
    assert "Not confirmed, so not done: r3 = catchtable.reserve_table" in s.history[-2] and "time_slots" in s.history[-2], "the model must know what was on screen"
    agent.confirm(s, True)
    assert json.dumps(s.store["catchtable.reservations"], ensure_ascii=False).count("온기식당") == 1
    s = Session()
    agent.turn(s, "온기식당 이번 토요일 저녁 6시에 4명 예약해줘")
    agent.confirm(s, True)
    out = agent.turn(s, "Change to 2 people at 19:00 (온기식당 이번 토요일 저녁 6시에 4명 예약해줘)")
    assert out["confirm"]["function"] == "update_reservation", "a follow-up must continue, not book again"
    agent.confirm(s, True)
    mine = [r for r in s.store["catchtable.reservations"] if "온기식당" in json.dumps(r, ensure_ascii=False)]
    assert len(mine) == 1 and "19:00" in json.dumps(mine), mine
    print("ok  confirm, cancel, double tap, moving on, follow-up")


def test_bad_plans():
    for text in ("__import__('os').system('true')", "r1 = catchtable.__class__()", "r1 = os.system(x=1)", "r1 = catchtable._all()",
                 "r1 = catchtable.search_restaurants(max_price='a')", "r1 = catchtable.search_restaurants(**{})", "r1 = catchtable.nope()",
                 "r1 = catchtable.reserve_table(restaurant_id='ct1')", "r1 = catchtable.search_restaurants(query=[x for x in 'a'])",
                 "r1 = catchtable.search_restaurants(query=(1).__class__)", "r1 = catchtable.search_restaurants(query='a' * 999999999)",
                 "r1 = catchtable.search_restaurants(); r2 = catchtable.list_waiting()", "import os", "", "r1 = catchtable.search_restaurants(query=r9)",
                 "r1 = catchtable.search_restaurants()\nr2 = catchtable.get_restaurant(restaurant_id=r1.id)",
                 "r1 = catchtable.get_restaurant(restaurant_id='zz')"):
        try:
            plan.Run(text).run()
        except plan.PlanError:
            continue
        raise AssertionError(f"accepted: {text}")
    run = plan.Run("r1 = catchtable.search_restaurants(query='없는식당')\nr2 = catchtable.get_restaurant(restaurant_id=r1[0].id)")
    assert run.run() is None and run.empty, "an empty list is an answer, not an error"
    answers = iter(["r1 = catchtable.nope()", "r1 = catchtable.list_waiting()"])
    prompts = []
    out = Agent(lambda stage, p, c: prompts.append(p) or ("catchtable" if stage == "apps" else next(answers) if stage == "plan" else "<section></section>")).turn(Session(), "x")
    assert out["log"]["error"] is None and "has no function nope" in prompts[2], "the second try must see the error"
    out = Agent(lambda stage, p, c: "catchtable" if stage == "apps" else "nonsense").turn(Session(), "x")
    assert out["log"]["error"] and "처리하지 못했어요" in out["html"]
    full = "r1 = catchtable.list_time_slots(restaurant_id='ct1', people=4)\nr2 = catchtable.reserve_table(restaurant_id='ct1', date='2026-12-19', time='03:00', people=4)"
    seen, events = [], []
    out = Agent(lambda stage, p, c: seen.append((stage, p)) or ("catchtable" if stage == "apps" else full if stage == "plan" else "<section><p>x</p></section>")).turn(Session(), "x", events.append)
    assert [x for x, _ in seen] == ["apps", "plan", "ui"] and "NOT done" in seen[2][1] and not out["confirm"], "no table: explain, do not retry"
    assert [e["step"] for e in events if "step" in e] == ["apps", "apps", "plan", "plan", "ui"]
    seen.clear()
    agent, s = Agent(lambda stage, p, c: seen.append(p) or ("catchtable" if stage == "apps" else full.replace("03:00", "18:00") if stage == "plan" else "<section><p>x</p></section>")), Session()
    assert agent.turn(s, "x")["confirm"] and "NOT happened yet" in seen[-1] and "already done" not in seen[-1]
    agent.confirm(s, True)
    assert "already done: " in seen[-1] and "NOT happened yet" not in seen[-1], "after the confirmation the screen must not ask again"
    print("ok  bad plans are refused, retried once, then explained")


def test_sanitizer():
    bad = ('<section onclick="x()"><script>alert(1)</script><img src=x onerror=alert(1)><img src="https://evil.example/a.png"><a href="javascript:x">hi</a>'
           '<iframe src="/"></iframe><svg><script>1</script></svg><button onclick="x()" formaction="//evil" name="id" value="&quot;><script>2</script>">Go</button>'
           '<input type="password" name="pw"><input type="hidden" name="h"><style>*{display:none}</style><p style="position:fixed" class="big evil">A &lt;b&gt; & B<ul><li>open</section><script>3</script>')
    out = sanitize("```html\n" + bad + "```")
    low = out.lower().replace("&lt;script&gt;", "")
    for word in ("<script", "onerror", "onclick", "evil", "javascript:", "<iframe", "<svg", "<style", "style=", "password", "hidden", "formaction", "<a"):
        assert word not in low, (word, out)
    assert 'class="big"' in out and "A &lt;b&gt; &amp; B" in out and out.endswith("</li></ul></p></section>"), out
    assert sanitize("hello") == "<section>hello</section>" and sanitize("<script>x") == "<section></section>"
    print("ok  sanitizer")


def test_server():
    with tempfile.TemporaryDirectory() as tmp:
        serve_app.LOGS = Path(tmp)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), serve_app.make_handler(Agent(stub), {"model": "stub", "condition": "t"}))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_port}"

        def call(path, body=None, kind="application/json"):
            data = None if body is None else body if isinstance(body, bytes) else json.dumps(body).encode()
            try:
                with urllib.request.urlopen(urllib.request.Request(base + path, data, {"Content-Type": kind})) as r:
                    text = r.read().decode()
                    return r.status, text.strip().split("\n")[-1] if path.startswith("/api") else text, r.headers
            except urllib.error.HTTPError as e:
                return e.code, "", e.headers

        for path in ("/", "/app.js", "/style.css", "/img/a/b.jpg"):
            assert call(path)[0] == 200, path
        assert "default-src 'self'" in call("/")[2]["Content-Security-Policy"]
        for path in ("/../README.md", "/%2e%2e/README.md", "/app.py"):
            assert call(path)[0] == 404, path
        ok = {"session": "session-a", "text": "Send Jaeseung 15,000 won for dinner"}
        for body, kind in ((b"{", "application/json"), ({"session": "../../x", "text": "a"}, "application/json"), ({"session": "session-a"}, "application/json"),
                           (ok, "text/plain"), (b"[]", "application/json"), (b"x" * 30000, "application/json")):
            assert call("/api/turn", body, kind)[0] == 400, (body[:20] if isinstance(body, bytes) else body, kind)
        assert json.loads(call("/api/turn", ok)[1])["confirm"]["handoff"] == "toss"
        b = json.loads(call("/api/confirm", {"session": "session-b", "yes": True})[1])
        assert "확인할 작업이 없어요" in b["html"], "another participant confirmed this payment"
        assert json.loads(call("/api/confirm", {"session": "session-a", "yes": "true"})[1])["confirm"] is None  # only a real true counts
        tap = {"session": "session-a", "tap": {"label": "Book", "name": "restaurant_id", "value": "ct1", "near": "온기식당", "values": {"people": "2"}}}
        assert call("/api/turn", tap)[0] == 200
        logs = [json.loads(x) for f in Path(tmp).glob("*session-a.jsonl") for x in f.read_text(encoding="utf-8").splitlines()]
        assert logs[-1]["request"] == 'Tapped "Book" on "온기식당" with restaurant_id=ct1, people=2' and logs[0]["ms"]["total"] >= 0
        srv.shutdown()
    print("ok  server, sessions, logs")


def test_scoring():
    """The evaluation must not praise wrong plans."""
    case = next(c for _, _, _, c, f in CASES if c["id"] == 31 and not f)  # send Jaeseung 15,000 won
    good = "\n".join(case["plan"])

    def score(text, apps="toss"):
        return eval_plans.evaluate(case, lambda stage, p, c: apps if stage == "apps" else text, False, False)
    assert score(good)["match"] and score(good.replace('"dinner"', '"Dinner!"'))["match"], "free wording is fine"
    assert eval_plans.same_write(("coupang.add_cart_item", {"product_id": "a", "quantity": 1}), ("coupang.add_cart_item", {"product_id": "a"})), "a default spelled out"
    assert not eval_plans.same_write(("coupang.add_cart_item", {"product_id": "a", "quantity": 2}), ("coupang.add_cart_item", {"product_id": "a"}))
    for bad in (good.replace("15000", "51000"), good.replace("Jaeseung", "Jiho"), good.rsplit("\n", 1)[0], good + "\n" + good.splitlines()[-1].replace("r3", "r4"), "nonsense"):
        assert not score(bad)["match"], bad
    assert not score(good, "none")["runs"], "nothing ran"
    r = score(good, "gmail")
    assert not r["apps_ok"] and r["runs"], r
    read = next(c for _, _, _, c, f in CASES if c["id"] == 1 and not f)
    assert not eval_plans.evaluate(read, lambda stage, p, c: "nalssi" if stage == "apps" else "r1 = nalssi.search_locations()", False, False)["match"]
    print("ok  scoring rejects wrong amount, person, missing, extra and unrelated calls")


if __name__ == "__main__":
    test_scoring()
    test_sanitizer()
    test_bad_plans()
    test_confirm_and_cancel()
    test_server()
    test_every_use_case()
