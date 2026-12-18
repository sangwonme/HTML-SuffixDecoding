"""Let Gemma answer the agent-written requests and keep its API plans and screens as the two caches.

  .venv/Scripts/python.exe -I scripts/build_cache.py --model genui.gemma_model:ours --n 10   try first
  .venv/Scripts/python.exe -I scripts/build_cache.py --model genui.gemma_model:ours          all; Ctrl+C any time, the next run continues
Requests: the agent-written use cases, each followed by its follow-up taps (each tap from the state after the use case),
then data/cache/extra_requests.json. Writes runs/cache/plan.jsonl and runs/cache/ui.jsonl: {"id", "request", "text", "tokens"}; done.jsonl (log), prompts.jsonl (every call).
The team's 51 requests and the scenarios are never used here: they are for the evaluation.
Plans that fail and screens cut off at the limit are not kept. Delete runs/cache after changing a prompt or the model.
"""
import argparse
import copy
import importlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from genui import plan  # noqa: E402
from genui.agent import Agent, Session  # noqa: E402

EXTRA = ROOT / "data" / "cache" / "extra_requests.json"
RELOAD = 20  # use cases between cache reloads, so later requests get drafts from earlier ones


def requests():
    """(id, request, taps): the agent-written use cases spread over the apps so that a partial run covers many apps, then the extra requests"""
    by_file = [[c for c in json.loads(p.read_text(encoding="utf-8")) if not isinstance(c["id"], int) and "-" in c["id"] and not c["id"].startswith("S")]
               for p in sorted((plan.API_DIR / "usecases").glob("*.json"))]
    cases = [cs[i] for i in range(max(map(len, by_file))) for cs in by_file if i < len(cs)]
    extra = json.loads(EXTRA.read_text(encoding="utf-8")) if EXTRA.exists() else []
    return [(c["id"], c["request"], [f["tap"] for f in c.get("followups", [])]) for c in cases] + [(c["id"], c["request"], []) for c in extra]


def answer(model, s, request):
    """One turn with every write confirmed: (what the model wrote, error, apps)."""
    got = []

    def ask(stage, prompt, context):
        text = model(stage, prompt, context)
        got.append({"stage": stage, "prompt": prompt, "text": text, "tokens": model.tokens, "info": model.last})
        return text
    agent = Agent(ask)
    out = agent.turn(s, request)
    error, apps = out["log"]["error"], out["log"]["apps"]
    while out["confirm"]:
        out = agent.confirm(s, True)
        error = error or out["log"]["error"]
    return got, error, apps


def keep(folder, tid, request, got, error):
    plans = [g for g in got if g["stage"] == "plan"]
    for stage, g in ([("plan", plans[-1])] if plans and not error else []) + [("ui", g) for g in got if g["stage"] == "ui" and not g["info"]["hit_max"]]:
        with open(folder / f"{stage}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"id": tid, "request": request, "text": g["text"], "tokens": g["tokens"]}, ensure_ascii=False) + "\n")


def build(model, todo, folder):
    folder.mkdir(parents=True, exist_ok=True)
    log = folder / "done.jsonl"
    done = {json.loads(x)["id"] for x in log.read_text(encoding="utf-8").splitlines()} if log.exists() else set()
    todo, t0 = [x for x in todo if x[0] not in done], time.time()
    for k, (cid, request, taps) in enumerate(todo, 1):
        s, turns = Session(), []
        for tid, text in [(cid, request)] + [(f"{cid}/{j}", tap) for j, tap in enumerate(taps, 1)]:
            got, error, apps = answer(model, s if tid == cid else copy.deepcopy(after), text)
            if tid == cid:
                after = copy.deepcopy(s)
            keep(folder, tid, text, got, error)
            turns.append({"id": tid, "request": text, "apps": apps, "error": error, "calls": [{**g["info"], "stage": g["stage"], "text": g["text"]} for g in got]})
            with open(folder / "prompts.jsonl", "a", encoding="utf-8") as f:  # for replaying drafts on the CPU; not in git
                f.writelines(json.dumps({"id": tid, "stage": g["stage"], "prompt": g["prompt"], "tokens": g["tokens"]}, ensure_ascii=False) + "\n" for g in got)
        with open(log, "a", encoding="utf-8") as f:  # last, so an interrupted use case is done again
            f.write(json.dumps({"id": cid, "turns": turns}, ensure_ascii=False) + "\n")
        sec = sum(c["total_ms"] for t in turns for c in t["calls"]) / 1000
        left = (time.time() - t0) / k * (len(todo) - k)
        print(f"{k}/{len(todo)} {cid}: {len(turns)} turns, {sum(not t['error'] for t in turns)} ok, {sec:.1f} s model, {left / 60:.0f} min left", flush=True)
        if k % RELOAD == 0:
            getattr(model.load(), "reload_caches", lambda: None)()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, help="first n use cases (with their taps)")
    ap.add_argument("--model", default="genui.mlx_gemma:ours", help="drafts only save time here; the text is Gemma's own")
    a = ap.parse_args()
    module, _, attr = a.model.partition(":")
    model = getattr(importlib.import_module(module), attr)
    model.load()
    build(model, requests()[:a.n], ROOT / "runs" / "cache")
