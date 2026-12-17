"""Does the model choose the right apps and write the right API calls?  Runs use cases through the agent.

  .venv/Scripts/python.exe -I scripts/eval_plans.py --set dev --n 60     tune prompts on these
  .venv/Scripts/python.exe -I scripts/eval_plans.py                      the team's 51; do not tune on them
  --gold-apps   give the right apps, to see planning errors alone
  --ui          also write the screens (slower); they are saved, not scored
  --model genui.stub_model:stub   checks this script only; the stub looks the answers up

Writes are confirmed automatically. Scores compare with the written plan, which is one right answer, not the only one,
so read the "check" cases by hand before reporting a number. Output: runs/plans/<name>.jsonl (the raw plans can build the plan cache).
"""
import argparse
import importlib
import inspect
import json
import sys
from datetime import datetime
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from genui import plan  # noqa: E402
from genui.agent import Agent, Session  # noqa: E402

# wording the model may choose freely: must be present, need not be equal
FREE_TEXT = set("text title memo note notes delivery_note message body subject description caption bio question options label name reason request".split())


def run_gold(lines):
    """Results and writes of the written plan in a fresh session."""
    old = plan._core.use({})
    try:
        run, writes = plan.Run("\n".join(lines)), []
        p = run.run()
        while p:
            writes.append((f"{p['app']}.{p['function']}", p["arguments"]))
            p = run.confirm()
        return [r["result"] for r in run.results], writes
    finally:
        plan._core.use(old)


def same_write(a, b):
    """Same function and arguments; an argument left out counts as its default."""
    if a[0] != b[0]:
        return False
    app, fn = a[0].split(".")
    defaults = {k: p.default for k, p in inspect.signature(plan.functions(plan.app(app))[fn]).parameters.items() if p.default is not p.empty}
    a, b = (a[0], {**defaults, **a[1]}), (b[0], {**defaults, **b[1]})
    return all(a[1].get(k) == b[1].get(k) or (k in FREE_TEXT and a[1].get(k) and b[1].get(k)) for k in {**a[1], **b[1]})


def evaluate(case, model, gold_apps, ui):
    need = {c["app"] for c in plan.parse("\n".join(case["plan"]))}

    def ask(stage, prompt, context):
        ask.last = None
        if stage == "apps" and gold_apps:
            return ", ".join(sorted(need))
        if stage == "ui" and not ui:
            return "<section></section>"
        out = model(stage, prompt, context)
        ask.last = getattr(model, "last", None)
        return out

    agent, s = Agent(ask), Session()
    out = agent.turn(s, case["request"])
    first, writes, results, screens, error = out["log"], [], [], [out["html"]], out["log"]["error"]
    while True:
        if "results" in out["log"]:
            results = [r["result"] for r in out["log"]["results"] if "call" in r]
        if not out["confirm"]:
            break
        writes.append((f"{s.run.pending['app']}.{s.run.pending['function']}", s.run.pending["arguments"]))
        out = agent.confirm(s, True)
        screens.append(out["html"]); error = error or out["log"]["error"]
    gold_results, gold_writes = run_gold(case["plan"])
    left = list(gold_writes)
    for w in writes:
        m = next((g for g in left if same_write(w, g)), None)
        left = [g for g in left if g is not m] if m else left + [("extra.extra", {})]
    calls = first["model_calls"]
    if not any(c["stage"] == "plan" for c in calls):
        error = "no app chosen"
    return {"id": case["id"], "request": case["request"], "gold_apps": sorted(need), "apps": first["apps"], "gold_plan": case["plan"], "plan": first["plan"],
            "apps_ok": need <= set(first["apps"]), "runs_first_try": error is None and sum(c["stage"] == "plan" for c in calls) == 1, "runs": error is None,
            "writes_ok": error is None and not left,
            # a read request is answered if the written plan's last result was also fetched
            "match": error is None and not left and (bool(gold_writes) or gold_results[-1] in results),
            "error": error, "writes": writes, "gold_writes": gold_writes, "model_calls": calls, "html": screens if ui else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="genui.gemma_model:gemma")
    ap.add_argument("--set", default="core", choices=["core", "dev"], help="core: the team's 51; dev: the agent-written ones")
    ap.add_argument("--n", type=int)
    ap.add_argument("--gold-apps", action="store_true")
    ap.add_argument("--ui", action="store_true")
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows console
    cases = [c for p in sorted((plan.API_DIR / "usecases").glob("*.json")) for c in json.loads(p.read_text(encoding="utf-8"))]
    cases = sorted((c for c in cases if isinstance(c["id"], int)), key=lambda c: c["id"]) if a.set == "core" else [c for c in cases if not isinstance(c["id"], int)]
    if a.n and a.n < len(cases):  # spread over the apps
        cases = [cases[i * len(cases) // a.n] for i in range(a.n)]
    module, _, attr = a.model.partition(":")
    model = getattr(importlib.import_module(module), attr)
    getattr(model, "load", lambda: None)()
    out = ROOT / "runs" / "plans" / f"{attr}_{a.set}{'_goldapps' if a.gold_apps else ''}{a.tag}_{datetime.now():%m%d-%H%M%S}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    with out.open("w", encoding="utf-8") as f:
        for c in cases:
            r = evaluate(c, model, a.gold_apps, a.ui)
            rows.append(r)
            f.write(json.dumps({"model": a.model, **r}, ensure_ascii=False) + "\n"); f.flush()
            print(f"{'ok   ' if r['match'] else 'check'} #{r['id']} {r['request'][:60]}" + ("" if r["match"] else f"\n        apps {r['apps']}  error {r['error']}\n        wrote {r['plan']!r}\n        gold  {chr(10).join(r['gold_plan'])!r}"), flush=True)
    print(f"\n{len(rows)} requests ({a.set})")
    for k, name in (("apps_ok", "right apps"), ("runs_first_try", "plan runs, first try"), ("runs", "plan runs, after one retry"), ("writes_ok", "writes as in the written plan"), ("match", "matches the written plan")):
        n = sum(r[k] for r in rows)
        print(f"  {name:32} {n:3}/{len(rows)} = {n / len(rows):.0%}")
    for stage in ("apps", "plan", "ui"):
        t = [c["timing"] for r in rows for c in r["model_calls"] if c["stage"] == stage and c.get("timing")]
        if t:
            print(f"  {stage:5} median: prompt {median(x['prompt_tokens'] for x in t):.0f} tok, first token {median(x['first_token_ms'] for x in t):.0f} ms, "
                  f"wrote {median(x['new_tokens'] for x in t):.0f} tok, total {median(x['total_ms'] for x in t):.0f} ms, cut off {sum(x['hit_max'] for x in t)}")
    print("saved", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
