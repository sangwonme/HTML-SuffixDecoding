"""Real GPU latency of suffix decoding: the same prompts with gemma (no drafts), tree (request tree only) and ours (+ cache).

  .venv/Scripts/python.exe -I scripts/bench_sd.py record                plain Gemma answers the team's 51 requests; keeps every prompt
  .venv/Scripts/python.exe -I scripts/bench_sd.py time --reps 3         every prompt x mode, order shuffled in each rep, after warm-up
  .venv/Scripts/python.exe -I scripts/bench_sd.py report                paired differences per request, bootstrap 95% CI
The prompts are fixed by the record run, so every mode sees the same prompt (a mode's own plan would change the next prompt).
Before every timed call the KV cache is cut back to the part all prompts of that stage share, which is prefilled once (paper 3).
The cache stays fixed while timing; none of the 51 requests is in it. Output: runs/sd_bench/.
"""
import argparse
import json
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from genui import plan  # noqa: E402
from genui.agent import Agent, Session  # noqa: E402

OUT = ROOT / "runs" / "sd_bench"
MODES = ("gemma", "tree", "ours")


def team_cases():
    return [c for p in sorted((plan.API_DIR / "usecases").glob("*.json")) for c in json.loads(p.read_text(encoding="utf-8")) if isinstance(c["id"], int)]


def record():
    from genui import gemma_model
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "prompts.jsonl"
    done = {json.loads(x)["id"] for x in path.read_text(encoding="utf-8").splitlines()} if path.exists() else set()
    for case in team_cases():
        if case["id"] in done:
            continue
        calls = []

        def ask(stage, prompt, context):
            text = gemma_model.gemma(stage, prompt, context)
            calls.append({"stage": stage, "prompt": prompt, "text": text, "tokens": gemma_model.gemma.tokens, "info": gemma_model.gemma.last})
            return text
        agent, s = Agent(ask), Session()
        out = agent.turn(s, case["request"])
        while out["confirm"]:
            out = agent.confirm(s, True)
        with open(path, "a", encoding="utf-8") as f:
            for c in calls:
                f.write(json.dumps({"id": case["id"], **c}, ensure_ascii=False) + "\n")
        print(case["id"], [c["stage"] for c in calls], round(sum(c["info"]["total_ms"] for c in calls) / 1000, 1), "s", flush=True)


def time_all(reps, seed):
    from genui import gemma_model as g
    e = g.load()
    rows = [json.loads(x) for x in (OUT / "prompts.jsonl").read_text(encoding="utf-8").splitlines()]
    ids = [e.tok(g.chat(e.tok, r["stage"], r["prompt"]), add_special_tokens=False)["input_ids"] for r in rows]
    base = {}
    for r, x in zip(rows, ids):  # longest prefix shared by every prompt of the stage
        b = base.setdefault(r["stage"], x[:-1])
        n = 0
        while n < min(len(b), len(x) - 1) and b[n] == x[n]:
            n += 1
        base[r["stage"]] = b[:n]
    for stage in base:  # one KV cache size per stage for the whole run: a pass costs more with a bigger cache
        e.reserve(stage, max(len(x) for r, x in zip(rows, ids) if r["stage"] == stage) + g.MAX_NEW[stage] + 26)
    print("shared prefix tokens:", {s: len(b) for s, b in base.items()}, "| KV cache sizes:", {s: kv.layers[0].max_cache_len for s, kv in e.kv.items()},
          "| cached tokens:", {s: len(c.w) for s, c in e.caches.items()}, flush=True)

    def call(i, mode):
        stage = rows[i]["stage"]
        e.prefill(stage, base[stage] + [0])  # cut back to the shared part (prefilled once, kept)
        return e.generate(stage, ids[i], g.MAX_NEW[stage], g.STOP[stage], mode)
    rng = random.Random(seed)
    for i in rng.sample(range(len(rows)), 3):  # warm-up, not logged
        for mode in MODES:
            call(i, mode)
    with open(OUT / "times.jsonl", "a", encoding="utf-8") as f:
        for rep in range(reps):
            order = [(i, m) for i in range(len(rows)) for m in MODES]
            rng.shuffle(order)
            for k, (i, mode) in enumerate(order, 1):
                tokens, info = call(i, mode)
                text = g.START[rows[i]["stage"]] + e.tok.decode(tokens, skip_special_tokens=True)
                f.write(json.dumps({"rep": rep, "row": i, "id": rows[i]["id"], "stage": rows[i]["stage"], "mode": mode,
                                    "same_as_record": text == rows[i]["text"], "text": text, **info}, ensure_ascii=False) + "\n")
                if k % 50 == 0:
                    f.flush()
                    print(f"rep {rep + 1}/{reps}: {k}/{len(order)}", flush=True)


def ci(x, n=10000, seed=0):
    x = np.asarray(x, float)
    b = np.random.default_rng(seed).choice(x, (n, len(x))).mean(1)
    return f"{x.mean():+.3f} [{np.percentile(b, 2.5):+.3f}, {np.percentile(b, 97.5):+.3f}] (median {np.median(x):+.3f})"


def report():
    t = [json.loads(x) for x in (OUT / "times.jsonl").read_text(encoding="utf-8").splitlines()]
    lines = ["# Suffix decoding latency, RTX 4070 SUPER (`runs/sd_bench/times.jsonl`)", "",
             f"{len({r['id'] for r in t})} requests, {len({r['row'] for r in t})} model calls, {len({r['rep'] for r in t})} reps, order shuffled per rep. "
             "Seconds per request = sum over its calls (app choice, plan, screens), mean over reps. CI: paired bootstrap over requests, 10,000 draws.", ""]
    for scope in ("all", "ui", "plan", "apps"):
        sel = [r for r in t if scope == "all" or r["stage"] == scope]
        sec = {m: {} for m in MODES}  # mode -> request -> seconds
        for m in MODES:
            reps = {}
            for r in sel:
                if r["mode"] == m:
                    reps.setdefault(r["id"], {}).setdefault(r["rep"], 0.0)
                    reps[r["id"]][r["rep"]] += r["total_ms"] / 1000
            sec[m] = {k: float(np.mean(list(v.values()))) for k, v in reps.items()}
        req = sorted(sec["gemma"])
        if not req:
            continue
        a = {m: np.array([sec[m][k] for k in req]) for m in MODES}
        lines += [f"## {scope} ({len(req)} requests)", "", "| | gemma | tree | ours |", "|---|---|---|---|",
                  "| mean s/request | " + " | ".join(f"{a[m].mean():.2f}" for m in MODES) + " |",
                  "| speedup vs gemma (ratio of sums) | " + " | ".join(f"{a['gemma'].sum() / a[m].sum():.2f}x" for m in MODES) + " |",
                  "| speedup vs gemma (mean of per-request ratios) | " + " | ".join(f"{np.mean(a['gemma'] / a[m]):.2f}x" for m in MODES) + " |", ""]
        for x, y in (("gemma", "ours"), ("gemma", "tree"), ("tree", "ours")):
            lines.append(f"- {x} - {y}, s/request: {ci(a[x] - a[y])}; relative to {x}: {ci((a[x] - a[y]) / a[x] * 100)} %")
        lines.append("")
    for m in MODES:
        rows = [r for r in t if r["mode"] == m]
        tok, passes = sum(r["new_tokens"] for r in rows), sum(r["passes"] for r in rows)
        lines.append(f"- {m}: tokens/pass {tok / passes:.2f}, accepted/drafted {sum(r['accepted'] for r in rows)}/{sum(r['drafted'] for r in rows)}, "
                     f"draft time {sum(r['draft_ms'] for r in rows) / sum(r['total_ms'] for r in rows) * 100:.1f}% of total, "
                     f"output equal to the recorded plain output {sum(r['same_as_record'] for r in rows)}/{len(rows)}")
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("record", "time", "report"))
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    {"record": record, "time": lambda: time_all(a.reps, a.seed), "report": report}[a.step]()
