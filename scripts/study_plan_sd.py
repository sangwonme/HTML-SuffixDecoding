"""Does the UI cache + suffix matching idea carry over to API call plans?  CPU replay, no model.

Replays the written plans (src/genui/api/usecases) as if the target model wrote exactly them, and counts forward
passes with the paper's drafter: p_i = prod n_j/(N_j+0.5), stop below 0.2, k = argmax E(k)/C(k+1), k <= 24.
  request    request tree only (prompt with the API reference + output so far)
  cache      + global cache of other plans                      = the paper's method, unchanged
  call form  cache + the same signatures in the request tree with plain token matching (no blanks anywhere)
  blanks     + the same cache matched with values and variables as blanks
  signatures cache + the prompt's function signatures as call patterns (no blanks in the cache)
  structure  + both
Splits: "known app" leaves out the use case and its follow-ups; "new app" leaves out every plan that uses the app.
Limits: plans were written by agents in one style (optimistic), Qwen2.5 tokenizer instead of Gemma's, C(n) is a
straight line between the paper's two values (15.6 ms for 1 token, 22.3 ms for 24), drafter time is not counted.

  python3 scripts/study_plan_sd.py   ->  runs/study/plan_sd.json
"""
import glob
import inspect
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import check_api  # noqa: E402
from genui import plan  # noqa: E402
from genui.agent import Agent, Session  # noqa: E402

TOK = Tokenizer.from_file(glob.glob(str(Path.home() / ".cache/huggingface/hub/models--Qwen--Qwen2.5-0.5B/snapshots/*/tokenizer.json"))[0])
MAXK, MIN_P, EOS = 24, 0.2, TOK.token_to_id("<|endoftext|>")
COST = lambda n: 15.6 + (22.3 - 15.6) * (n - 1) / 23  # ms
VALUE = re.compile(r'"((?:[^"\\]|\\.)*)"|\br\d+(?:\[-?\d+\])?(?:\.\w+)*(?! =)|(?<==)-?\d[\d.]*|\b(?:True|False|None)\b')
DONE = re.compile(r"(?:=|\[|, )(?:r\d+(?:\[-?\d+\])?(?:\.\w+)+|True|False|None)$")
BLANK, LHS, SEP = -2, -3, -1


def encode(text):
    e = TOK.encode(text, add_special_tokens=False)
    return e.ids, e.offsets


def lex(text):
    """tokens and one label per token: the token id itself, BLANK inside a value, LHS for the number in "r3 = "."""
    ids, off = encode(text)
    spans = [m.span(1) if m.group(1) is not None else m.span() for m in VALUE.finditer(text)]
    lhs = {m.start(1) for m in re.finditer(r"(?m)^r(\d+) = ", text)}
    lab = []
    for t, (a, b) in zip(ids, off):
        lab.append(LHS if a in lhs else BLANK if any(s <= a and b <= e for s, e in spans) else t)
    return ids, lab, off


class Index:
    """Concatenated sequences; units = labels with each run of BLANK merged; at[u] = raw position where unit u starts."""

    def __init__(self, seqs, structure):
        raw, units, at, own = [], [], [], []
        for k, (ids, lab) in enumerate(seqs):
            for i, t in enumerate(ids):
                u = lab[i] if structure else t
                if not (u == BLANK and i and lab[i - 1] == BLANK):
                    units.append(u); at.append(len(raw)); own.append(k)
                raw.append(LHS if structure and lab[i] == LHS else t)
            units.append(SEP); at.append(len(raw)); own.append(k); raw.append(SEP)
        self.raw, self.units, self.at, self.own = (np.array(x, np.int64) for x in (raw, units, at, own))
        self.where = defaultdict(list)
        for i, u in enumerate(units):
            self.where[u].append(i)
        self.where = {u: np.array(v) for u, v in self.where.items()}

    def starts(self, ctx, allowed):
        """raw positions that follow each matching suffix of ctx, shortest suffix first"""
        e = self.where.get(ctx[-1], np.zeros(0, int))
        if allowed is not None:
            e = e[allowed[self.own[e]]]
        for m in range(1, MAXK + 1):
            if not len(e):
                return
            yield self.at[e + 1]
            if m == len(ctx):
                return
            e = e[e - m >= 0]
            e = e[self.units[e - m] == ctx[-m - 1]]


def best_draft(sources, number):
    best, rate = [], 1 / COST(1)
    for index, ctx, allowed in sources:
        for pos in index.starts(ctx, allowed):
            d, p, gain = [], 1.0, 1.0
            while len(d) < MAXK:
                nxt = index.raw[pos]
                tok, n = Counter(nxt.tolist()).most_common(1)[0]
                p *= n / (len(pos) + 0.5)
                if tok == SEP or p < MIN_P:
                    break
                d.append(number if tok == LHS else tok)
                gain += p
                if gain / COST(len(d) + 1) > rate:
                    best, rate = list(d), gain / COST(len(d) + 1)
                pos = pos[nxt == tok] + 1
    return best


def replay(text, prompt_ids, plans, allowed, shapes, shape_seqs, mode):
    ids, lab, off = lex(text)
    ids, lab = ids + [EOS], lab + [EOS]
    pos, ms, passes, own = 1, COST(1), 1, Counter()
    while pos < len(ids):
        request = Index([(prompt_ids + ids[:pos], None)], False)
        request.raw[-1] = SEP
        ctx = (prompt_ids + ids[:pos])[-MAXK:]
        src = [(request, ctx, None)]
        if mode != "request":
            src.append((plans, ctx, allowed))
        if mode == "call form":
            src.append((shape_seqs[0], ctx, None))
        if mode in ("blanks", "signatures", "structure") and (lab[pos - 1] != BLANK or DONE.search(text[:off[pos - 1][1]])):
            units = [u for i, u in enumerate(lab[:pos]) if not (u == BLANK and i and lab[i - 1] == BLANK)][-MAXK:]
            src += [(shapes, units, allowed)] * (mode != "signatures") + [(shape_seqs[1], units, None)] * (mode != "blanks")
        number = encode(str(text[:off[pos - 1][1]].count(" = ") + 1))[0][0]
        d = best_draft(src, number)
        a = 0
        while a < len(d) and pos + a < len(ids) and d[a] == ids[pos + a]:
            a += 1
        if pos + a < len(ids):  # the token Gemma had to write itself in this pass
            before = text[:off[pos + a][0]] if pos + a < len(off) else text
            own["end" if pos + a == len(ids) - 1 else "value" if lab[pos + a] == BLANK else
                "function" if re.search(r"= [\w.]*$", before) else "argument or syntax"] += 1
        ms += COST(len(d) + 1); passes += 1; pos += a + 1
    return len(ids), passes, ms, own


def signatures(apps):
    """One call per function with its required arguments and one with all of them; values are unknown."""
    out = []
    for a in apps:
        for fn, f in plan.functions(plan.app(a)).items():
            ps = list(inspect.signature(f).parameters.values())
            for use in ([p for p in ps if p.default is p.empty], ps):
                text = f"r1 = {a}.{fn}(" + ", ".join(f'{p.name}=' + ('"x"' if "str" in str(p.annotation) or "Literal" in str(p.annotation) else "1") for p in use) + ")\n"
                ids, lab, _ = lex(text)
                out.append(([SEP if l == BLANK else t for t, l in zip(ids, lab)], lab))
    return out


def main():
    items = []
    for p in sorted(glob.glob(str(ROOT / "src/genui/api/usecases/*.json"))):
        for c in json.loads(Path(p).read_text(encoding="utf-8")):
            apps_all = {l.split("= ")[1].split(".")[0] for x in [c] + c.get("followups", []) for l in x["plan"]}
            for t in [None] + c.get("followups", []):
                x, prompts = t or c, []
                apps = list(dict.fromkeys(l.split("= ")[1].split(".")[0] for l in x["plan"]))
                agent, s = Agent(lambda g, q, _: ", ".join(apps) if g == "apps" else (prompts.append(q), "\n".join(x["plan"]))[1] if g == "plan" else "<section></section>"), Session()
                check_api.prepare(c, t)
                s.store = plan._core.current()
                if t:  # what the model would see as the earlier turn
                    run = plan.Run("\n".join(c["plan"])); old = plan._core.use({})
                    n, w = run.run(), t.get("after_writes", 99)
                    while n and w:
                        n, w = run.confirm(), w - 1
                    plan._core.use(old)
                    s.history = [f"User: {c['request']}\n" + "\n".join(f"{r['call']}  -> {json.dumps(r['result'], ensure_ascii=False)[:500]}" for r in run.results)]
                agent.turn(s, x["tap"] if t else c["request"])
                items.append({"case": c["id"], "apps": apps_all, "use": apps, "text": "\n".join(x["plan"]), "prompt": encode(prompts[0])[0], "followup": bool(t)})
    seqs = []
    for it in items:
        ids, lab, _ = lex(it["text"]); seqs.append((ids + [EOS], lab + [EOS]))
    plans, shapes = Index(seqs, False), Index(seqs, True)
    rows = []
    for k, it in enumerate(items):
        sig = signatures(it["use"])
        ss = Index(sig, False), Index(sig, True)
        known = np.array([o["case"] != it["case"] for o in items])
        new = np.array([not (o["apps"] & it["apps"]) for o in items])
        for mode, split, ok in (("request", "any", known), ("cache", "known app", known), ("cache", "new app", new),
                                ("call form", "known app", known), ("call form", "new app", new), ("blanks", "known app", known), ("blanks", "new app", new), ("signatures", "known app", known),
                                ("signatures", "new app", new), ("structure", "known app", known), ("structure", "new app", new)):
            n, f, ms, own = replay(it["text"], it["prompt"], plans, ok, shapes, ss, mode)
            rows.append({"i": k, "case": str(it["case"]), "app": it["use"][0], "followup": it["followup"], "mode": mode, "split": split, "tokens": n, "passes": f, "ms": ms, "own": own})
    apps = sorted({r["app"] for r in rows}); rng = np.random.default_rng(0); out = {}
    print(len(items), "plans; tokens per plan: median", np.median([len(s[0]) for s in seqs]), "p95", np.percentile([len(s[0]) for s in seqs], 95))
    for key in dict.fromkeys((r["mode"], r["split"]) for r in rows):
        rs = [r for r in rows if (r["mode"], r["split"]) == key]
        by = {a: np.array([[r["tokens"] * COST(1), r["ms"]] for r in rs if r["app"] == a]).sum(0) for a in apps}
        ratio = lambda names: (lambda v: v[0] / v[1])(sum(by[a] for a in names))
        ci = np.percentile([ratio(rng.choice(apps, len(apps))) for _ in range(2000)], [2.5, 97.5])
        out[" / ".join(key)] = v = {"speedup": ratio(apps), "ci95_by_app": ci.tolist(), "ms_plain": np.mean([r["tokens"] for r in rs]) * COST(1),
                                    "ms": np.mean([r["ms"] for r in rs]), "tokens_per_pass": sum(r["tokens"] for r in rs) / sum(r["passes"] for r in rs)}
        print(f"{' / '.join(key):24} speedup {v['speedup']:.2f} [{ci[0]:.2f}, {ci[1]:.2f}]  mean {v['ms_plain']:.0f} -> {v['ms']:.0f} ms  tokens/pass {v['tokens_per_pass']:.2f}")
    get = lambda mode, split: {r["i"]: r for r in rows if (r["mode"], r["split"]) == (mode, split)}
    for split in ("known app", "new app"):  # paired difference per plan, resampled by app
        a, b = get("cache", split), get("structure", split)
        d = {x: [a[i]["ms"] - b[i]["ms"] for i in a if a[i]["app"] == x] for x in apps}
        boot = [np.mean(sum((d[x] for x in rng.choice(apps, len(apps))), [])) for _ in range(2000)]
        out[f"cache - structure / {split}"] = v = {"mean_ms": np.mean(sum(d.values(), [])), "median_ms": np.median(sum(d.values(), [])), "ci95": np.percentile(boot, [2.5, 97.5]).tolist()}
        print("cache - structure,", split, v)
        own = sum((r["own"] for r in b.values()), Counter()); print("  tokens the model writes itself:", {k: f"{n / sum(own.values()):.0%}" for k, n in own.most_common()})
    texts = defaultdict(set)
    for it in items:
        texts[it["text"]].add(it["case"])
    print("plans that another use case repeats exactly:", sum(len(texts[it["text"]]) > 1 for it in items))
    labs = [l for s in seqs for l in s[1]]; print("share of plan tokens that are values:", f"{labs.count(BLANK) / len(labs):.0%}")
    k = 0; leak = replay(items[k]["text"], items[k]["prompt"], plans, np.ones(len(items), bool), shapes, None, "cache"); print("sanity, plan inside its own cache:", leak[:3])
    dst = ROOT / "runs" / "study" / "plan_sd.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps({"summary": out, "rows": rows}, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
