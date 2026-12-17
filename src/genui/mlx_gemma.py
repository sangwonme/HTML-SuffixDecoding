"""Gemma 4 E4B on Apple Silicon (MLX), with and without suffix decoding.

  gemma   plain greedy decoding
  ours    the same model with drafts from the request tree and the cache of this stage (runs/cache/<stage>.jsonl)
Both reuse the unchanged beginning of the prompt, so the comparison isolates the drafts.
Use: --model genui.mlx_gemma:ours   (run with .venv/bin/python). GENUI_MODEL = model folder.
"""
from __future__ import annotations

import atexit
import json
import os
import time
from functools import lru_cache, partial
from pathlib import Path

import mlx.core as mx
import numpy as np

from . import plan
from .gemma_model import GPU_BUSY, MAX_NEW, ROOT, START, STOP, THOUGHT, chat
from .suffix import DEPTH, Cache, RequestTree, best_draft

MODEL = Path(os.environ.get("GENUI_MODEL", ROOT / "models" / "gemma-4-e4b-it-4bit"))
CACHE_DIR = ROOT / "runs" / "cache"
CHUNK = 512


def load_cache(stage: str, tok) -> Cache:
    """Earlier outputs of this stage; for plans also the call form of every function."""
    p = CACHE_DIR / f"{stage}.jsonl"
    seqs = [json.loads(x)["tokens"] for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []
    if stage == "plan":
        def encode(text):
            e = tok._tokenizer(text, return_offsets_mapping=True, add_special_tokens=False)
            return e["input_ids"], e["offset_mapping"]
        seqs += plan.call_forms(encode)
    return Cache(seqs)


class Engine:
    def __init__(self, model, tok, caches=None):
        self.model, self.tok = model, tok
        self.eos = set(tok.eos_token_ids)
        self.kv, self.held = {}, {}  # per stage: KV cache and the tokens in it
        self.caches = caches or {}
        self.cost = [0.0] + [1.0] * (DEPTH + 1)  # replaced by measure()
        self.banned = None  # token the model may never write

    def new_kv(self):
        """Full-length caches for all layers. Gemma 4's rotating caches cannot undo rejected drafts;
        the model still limits its sliding-window layers through the mask."""
        from mlx_lm.models.cache import KVCache, make_prompt_cache
        return [KVCache() for _ in make_prompt_cache(self.model)]

    def forward(self, kv, tokens):
        """Greedy next token after each of the given tokens."""
        logits = self.model(mx.array([tokens]), cache=kv)[0]
        if self.banned is not None:
            logits[:, self.banned] = -mx.inf
        return mx.argmax(logits, axis=-1).tolist()

    def prefill(self, stage, ids):
        """Make the KV cache hold ids[:-1], keeping what it already shares with them; returns (kv, reused)."""
        kv, held = self.kv.setdefault(stage, self.new_kv()), self.held.get(stage, [])
        same = 0
        while same < min(len(held), len(ids) - 1) and held[same] == ids[same]:
            same += 1
        for c in kv:
            c.trim(len(held) - same)
        for i in range(same, len(ids) - 1, CHUNK):
            self.model(mx.array([ids[i:min(i + CHUNK, len(ids) - 1)]]), cache=kv)
            mx.eval([c.state for c in kv])
        self.held[stage] = list(ids[:-1])
        return kv, same

    def generate(self, stage, ids, max_new, stop=(), speculate=False, on_pass=None):
        t0 = time.perf_counter()
        kv, reused = self.prefill(stage, ids)
        held, out, first, passes, drafted, accepted = self.held[stage], [], None, 0, 0, 0
        tree = RequestTree(ids) if speculate else None
        trees = [tree] + ([self.caches[stage]] if stage in self.caches else [])
        last, done = ids[-1], False
        while not done:
            draft = best_draft(trees, tree.t[-DEPTH:], self.cost)[:max_new - len(out) - 1] if speculate else []
            pred = self.forward(kv, [last] + draft)
            passes += 1
            first = first or time.perf_counter()
            a = 0
            while a < len(draft) and draft[a] == pred[a]:
                a += 1
            for c in kv:
                c.trim(len(draft) - a)
            held += [last] + draft[:a]
            drafted += len(draft); accepted += a
            new = draft[:a] + [pred[a]]
            for x in new:  # one by one, so it ends exactly where plain decoding ends
                if x in self.eos:
                    done = True
                    break
                out.append(x)
                if len(out) >= max_new or (stop and any(s in self.tok.decode(out[-16:]) for s in stop)):
                    done = True
                    break
            if speculate:
                tree.extend(new)
            last = new[-1]
            if on_pass:
                on_pass(out)
        end = time.perf_counter()
        return out, {"prompt_tokens": len(ids), "reused_tokens": reused, "new_tokens": len(out), "first_token_ms": round((first - t0) * 1000, 1),
                     "total_ms": round((end - t0) * 1000, 1), "hit_max": len(out) >= max_new, "passes": passes, "drafted": drafted, "accepted": accepted}

    def measure(self, context=1500, reps=7):
        """C(n): median time of one pass over n tokens after a prompt of typical length."""
        ids = (self.tok.encode("Seoul weekend plan with friends. ") * context)[:context]
        kv, _ = self.prefill("measure", ids)
        points = [1, 2, 4, 8, 12, 16, 20, DEPTH]
        times = []
        for n in points:
            ts = []
            for _ in range(reps):
                t = time.perf_counter(); self.forward(kv, ids[:n]); ts.append(time.perf_counter() - t)
                for c in kv:
                    c.trim(n)
            times.append(float(np.median(ts)) * 1000)
        self.cost = [0.0] + np.maximum.accumulate(np.interp(range(1, DEPTH + 2), points, times)).tolist()
        self.kv.pop("measure"); self.held.pop("measure")
        return dict(zip(points, (round(t, 1) for t in times)))


@lru_cache(maxsize=None)
def load() -> Engine:
    import psutil
    from mlx_lm import load as mlx_load
    free = psutil.virtual_memory().available / 2**30
    need = float(os.environ.get("GENUI_MIN_FREE_GB", 8))  # lower it only when the owner of the computer agrees
    if free < need:
        raise SystemExit(f"free RAM {free:.1f} GB < {need:g} GB; close some apps first (AGENTS.md rule)")
    if not MODEL.exists():
        raise SystemExit(f"no model in {MODEL}")
    try:
        GPU_BUSY.open("x").close()
    except FileExistsError:
        raise SystemExit(f"{GPU_BUSY} exists: another GPU job is running (or one was killed; check before deleting it)") from None
    atexit.register(GPU_BUSY.unlink, missing_ok=True)
    mx.set_cache_limit(2**28)  # MLX keeps freed buffers; without a limit they reached 5.6 GB after eight prompts
    model, tok = mlx_load(str(MODEL))
    engine = Engine(model, tok, {s: load_cache(s, tok) for s in ("plan", "ui")})
    engine.banned = tok.convert_tokens_to_ids(THOUGHT)
    engine.generate("ui", engine.tok.encode("Hello"), 8)
    print("forward pass, ms by tokens:", engine.measure(), "| cached tokens:", {s: len(c.w) for s, c in engine.caches.items()}, flush=True)
    return engine


def _ask(fn, speculate, stage, prompt, context):
    """context holds the stub's inputs and is ignored on purpose: the model may only see the prompt.
    Only context["partial"] is used, to show the screen while it is written."""
    e, partial_ = load(), context.get("partial")
    ids = e.tok.encode(chat(e.tok, stage, prompt), add_special_tokens=False)
    tokens, info = e.generate(stage, ids, MAX_NEW[stage], STOP[stage], speculate,
                              partial_ and (lambda out: partial_(START[stage] + e.tok.decode(out))))
    me = globals()[fn]
    me.last, me.tokens = info, tokens
    return START[stage] + e.tok.decode(tokens)


gemma, ours = partial(_ask, "gemma", False), partial(_ask, "ours", True)
for _f in (gemma, ours):
    _f.load, _f.last, _f.tokens = load, None, None
