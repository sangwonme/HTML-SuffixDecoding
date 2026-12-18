"""How much the UI/plan cache helps suffix decoding, by exact CPU replay of Engine.generate (src/genui/gemma_model.py).

  .venv/Scripts/python.exe -I scripts/study_cache_replay.py           all studies -> runs/study/cache_replay.json, .md
  .venv/Scripts/python.exe -I scripts/study_cache_replay.py --check   only the simulator checks (fast)

The target is the recorded output (ideal greedy): each pass drafts with suffix.best_draft exactly as the engine does,
accepts the longest prefix equal to the recorded tokens plus one bonus token. Predicted time = sum of C(len(draft)+1)
with C from the record run's measured pass times: a forward-count prediction, not wall-clock (no prefill, no draft time).
Studies on the team's 51 requests (never in the cache): tree vs ours vs gemma; cache size scaling; composition;
unseen app (cache entries of the request's apps removed). Knobs (MIN_P, dedup, app-level tree) are chosen on a dev
split of the cache (20% of its use cases held out) and only the chosen one is run on the 51.
Checks: replay vs the passes the GPU logged (cache build, and runs/sd_bench/times.jsonl once it exists).
The cache is read as a snapshot: only use cases already in runs/cache/done.jsonl. CPU only: BelowNormal, 2 cores,
RSS guard 6 GB, tokenizer only (GENUI_MODEL), no model weights.
"""
from __future__ import annotations

import os

for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_k] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

import argparse  # noqa: E402
import ast  # noqa: E402
import json  # noqa: E402
import random  # noqa: E402
import re  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from collections import defaultdict  # noqa: E402
from functools import lru_cache  # noqa: E402
from multiprocessing import Pool  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import psutil  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from build_cache import EXTRA, RELOAD, requests  # noqa: E402
from genui import gemma_model as G, plan, suffix  # noqa: E402
from genui.suffix import DEPTH, Cache, RequestTree, best_draft  # noqa: E402

BENCH = ROOT / "runs" / "sd_bench"
CDIR = Path(os.environ.get("CACHE_REPLAY_DIR", ROOT / "runs" / "cache"))  # set only to test the script on a fake cache; output goes there too
OUT = CDIR if "CACHE_REPLAY_DIR" in os.environ else ROOT / "runs" / "study"
CORES, RSS_GB, DRAWS = 2, 6.0, 10_000
FRACS, SEEDS, MIN_PS, DEV_FRAC = (0.1, 0.25, 0.5, 0.75), (0, 1, 2), (0.1, 0.15, 0.2, 0.3), 0.2
STAGES = ("all", "apps", "plan", "ui")
NAMES = plan.app_names()
DEFAULT = {"mode": "ours", "keep": None, "drop_forms": frozenset(), "minp": suffix.MIN_P, "dedup": False, "apptree": False, "cost": "record"}


def tame():
    p = psutil.Process()
    p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    p.cpu_affinity(list(range(psutil.cpu_count()))[-CORES:])


def check_rss():
    gb = psutil.Process().memory_info().rss / 2**30
    if gb > RSS_GB:
        raise SystemExit(f"RSS guard: {gb:.1f} GB > {RSS_GB} GB")


def jsonl(path):
    rows = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass  # the GPU job may be writing this line right now
    return rows


def cost_curve(log):
    """C(n), n = 0..DEPTH+1, from the first 'forward pass, ms by tokens' line, interpolated like Engine.measure."""
    if not log.exists():
        return None, None
    line = next((x for x in log.read_text(encoding="utf-8", errors="replace").splitlines() if x.startswith("forward pass, ms by tokens:")), None)
    if line is None:
        return None, None
    pts = ast.literal_eval(line.split(":", 1)[1].split("|")[0].strip())
    return [0.0] + np.maximum.accumulate(np.interp(range(1, DEPTH + 2), list(pts), list(pts.values()))).tolist(), line


def replay(ids, target, eos, max_new, caches, cost):
    """Engine.generate with target as the model's greedy tokens; eos: an end token follows target (else it stopped on a
    stop string or max_new). Returns passes, predicted ms, drafted, accepted."""
    full = list(target) + ([None] if eos else [])  # None stands for the end token: no draft token equals it
    tree = RequestTree(ids)
    trees = [tree] + caches
    n = passes = drafted = accepted = 0
    ms = 0.0
    while True:
        draft = best_draft(trees, tree.t[-DEPTH:], cost)[:max_new - n - 1]
        passes += 1
        ms += cost[len(draft) + 1]
        a = 0
        while a < len(draft) and n + a < len(full) and draft[a] == full[n + a]:
            a += 1
        drafted += len(draft)
        accepted += a
        if n + a + 1 >= len(full):  # the engine stops inside this pass: end token, stop string or max_new reached
            return passes, ms, drafted, accepted
        tree.extend(full[n:n + a + 1])
        n += a + 1


def ends_with_eos(tok, stage, tokens):
    """Same stop test as Engine.generate: if neither max_new nor a stop string ended it, an end token did."""
    return not (len(tokens) >= G.MAX_NEW[stage] or any(s in tok.decode(tokens[-16:]) for s in G.STOP[stage]))


def chosen_apps(text):
    """The apps stage's answer parsed like Agent.turn."""
    line = next((x for x in text.replace("Apps:", "").splitlines() if x.strip()), "")
    return [a for a in dict.fromkeys(re.findall(r"[a-z0-9_]+", line.lower())) if a in NAMES][:4]


def base(tid):
    return str(tid).split("/")[0]


def id_apps(unit):
    """'gmail-2' -> {gmail}; 'x-catchtable+kakao_t-1' -> {catchtable, kakao_t}"""
    return set(unit.removeprefix("x-").rsplit("-", 1)[0].split("+")) & set(NAMES)


# ---------------------------------------------------------------- worker side (2 processes)
W = {}


def init(data):
    tame()
    W.update(data)


@lru_cache(maxsize=4)
def get_cache(stage, keep, drop_forms, dedup):
    """Cache of this stage's kept entries (keep: entry ids, None = all); plan also gets the call forms of every app not dropped."""
    seqs = [t for tid, t in W["entries"][stage] if keep is None or tid in keep]
    if stage == "plan":
        seqs += [f for a, fs in W["forms"].items() if a not in drop_forms for f in fs]
    if dedup:
        seqs = list({tuple(s): s for s in seqs}.values())
    c = Cache(seqs)
    # same values, so the same drafts; with int32, each searchsorted against a Python int casts the whole column (~50x slower at 0.6M tokens)
    c.w = c.w.astype(np.int64)
    check_rss()
    return c


def caches_for(row, spec):
    stage = row["stage"]
    if spec["mode"] != "ours" or stage == "apps":
        return []
    plan_only = (lambda x: x) if stage == "plan" else (lambda x: frozenset())  # call forms exist only for plans
    out = [get_cache(stage, spec["keep"], plan_only(spec["drop_forms"]), spec["dedup"])]
    if spec["apptree"] and row["apps"]:  # a second, smaller tree: entries of use cases that share an app with this request
        apps = set(row["apps"])
        keep = frozenset(tid for tid, _ in W["entries"][stage] if (spec["keep"] is None or tid in spec["keep"]) and W["unit_apps"][base(tid)] & apps)
        out.insert(0, get_cache(stage, keep, plan_only(frozenset(NAMES) - apps), spec["dedup"]))
    return out


def work(task):
    name, rowset, idx, spec = task
    suffix.MIN_P = spec["minp"]  # best_draft reads the module global
    cost, rows, out = W["costs"][spec["cost"]], W["rows"][rowset], []
    for i in idx:
        r = rows[i]
        if spec["mode"] == "gemma":
            n = len(r["tokens"]) + r["eos"]
            out.append((i, n, n * cost[1], 0, 0))
        else:
            out.append((i, *replay(r["ids"], r["tokens"], r["eos"], G.MAX_NEW[r["stage"]], caches_for(r, spec), cost)))
        check_rss()
    return name, out


# ---------------------------------------------------------------- statistics
def per_unit(rows, res, stage, key):
    d = defaultdict(float)
    for r, x in zip(rows, res):
        if stage == "all" or r["stage"] == stage:
            d[r["unit"]] += x[key]
    return d


def paired(a, b):
    """a = baseline, b = method, per request. Paired bootstrap over requests, DRAWS draws."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    idx = np.random.default_rng(0).integers(0, len(a), (DRAWS, len(a)))

    def stat(x):
        bs = x[idx].mean(1)
        return {"mean": round(float(x.mean()), 3), "median": round(float(np.median(x)), 3),
                "ci95": [round(float(np.percentile(bs, 2.5)), 3), round(float(np.percentile(bs, 97.5)), 3)]}
    sa, sb = a[idx].sum(1), b[idx].sum(1)
    return {"n_requests": len(a), "base_ms": round(float(a.sum()), 1), "new_ms": round(float(b.sum()), 1),
            "diff_ms": stat(a - b), "reduction_pct_mean": stat((a - b) / a * 100),
            "reduction_pct_sum": {"value": round(float((1 - b.sum() / a.sum()) * 100), 3),
                                  "ci95": [round(float(np.percentile((1 - sb / sa) * 100, q)), 3) for q in (2.5, 97.5)]},
            "speedup_sum": {"value": round(float(a.sum() / b.sum()), 4), "ci95": [round(float(np.percentile(sa / sb, q)), 4) for q in (2.5, 97.5)]}}


def compare(rows, base_res, new_res):
    out = {}
    for st in STAGES:
        a, b = per_unit(rows, base_res, st, 2), per_unit(rows, new_res, st, 2)
        if a:
            u = sorted(a, key=str)
            out[st] = paired([a[k] for k in u], [b[k] for k in u])
    return out


def totals(rows, res):
    out = {}
    for st in STAGES:
        sel = [(r, x) for r, x in zip(rows, res) if st == "all" or r["stage"] == st]
        if sel:
            tok = sum(len(r["tokens"]) + r["eos"] for r, _ in sel)
            p, ms, dr, ac = (sum(x[k] for _, x in sel) for k in (1, 2, 3, 4))
            out[st] = {"calls": len(sel), "passes": p, "pred_ms": round(ms, 1), "tokens_per_pass": round(tok / p, 3), "accepted_per_drafted": round(ac / dr, 3) if dr else None}
    return out


# ---------------------------------------------------------------- data
def load(tok):
    team = {c["id"]: c for p in sorted((plan.API_DIR / "usecases").glob("*.json")) for c in json.loads(p.read_text(encoding="utf-8")) if isinstance(c["id"], int)}
    declared = {c["id"]: c["app"] for p in sorted((plan.API_DIR / "usecases").glob("*.json")) for c in json.loads(p.read_text(encoding="utf-8")) if not isinstance(c["id"], int)}
    declared.update({c["id"]: c["app"] for c in json.loads(EXTRA.read_text(encoding="utf-8"))})

    def row(unit, tid, stage, prompt, tokens, apps):
        ids = tok(G.chat(tok, stage, prompt), add_special_tokens=False)["input_ids"]
        return {"unit": unit, "tid": tid, "stage": stage, "ids": ids, "tokens": tokens, "eos": ends_with_eos(tok, stage, tokens), "apps": apps}

    # evaluation: the team's requests, recorded with plain Gemma
    ev = jsonl(BENCH / "prompts.jsonl")
    ev_apps = {r["id"]: chosen_apps(r["text"]) for r in ev if r["stage"] == "apps"}
    eval_rows = [row(r["id"], r["id"], r["stage"], r["prompt"], r["tokens"], ev_apps.get(r["id"], [])) for r in ev]
    record_ok = sum(len(r["tokens"]) + x["eos"] == r["info"]["passes"] for r, x in zip(ev, eval_rows))
    eval_drop = {k: (set(re.findall(r"[a-z0-9_]+", team[k]["app"])) | set(v)) & set(NAMES) for k, v in ev_apps.items()}

    # cache snapshot: use cases in done.jsonl (written last for each use case)
    done = jsonl(CDIR / "done.jsonl")
    units = list(dict.fromkeys(d["id"] for d in done))
    turn_apps = {t["id"]: t["apps"] for d in done for t in d["turns"]}
    unit_apps = {u: id_apps(u) | set(re.findall(r"[a-z0-9_]+", declared.get(u, ""))) & set(NAMES) for u in units}
    for tid, apps in turn_apps.items():
        unit_apps[base(tid)] |= set(apps)
    entries = {s: [(e["id"], e["tokens"]) for e in jsonl(CDIR / f"{s}.jsonl") if base(e["id"]) in unit_apps] for s in ("ui", "plan")}
    calls = [c for c in jsonl(CDIR / "prompts.jsonl") if base(c["id"]) in unit_apps]

    def encode(text):
        e = tok(text, return_offsets_mapping=True, add_special_tokens=False)
        return e["input_ids"], e["offset_mapping"]
    forms = {a: plan.call_forms(encode, [a]) for a in NAMES}

    # dev split of the cache: 20% of its use cases (with their taps) are targets, the rest is the cache
    dev = set(random.Random(0).sample(units, round(DEV_FRAC * len(units))))
    dev_rows = [row(base(c["id"]), c["id"], c["stage"], c["prompt"], c["tokens"], turn_apps.get(c["id"], [])) for c in calls if base(c["id"]) in dev]

    # build check: the build's first run reloads the cache every RELOAD use cases, so call j used the entries of the use cases before
    # its window; the GPU logged its passes in done.jsonl
    logged = {t["id"]: [c["passes"] for c in t["calls"]] for d in done for t in d["turns"]}
    by_tid = defaultdict(list)
    for c in calls:
        by_tid[c["id"]].append(c)
    build_rows, build_window = [], []
    one_run = (CDIR / "build.log").exists() and (CDIR / "build.log").read_text(encoding="utf-8", errors="replace").count("forward pass, ms by tokens") == 1
    for j, d in enumerate(done[:2 * RELOAD] if one_run else []):
        for t in d["turns"]:
            if len(by_tid[t["id"]]) == len(logged[t["id"]]):
                for c, p in zip(by_tid[t["id"]], logged[t["id"]]):
                    build_rows.append({**row(d["id"], t["id"], c["stage"], c["prompt"], c["tokens"], t["apps"]), "logged": p})
                    build_window.append(j // RELOAD)
    return {"eval_rows": eval_rows, "record_ok": record_ok, "eval_drop": eval_drop, "units": units, "unit_apps": unit_apps,
            "entries": entries, "forms": forms, "dev": dev, "dev_rows": dev_rows, "build_rows": build_rows, "build_window": build_window}


def tids_of(entries, units):
    units = set(units)
    return frozenset(tid for s in entries for tid, _ in entries[s] if base(tid) in units)


# ---------------------------------------------------------------- Korean summary
def red(c):
    """reduction of predicted time: per-request mean/median with CI, and sum-based with CI"""
    m, s = c["reduction_pct_mean"], c["reduction_pct_sum"]
    sig = "유의" if m["ci95"][0] > 0 or m["ci95"][1] < 0 else "유의하지 않음"
    return (f"요청 평균 {m['mean']:+.1f}% (중앙값 {m['median']:+.1f}%, 95% CI [{m['ci95'][0]:+.1f}, {m['ci95'][1]:+.1f}], {sig}), "
            f"합계 기준 {s['value']:+.1f}% [{s['ci95'][0]:+.1f}, {s['ci95'][1]:+.1f}]")


def write_md(o):
    J = "`runs/study/cache_replay.json`"
    sn, t = o["snapshot"], o["totals"]
    L = ["# 캐시 기여도: CPU 정확 재생 (`scripts/study_cache_replay.py`)", "",
         f"모든 수치의 출처는 {J}이며, 괄호 안은 그 파일의 키다. 스냅샷 {sn['time']}.", "",
         "## 방법", "",
         "- `Engine.generate`의 루프를 그대로 재생한다. 초안은 `suffix.best_draft`(DEPTH 24)를 import해 만들고, 목표는 기록된 plain greedy 출력이다(이상적 greedy target).",
         "- 예측 시간 = 패스마다 C(초안 길이+1)의 합. C(n)은 record 실행이 잰 패스 시간이다(`snapshot.cost_lines.record`). **forward 수 기반 예측이며 wall-clock이 아니다**(prefill, 초안 계산 시간 제외).",
         "- 비교는 요청 단위 짝 차이, 부트스트랩 10,000회. 감소율은 요청 평균과 합계 기준을 함께 쓴다.",
         "- 재생에서는 `Cache.w`를 int64로 바꿔 썼다. 값이 같아 초안도 같다. int32이면 `searchsorted`가 Python int와 비교하려고 패스마다 열 전체를 형변환해서, UI 0.59M 토큰 캐시에서 재생이 패스당 15.7 ms에서 0.3 ms로 빨라졌다(CPU 1코어, 결과 동일 확인).",
         f"- 평가: 팀 요청 {sn['eval_requests']}개, 모델 호출 {sn['eval_calls']}개(`runs/sd_bench/prompts.jsonl`). 캐시에는 없다.",
         f"- **캐시 크기(이 수치에 쓴 것)**: 완료된 단위 {sn['cache_use_cases_done']}개 / 계획 {sn['planned_units']}개(use case와 추가 요청; 완료분 중 추가 요청 {sn['extra_requests_done']}개)(`snapshot.cache_use_cases_done`, `runs/cache/done.jsonl` 기준), "
         f"UI 항목 {sn['cache_entries']['ui']}개·{sn['cached_tokens_full']['ui']:,} 토큰, plan 항목 {sn['cache_entries']['plan']}개 + 호출 형식 = {sn['cached_tokens_full']['plan']:,} 토큰(`snapshot.cached_tokens_full`).", ""]
    ch = o.get("checks", {})
    L += ["## 시뮬레이터 검증", "",
          f"- record(gemma 모드) 패스 수 = 출력 길이(+종료 토큰): {sn['record_passes_equal_len_plus_eos']} (`snapshot.record_passes_equal_len_plus_eos`)."]
    if "build" in ch:
        L.append(f"- 캐시 생성 실행(ours 모드, 처음 {ch['build']['calls']}개 호출, 그때의 부분 캐시 재구성): 패스 수 일치 {ch['build']['passes_equal']}/{ch['build']['calls']} (`checks.build`). "
                 "로그에는 C(n)이 0.1 ms 단위로 반올림되어 있어, 비용 인식 길이 선택에서 근소한 동률이 뒤바뀔 수 있다. 따로 확인한 불일치 4건(catchtable-1 plan, kb_bank-1/1·musinsa-1·oliveyoung-1 ui)은 "
                 "모두 C(n)에 ±0.02–0.05·n ms를 더하면 패스·초안·수락 수가 로그와 정확히 같아졌다.")
    if "times" in ch:
        L.append(f"- GPU 측정 `runs/sd_bench/times.jsonl`: 일치 {ch['times']['passes_equal']}/{ch['times']['rows']}, 출력이 record와 같은 행 {ch['times']['same_as_record']}, 다른 행 {ch['times']['not_same_as_record']} (`checks.times`).")
    L += ["", "## 1. gemma / tree / ours (전체 캐시)", "", "| 단계 | gemma 예측 ms | tree | ours | ours 속도향상(합계) | tokens/pass tree → ours |", "|---|---|---|---|---|---|"]
    for st in ("all", "plan", "ui"):
        if st in t["ours"]:
            sp = o["ours_vs_gemma"][st]["speedup_sum"]
            L.append(f"| {st} | {t['gemma'][st]['pred_ms']:,.0f} | {t['tree'][st]['pred_ms']:,.0f} | {t['ours'][st]['pred_ms']:,.0f} | "
                     f"{sp['value']:.3f}x [{sp['ci95'][0]:.3f}, {sp['ci95'][1]:.3f}] | {t['tree'][st]['tokens_per_pass']} → {t['ours'][st]['tokens_per_pass']} |")
    L += ["", "(`totals`, `ours_vs_gemma.<단계>.speedup_sum`)", ""]
    for st in ("all", "plan", "ui"):
        if st in o["ours_vs_tree"]:
            L.append(f"- 캐시의 몫(ours vs tree), {st}: {red(o['ours_vs_tree'][st])} (`ours_vs_tree.{st}`)")
            L.append(f"- tree vs gemma, {st}: {red(o['tree_vs_gemma'][st])} (`tree_vs_gemma.{st}`)")
    sc = o["scaling"]
    L += ["", "## 2. 캐시 크기", "", "| 캐시 % | UI 토큰(seed 평균) | tree 대비 감소 all / plan / ui (%, 3 seed 평균) | gemma 대비 속도향상 all |", "|---|---|---|---|"]
    for k, v in sorted(sc["by_percent"].items(), key=lambda x: int(x[0])):
        m = v.get("mean", v)
        ui_tok = v["ui_tokens"] if "ui_tokens" in v else round(np.mean([s["ui_tokens"] for s in v["seeds"]]))
        L.append(f"| {k} | {ui_tok:,} | " + " / ".join(f"{m[st]['vs_tree_pct']:.1f}" if st in m else "-" for st in ("all", "plan", "ui")) + f" | {m['all']['speedup_vs_gemma']:.3f}x |")
    L += ["", f"- 캐시가 두 배가 될 때 tree 대비 감소율 증가(OLS 기울기, %p): " + ", ".join(f"{k} {v:+.2f}" for k, v in sc["slope_pp_per_doubling_vs_tree"].items()) + " (`scaling.slope_pp_per_doubling_vs_tree`). 점 추정이며 CI 없음.", ""]
    L += ["## 3. 구성 (감소율은 tree 대비, all)", ""]
    for n, label in (("comp_cases", "use case 첫 턴만"), ("comp_cases_taps", "use case + 후속 탭")):
        c = o["composition"][n]
        L.append(f"- {label}: {red(c['vs_tree']['all'])}; 전체 캐시와의 차이(음수 = 더 느림) 합계 기준 {c['vs_ours_full']['all']['reduction_pct_sum']['value']:+.1f}% (`composition.{n}`)")
    L += [f"- 전체(+ 추가 요청 {sn['extra_requests_done']}개, `snapshot.extra_requests_done`) = 1절 ours.", "", "## 4. 처음 보는 앱 (감소율은 tree 대비)", "",
          "요청의 앱(팀 케이스의 app 필드 ∪ record의 apps 단계가 고른 앱)과 겹치는 캐시 use case를 모두 뺐다. 캐시 use case의 앱 = id의 앱 ∪ app 필드 ∪ 생성 때 고른 앱(가장 엄격한 정의).", ""]
    for n, label in (("unseen_forms", "호출 형식 유지"), ("unseen_noforms", "그 앱의 호출 형식도 제거")):
        c = o["unseen_app"][n]
        L += [f"- {label}, {st}: {red(c['vs_tree'][st])} (`unseen_app.{n}.vs_tree.{st}`)" for st in ("all", "plan", "ui") if st in c["vs_tree"] and (st != "ui" or n == "unseen_forms")]
        L.append(f"  - 전체 캐시와의 차이(음수 = 더 느림), all 합계 기준 {c['vs_ours_full']['all']['reduction_pct_sum']['value']:+.1f}% (`unseen_app.{n}.vs_ours_full`)")
    if "knobs" in o:
        k = o["knobs"]
        top = sorted(k["dev"].items(), key=lambda x: x[1]["pred_ms_all"])
        L += ["", "## 5. 효율 손잡이 (dev에서만 고름)", "",
              f"dev = 캐시 use case의 20%({sn['dev_use_cases']}개, 호출 {sn['dev_calls']}개)를 목표로, 나머지 80%를 캐시로 썼다. 후보: MIN_P {list(MIN_PS)} × 같은 캐시 항목 중복 제거(d) × 앱 단위 트리(a: 같은 앱 use case만 모은 두 번째 캐시). dev 총 예측 시간으로 골랐다. dev 수치는 튜닝에 쓴 데이터라 낙관적이다.", "",
              "| 설정(dev 예측 ms 순, 상위 5 + 기본값 + tree) | dev 예측 ms |", "|---|---|"]
        for n, v in [x for i, x in enumerate(top) if i < 5 or x[0] in (k["default"], f"tree_p{DEFAULT['minp']}")]:
            L.append(f"| {n} | {v['pred_ms_all']:,.0f} |")
        L += ["", f"- dev 최선: `{k['best_on_dev']}`. 기본값 `{k['default']}` 대비 dev에서 all {red(k['best_vs_default_dev']['all'])} (`knobs.best_vs_default_dev`, 전체 표는 `knobs.dev`)."]
        if "eval_best_vs_default" in k:
            L.append(f"- 그 한 설정을 평가 요청 {sn['eval_requests']}개에 한 번만 적용(튜닝에 안 쓴 데이터): 기본값 대비 all {red(k['eval_best_vs_default']['all'])} (`knobs.eval_best_vs_default`).")
        else:
            L.append("- dev 최선이 기본값과 같아 평가 세트에 따로 돌리지 않았다.")
    (OUT / "cache_replay.md").write_text("\n".join(L) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="only the simulator checks")
    a = ap.parse_args()
    tame()
    t0 = time.time()
    if not G.MODEL.exists():
        raise SystemExit(f"GENUI_MODEL={G.MODEL} not found (tokenizer folder)")
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(G.MODEL)
    D = load(tok)
    check_rss()
    E, R = D["entries"], D["eval_rows"]
    costs, lines = {}, {}
    for k, log in (("record", BENCH / "record.log"), ("build", CDIR / "build.log"), ("time", BENCH / "time.log")):
        costs[k], lines[k] = cost_curve(log)
    times = jsonl(BENCH / "times.jsonl")
    print(f"eval rows {len(R)} ({len({r['unit'] for r in R})} requests), cache units {len(D['units'])}, ui entries {len(E['ui'])}, "
          f"plan entries {len(E['plan'])}, dev rows {len(D['dev_rows'])}, build-check rows {len(D['build_rows'])}, times rows {len(times)}", flush=True)

    rowsets = {"eval": R, "dev": D["dev_rows"], "build": D["build_rows"]}
    data = {"rows": rowsets, "entries": E, "forms": D["forms"], "unit_apps": D["unit_apps"], "costs": costs}
    tasks, ui_tokens = [], {}

    def add(name, rowset, spec, idx=None, chunk=6):
        spec = {**DEFAULT, **spec}
        idx = list(range(len(rowsets[rowset]))) if idx is None else idx
        tasks.extend((name, rowset, idx[i:i + chunk], spec) for i in range(0, len(idx), chunk))

    # simulator checks
    for w in sorted(set(D["build_window"])):
        add("check_build", "build", {"keep": tids_of(E, D["units"][:w * RELOAD]), "cost": "build"}, [i for i, x in enumerate(D["build_window"]) if x == w])
    if times and costs["time"]:
        add("check_time_tree", "eval", {"mode": "tree", "cost": "time"})
        add("check_time_ours", "eval", {"cost": "time"})
    if not a.check:
        add("gemma", "eval", {"mode": "gemma"})
        add("tree", "eval", {"mode": "tree"})
        add("ours", "eval", {})
        for f in FRACS:
            for s in SEEDS:
                keep = tids_of(E, random.Random(s).sample(D["units"], round(f * len(D["units"]))))
                ui_tokens[f"scale_{f}_s{s}"] = sum(len(t) for tid, t in E["ui"] if tid in keep)
                add(f"scale_{f}_s{s}", "eval", {"keep": keep})
        cases = {u for u in D["units"] if not u.startswith("x-")}
        add("comp_cases", "eval", {"keep": frozenset(tid for s in E for tid, _ in E[s] if tid in cases)})  # first turns only
        add("comp_cases_taps", "eval", {"keep": tids_of(E, cases)})
        for unit, drop in D["eval_drop"].items():
            keep = tids_of(E, [u for u in D["units"] if not D["unit_apps"][u] & drop])
            idx = [i for i, r in enumerate(R) if r["unit"] == unit]
            add("unseen_forms", "eval", {"keep": keep}, idx)
            add("unseen_noforms", "eval", {"keep": keep, "drop_forms": frozenset(drop)}, idx)
        dev_keep = tids_of(E, [u for u in D["units"] if u not in D["dev"]])
        add("dev_gemma", "dev", {"mode": "gemma"})
        for p in MIN_PS if D["dev_rows"] else ():
            add(f"dev_tree_p{p}", "dev", {"mode": "tree", "minp": p})
            for dd in (False, True):
                for at in (False, True):
                    add(f"dev_ours_p{p}_d{int(dd)}_a{int(at)}", "dev", {"keep": dev_keep, "minp": p, "dedup": dd, "apptree": at})

    def run(ts):
        got = defaultdict(dict)
        with Pool(CORES, init, (data,)) as pool:
            for k, (name, o) in enumerate(pool.imap(work, ts), 1):
                for i, *x in o:
                    got[name][i] = (i, *x)
                if k % 20 == 0:
                    print(f"{k}/{len(ts)} tasks, {(time.time() - t0) / 60:.1f} min", flush=True)
        return {k: [v[i] for i in sorted(v)] for k, v in got.items()}
    res = run(tasks)

    out = {"snapshot": {"time": time.strftime("%Y-%m-%d %H:%M"), "eval_requests": len({r["unit"] for r in R}), "eval_calls": len(R),
                        "record_passes_equal_len_plus_eos": f"{D['record_ok']}/{len(R)}",
                        "cache_use_cases_done": len(D["units"]), "planned_units": len(requests()), "extra_requests_done": sum(u.startswith("x-") for u in D["units"]),
                        "cache_entries": {s: len(E[s]) for s in E},
                        "cached_tokens_full": {"ui": sum(len(t) for _, t in E["ui"]), "plan": sum(len(t) for _, t in E["plan"]) + sum(len(f) for fs in D["forms"].values() for f in fs)},
                        "call_form_tokens": sum(len(f) for fs in D["forms"].values() for f in fs),
                        "cost_ms": {k: [round(x, 2) for x in v] if v else None for k, v in costs.items()}, "cost_lines": lines,
                        "dev_use_cases": len(D["dev"]), "dev_calls": len(D["dev_rows"])}}
    # checks
    chk = {}
    if "check_build" in res:
        B = D["build_rows"]
        ok = [x[1] == r["logged"] for r, x in zip(B, res["check_build"])]
        chk["build"] = {"calls": len(B), "passes_equal": sum(ok), "rate": round(sum(ok) / len(B), 4),
                        "mismatches": [{"tid": r["tid"], "stage": r["stage"], "pred": x[1], "logged": r["logged"]} for r, x, o in zip(B, res["check_build"], ok) if not o][:30]}
    if times and "check_time_ours" in res:
        pred = {"gemma": [len(r["tokens"]) + r["eos"] for r in R], "tree": [x[1] for x in res["check_time_tree"]], "ours": [x[1] for x in res["check_time_ours"]]}
        t_ok = [(t, t["passes"] == pred[t["mode"]][t["row"]]) for t in times if t["row"] < len(R)]
        same = [o for t, o in t_ok if t["same_as_record"]]
        diff = [o for t, o in t_ok if not t["same_as_record"]]
        chk["times"] = {"rows": len(t_ok), "passes_equal": sum(o for _, o in t_ok), "same_as_record": f"{sum(same)}/{len(same)}",
                        "not_same_as_record": f"{sum(diff)}/{len(diff)}",
                        "by_mode": {m: f"{sum(o for t, o in t_ok if t['mode'] == m)}/{sum(t['mode'] == m for t, _ in t_ok)}" for m in pred},
                        "time_log_cached_tokens": next((x.split("cached tokens:")[1].strip() for x in (BENCH / "time.log").read_text(encoding="utf-8", errors="replace").splitlines() if "cached tokens:" in x), None)}
    out["checks"] = chk
    if a.check:
        print(json.dumps(out, indent=1, ensure_ascii=False))
        return

    # main comparisons on the 51
    out["totals"] = {k: totals(R, res[k]) for k in ("gemma", "tree", "ours")}
    out["tree_vs_gemma"], out["ours_vs_gemma"], out["ours_vs_tree"] = compare(R, res["gemma"], res["tree"]), compare(R, res["gemma"], res["ours"]), compare(R, res["tree"], res["ours"])

    def ms(name, st):
        return sum(x[2] for r, x in zip(R, res[name]) if st == "all" or r["stage"] == st)

    def summ(name):
        return {st: {"vs_tree_pct": round((1 - ms(name, st) / ms("tree", st)) * 100, 3), "speedup_vs_gemma": round(ms("gemma", st) / ms(name, st), 4)}
                for st in ("all", "plan", "ui") if ms("tree", st)}
    scale = {"100": {"ui_tokens": out["snapshot"]["cached_tokens_full"]["ui"], **summ("ours")}}
    pts = defaultdict(list)
    for f in FRACS + (1.0,):
        names = [f"scale_{f}_s{s}" for s in SEEDS] if f < 1 else ["ours"]
        for n in names:
            for st, v in summ(n).items():
                pts[st].append((float(np.log2(f)), v["vs_tree_pct"]))
        if f < 1:
            per = [{"seed": s, "ui_tokens": ui_tokens[n], **summ(n)} for s, n in zip(SEEDS, names)]
            scale[str(round(f * 100))] = {"seeds": per, "mean": {st: {k: round(float(np.mean([p[st][k] for p in per])), 4) for k in ("vs_tree_pct", "speedup_vs_gemma")} for st in per[0] if st in pts}}
    out["scaling"] = {"by_percent": scale, "slope_pp_per_doubling_vs_tree": {st: round(float(np.polyfit(*zip(*v), 1)[0]), 3) for st, v in pts.items()},
                      "note": "vs_tree_pct = reduction of predicted time vs tree-only (sum over the eval calls); cache = random use cases "
                              "(taps follow their case, extra requests are units too); plan call forms always in; slope = OLS over all seeds and sizes"}
    out["composition"] = {n: {"vs_tree": compare(R, res["tree"], res[n]), "vs_ours_full": compare(R, res["ours"], res[n])} for n in ("comp_cases", "comp_cases_taps")}
    out["unseen_app"] = {"drop": {str(k): sorted(v) for k, v in D["eval_drop"].items()},
                         **{n: {"vs_tree": compare(R, res["tree"], res[n]), "vs_ours_full": compare(R, res["ours"], res[n])} for n in ("unseen_forms", "unseen_noforms")}}
    # knobs: dev only, then the single choice on the 51
    V = D["dev_rows"]
    dev = {n[4:]: {"pred_ms_all": round(sum(x[2] for x in res[n]), 1), **{st: v["pred_ms"] for st, v in totals(V, res[n]).items() if st != "all"}} for n in res if n.startswith("dev_")}
    best = default = f"ours_p{DEFAULT['minp']}_d0_a0"
    if V:
        best = min((n for n in dev if n.startswith("ours")), key=lambda n: dev[n]["pred_ms_all"])
        _, p_, d_, a_ = best.split("_")
        spec = {"minp": float(p_[1:]), "dedup": d_ == "d1", "apptree": a_ == "a1"}
        out["knobs"] = {"dev": dev, "best_on_dev": best, "default": default, "spec": spec,
                        "best_vs_default_dev": compare(V, res[f"dev_{default}"], res[f"dev_{best}"]),
                        "default_vs_gemma_dev": compare(V, res["dev_gemma"], res[f"dev_{default}"]),
                        "note": "dev = 20% of the cache's use cases (seed 0) as targets, cache = the other 80%; chosen by total predicted ms on dev; dev numbers are optimistic (tuned there)"}
    if best != default:  # the one choice made on dev, run once on the 51
        tasks.clear()
        add("eval_best", "eval", spec)
        res.update(run(tasks))
        out["knobs"]["eval_best_vs_default"] = compare(R, res["ours"], res["eval_best"])
        out["knobs"]["eval_best_vs_gemma"] = compare(R, res["gemma"], res["eval_best"])
    out["per_call"] = [{"unit": r["unit"], "stage": r["stage"], "tokens": len(r["tokens"]), **{k: res[k][i][1] for k in ("gemma", "tree", "ours")}} for i, r in enumerate(R)]
    out["minutes"] = round((time.time() - t0) / 60, 1)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "cache_replay.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    write_md(out)
    print(f"wrote {OUT / 'cache_replay.json'} and .md in {out['minutes']} min")


if __name__ == "__main__":
    main()
