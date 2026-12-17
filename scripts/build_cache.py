"""Let Gemma answer the agent-written requests and keep its API plans and screens as the two caches.

  .venv/bin/python scripts/build_cache.py --n 10     try first: look at the plans and the time per request
  .venv/bin/python scripts/build_cache.py            all; stop any time with Ctrl+C, the next run continues
Writes runs/cache/plan.jsonl and runs/cache/ui.jsonl: {"id", "request", "text", "tokens"}.
The team's 51 requests and the scenarios are never used here: they are for the evaluation.
Plans that fail and screens cut off at the limit are not kept. Delete runs/cache after changing a prompt or the model.
"""
import argparse
import importlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from genui import plan  # noqa: E402
from genui.agent import Agent, Session  # noqa: E402


def requests():
    """(id, request) of the agent-written use cases, spread over the apps so that a partial run covers many apps"""
    by_file = [[c for c in json.loads(p.read_text(encoding="utf-8")) if not isinstance(c["id"], int) and "-" in c["id"] and not c["id"].startswith("S")]
               for p in sorted((plan.API_DIR / "usecases").glob("*.json"))]
    return [(cs[i]["id"], cs[i]["request"]) for i in range(max(map(len, by_file))) for cs in by_file if i < len(cs)]


def build(model, todo, folder):
    """Run each request, confirming writes; append what the model wrote."""
    folder.mkdir(parents=True, exist_ok=True)
    log = folder / "done.jsonl"
    done = {json.loads(x)["id"] for x in log.read_text(encoding="utf-8").splitlines()} if log.exists() else set()
    todo, t0 = [x for x in todo if x[0] not in done], time.time()
    for k, (cid, request) in enumerate(todo, 1):
        got = []

        def ask(stage, prompt, context):
            text = model(stage, prompt, context)
            got.append({"stage": stage, "text": text, "tokens": model.tokens, "info": model.last})
            return text
        agent, s = Agent(ask), Session()
        out = agent.turn(s, request)
        error = out["log"]["error"]
        while out["confirm"]:
            out = agent.confirm(s, True)
            error = error or out["log"]["error"]
        plans = [g for g in got if g["stage"] == "plan"]
        keep = ([("plan", plans[-1])] if plans and not error else []) + [("ui", g) for g in got if g["stage"] == "ui" and not g["info"]["hit_max"]]
        for stage, g in keep:
            with open(folder / f"{stage}.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps({"id": cid, "request": request, "text": g["text"], "tokens": g["tokens"]}, ensure_ascii=False) + "\n")
        with open(log, "a", encoding="utf-8") as f:  # last, so an interrupted request is done again
            f.write(json.dumps({"id": cid, "request": request, "apps": out["log"]["apps"], "error": error, "calls": [{**g["info"], "stage": g["stage"], "text": g["text"]} for g in got]}, ensure_ascii=False) + "\n")
        left = (time.time() - t0) / k * (len(todo) - k)
        print(f"{k}/{len(todo)} {'ok ' if not error else 'ERR'} {cid}: {request[:50]}  {sum(g['info']['total_ms'] for g in got) / 1000:.1f} s, {left / 60:.0f} min left" + (f"\n      {error}" if error else ""), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int)
    ap.add_argument("--model", default="genui.mlx_gemma:ours", help="drafts only save time here; the text is Gemma's own")
    a = ap.parse_args()
    module, _, attr = a.model.partition(":")
    model = getattr(importlib.import_module(module), attr)
    model.load()
    build(model, requests()[:a.n], ROOT / "runs" / "cache")
