"""Gemma 4 E4B on a CUDA GPU (transformers, NF4, greedy), with and without suffix decoding: model(stage, prompt, context) -> text.

  gemma   plain greedy decoding, one token per forward pass
  tree    drafts from the request tree only (ablation)
  ours    drafts from the request tree and the cache of this stage (runs/cache/<stage>.jsonl)
All three run the same loop and reuse the unchanged beginning of the prompt, so a comparison isolates the drafts.
Use: --model genui.gemma_model:ours. GENUI_MODEL = model folder. Same engine for Apple Silicon: mlx_gemma.py.
"""
from __future__ import annotations

import atexit
import json
import os
import time
from functools import lru_cache, partial
from pathlib import Path

from . import plan
from .suffix import DEPTH, Cache, RequestTree, best_draft

ROOT = Path(__file__).resolve().parents[2]
GPU_BUSY = ROOT.parent / ".gpu_busy"
MODEL = Path(os.environ.get("GENUI_MODEL", ROOT / "models" / "gemma-4-E4B-it-qat-q4_0-unquantized"))
CACHE_DIR = ROOT / "runs" / "cache"
CHUNK = 512
MAX_NEW = {"apps": 24, "plan": 400, "ui": 800}  # screens are short since the prompt has examples (2026-12-18)
STOP = {"apps": ["\n\n"], "plan": ["\n\n", "\n```"], "ui": ["</section>"]}  # nothing useful comes after these
# The answer's first characters are given. Without them E4B writes a long "thought" first, even with thinking turned off.
# THOUGHT is never allowed, because it sometimes starts one later as well.
THOUGHT = "<|channel>"
START = {"apps": "Apps:", "plan": "r1 =", "ui": "<section>"}


def chat(tok, stage: str, prompt: str) -> str:
    return tok.apply_chat_template([{"role": "user", "content": prompt}], add_generation_prompt=True, tokenize=False) + START[stage]


def load_cache(stage: str, tok) -> Cache:
    """Earlier outputs of this stage; for plans also the call form of every function. tok: a Hugging Face tokenizer."""
    p = CACHE_DIR / f"{stage}.jsonl"
    seqs = [json.loads(x)["tokens"] for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []
    if stage == "plan":
        def encode(text):
            e = tok(text, return_offsets_mapping=True, add_special_tokens=False)
            return e["input_ids"], e["offset_mapping"]
        seqs += plan.call_forms(encode)
    return Cache(seqs)


class Engine:
    """Static KV cache per stage and one CUDA graph per pass length (1..DEPTH+1). A graph replays the whole forward pass
    with one launch; run eagerly, Windows spends about four times the GPU time launching kernels (C(1) 147 ms -> 28 ms).
    All layers keep full length, so going back is only moving the write position; the model still limits its
    sliding-window layers through the mask."""

    def __init__(self, model, tok, caches=None):
        import torch
        self.model, self.tok = model, tok
        eos = model.generation_config.eos_token_id
        self.eos = set(eos if isinstance(eos, list) else [eos]) | {tok.eos_token_id}
        tc = model.config.get_text_config()
        self.layers = tc.num_hidden_layers - tc.num_kv_shared_layers  # the shared layers reuse these layers' keys and values
        self.kv, self.held, self.graphs = {}, {}, {}  # per stage: KV cache, the tokens in it, graphs by pass length
        self.caches = caches or {}
        self.cost = [0.0] + [1.0] * (DEPTH + 1)  # replaced by measure()
        self.banned = tok.convert_tokens_to_ids(THOUGHT)

    def reload_caches(self):
        self.caches = {s: load_cache(s, self.tok) for s in ("plan", "ui")}

    def reserve(self, stage, need):
        """Make the stage's KV cache hold at least need tokens; a bigger one gets new graphs (about 10 s)."""
        import torch
        from transformers.cache_utils import Cache, StaticLayer
        if stage in self.kv and self.kv[stage].layers[0].max_cache_len >= need:
            return
        self.kv.pop(stage, None); self.graphs.pop(stage, None)
        torch.cuda.empty_cache()
        kv = self.kv[stage] = Cache(layers=[StaticLayer(max_cache_len=-(-need // 2048) * 2048) for _ in range(self.layers)])
        self.held[stage], self.graphs[stage] = [], {}
        side, pool = torch.cuda.Stream(), torch.cuda.graph_pool_handle()  # a stage's graphs share memory; a new size frees the old
        for q in range(1, DEPTH + 2):
            inp = torch.zeros((1, q), dtype=torch.long, device=0)
            side.wait_stream(torch.cuda.current_stream())
            with torch.cuda.stream(side), torch.inference_mode():  # warm up outside the graph
                self._at(stage, 0)
                self.model(input_ids=inp, past_key_values=kv, use_cache=True)
            torch.cuda.current_stream().wait_stream(side)
            graph = torch.cuda.CUDAGraph()
            self._at(stage, 0)
            with torch.inference_mode(), torch.cuda.graph(graph, pool=pool):
                logits = self.model(input_ids=inp, past_key_values=kv, use_cache=True).logits[0]
                logits[:, self.banned] = -float("inf")
                out = logits.argmax(-1)
            self.graphs[stage][q] = graph, inp, out

    def _at(self, stage, pos):
        """Next write position of the stage's KV cache."""
        import torch
        with torch.inference_mode():
            for layer in self.kv[stage].layers:
                layer.cumulative_length.fill_(pos)

    def forward(self, stage, tokens):
        """Greedy next token after each of the given tokens, which follow the stage's held tokens."""
        import torch
        graph, inp, out = self.graphs[stage][len(tokens)]
        self._at(stage, len(self.held[stage]))
        inp.copy_(torch.tensor([tokens]))
        graph.replay()
        return out.tolist()

    def prefill(self, stage, ids):
        """Make the KV cache hold ids[:-1], keeping what it already shares with them; returns the reused count."""
        import torch
        held, same = self.held[stage], 0
        while same < min(len(held), len(ids) - 1) and held[same] == ids[same]:
            same += 1
        self._at(stage, same)
        with torch.inference_mode():
            for i in range(same, len(ids) - 1, CHUNK):
                self.model(input_ids=torch.tensor([ids[i:min(i + CHUNK, len(ids) - 1)]], device=0), past_key_values=self.kv[stage], use_cache=True, logits_to_keep=1)
        self.held[stage] = list(ids[:-1])
        return same

    def generate(self, stage, ids, max_new, stop=(), mode="ours", on_pass=None):
        import torch
        self.reserve(stage, len(ids) + max_new + DEPTH + 1)
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        reused = self.prefill(stage, ids)
        held, out, first, passes, drafted, accepted, t_draft = self.held[stage], [], None, 0, 0, 0, 0.0
        tree = RequestTree(ids) if mode != "gemma" else None
        trees = [tree] + ([self.caches[stage]] if mode == "ours" and stage in self.caches else [])
        last, done = ids[-1], False
        while not done:
            td = time.perf_counter()
            draft = best_draft(trees, tree.t[-DEPTH:], self.cost)[:max_new - len(out) - 1] if tree else []
            t_draft += time.perf_counter() - td
            pred = self.forward(stage, [last] + draft)
            passes += 1
            first = first or time.perf_counter()
            a = 0
            while a < len(draft) and draft[a] == pred[a]:
                a += 1
            held += [last] + draft[:a]  # what was written after these is overwritten by the next pass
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
            if tree:
                tree.extend(new)
            last = new[-1]
            if on_pass:
                on_pass(out)
        end = time.perf_counter()
        return out, {"prompt_tokens": len(ids), "reused_tokens": reused, "new_tokens": len(out), "first_token_ms": round((first - t0) * 1000, 1),
                     "total_ms": round((end - t0) * 1000, 1), "draft_ms": round(t_draft * 1000, 1), "hit_max": len(out) >= max_new,
                     "passes": passes, "drafted": drafted, "accepted": accepted}

    def measure(self, context=1500, reps=7, stage="ui"):
        """C(n): median time of one pass over n tokens after a prompt of typical length."""
        import numpy as np
        ids = (self.tok.encode("Seoul weekend plan with friends. ", add_special_tokens=False) * context)[:context]
        self.reserve(stage, context + DEPTH + 1)
        self.prefill(stage, ids)
        points = [1, 2, 4, 8, 12, 16, 20, DEPTH]
        times = []
        for n in points:
            ts = []
            for _ in range(reps):
                t = time.perf_counter(); self.forward(stage, ids[:n]); ts.append(time.perf_counter() - t)
            times.append(float(np.median(ts)) * 1000)
        self.cost = [0.0] + np.maximum.accumulate(np.interp(range(1, DEPTH + 2), points, times)).tolist()
        self.held[stage] = []
        return dict(zip(points, (round(t, 1) for t in times)))


@lru_cache(maxsize=None)
def load() -> Engine:
    """Load once. Holds ../.gpu_busy until the process ends, so nobody else starts GPU work (AGENTS.md)."""
    import psutil
    import torch
    import transformers
    free = psutil.virtual_memory().available / 2**30
    if free < 8:
        raise SystemExit(f"free RAM {free:.1f} GB < 8 GB; not loading the model")
    if not torch.cuda.is_available():
        raise SystemExit("no CUDA GPU here; on a Mac use mlx_gemma.py")
    try:
        GPU_BUSY.open("x").close()
    except FileExistsError:
        raise SystemExit(f"{GPU_BUSY} exists: another GPU job is running (or one was killed; check before deleting it)") from None
    atexit.register(GPU_BUSY.unlink, missing_ok=True)
    tok = transformers.AutoTokenizer.from_pretrained(MODEL)
    model = transformers.AutoModelForCausalLM.from_pretrained(
        MODEL, dtype=torch.bfloat16, device_map={"": 0},
        quantization_config=transformers.BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16),
        attn_implementation={"text_config": "sdpa", "vision_config": "sdpa", "audio_config": "eager"}).eval()
    for name in ("vision_tower", "audio_tower", "embed_vision", "embed_audio"):  # text only
        setattr(model.model, name, None)
    torch.cuda.empty_cache()
    # Past the card's memory, Windows silently moves GPU memory into system RAM (sysmem fallback): 19 GB of RAM and slow
    # passes in one cache build. Fail with an out-of-memory error instead.
    torch.cuda.set_per_process_memory_fraction(0.93)
    engine = Engine(model, tok)
    engine.reload_caches()
    for stage, need in {"apps": 2048, "plan": 4096, "ui": 4096}.items():  # typical prompt + answer; reserve() grows them when needed
        engine.reserve(stage, need)
    engine.generate("apps", tok.encode("Hello", add_special_tokens=False), 8)  # warm up
    print("forward pass, ms by tokens:", engine.measure(), "| cached tokens:", {s: len(c.w) for s, c in engine.caches.items()}, flush=True)
    return engine


def _ask(fn, mode, stage, prompt, context):
    """context holds the stub's inputs and is ignored on purpose: the model may only see the prompt.
    Only context["partial"] is used, to show the screen while it is written."""
    e, partial_ = load(), context.get("partial")
    ids = e.tok(chat(e.tok, stage, prompt), add_special_tokens=False)["input_ids"]
    tokens, info = e.generate(stage, ids, MAX_NEW[stage], STOP[stage], mode,
                              partial_ and (lambda out: partial_(START[stage] + e.tok.decode(out))))
    me = globals()[fn]
    me.last, me.tokens = info, tokens
    return START[stage] + e.tok.decode(tokens, skip_special_tokens=True)


gemma, tree, ours = (partial(_ask, n, n) for n in ("gemma", "tree", "ours"))
for _f in (gemma, tree, ours):
    _f.load, _f.last, _f.tokens = load, None, None  # tokens: for scripts/build_cache.py
