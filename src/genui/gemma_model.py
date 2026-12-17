"""Local Gemma 4 for the agent: gemma(stage, prompt, context) -> text. Plain greedy decoding, no speculative decoding yet.

Same setup as scripts/poc_rnsd.py: E4B, NF4, bf16 compute, SDPA. Set GENUI_MODEL to use another folder.
To add suffix decoding, replace _generate(); it gets the stage, so each stage can use its own cache.
"""
from __future__ import annotations

import atexit
import os
import time
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GPU_BUSY = ROOT.parent / ".gpu_busy"
MODEL = Path(os.environ.get("GENUI_MODEL", ROOT / "models" / "gemma-4-E4B-it-qat-q4_0-unquantized"))
MAX_NEW = {"apps": 24, "plan": 400, "ui": 1500}
STOP = {"apps": ["\n\n"], "plan": ["\n\n", "\n```"], "ui": ["</section>"]}  # nothing useful comes after these
# The answer's first characters are given. Without them E4B writes a long "thought" first, even with thinking turned off.
# THOUGHT is never allowed, because it sometimes starts one later as well.
THOUGHT = "<|channel>"
START = {"apps": "Apps:", "plan": "r1 =", "ui": "<section>"}


def chat(tok, stage: str, prompt: str) -> str:
    return tok.apply_chat_template([{"role": "user", "content": prompt}], add_generation_prompt=True, tokenize=False) + START[stage]


@lru_cache(maxsize=None)
def load():
    """Load once. Holds ../.gpu_busy until the process ends, so nobody else starts GPU work (AGENTS.md)."""
    import psutil
    import torch
    import transformers
    free = psutil.virtual_memory().available / 2**30
    if free < 8:
        raise SystemExit(f"free RAM {free:.1f} GB < 8 GB; not loading the model")
    if not torch.cuda.is_available():
        raise SystemExit("no CUDA GPU here; run this on the RTX 4070 PC")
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
    for stage in STOP:  # warm up the kernels; not logged
        _generate(tok, model, stage, "Hello", 16)
    return tok, model


def _generate(tok, model, stage: str, prompt: str, max_new: int):
    import torch
    from transformers.generation.streamers import BaseStreamer

    class First(BaseStreamer):
        calls, at = 0, None

        def put(self, value):  # the first call is the prompt, the second the first new token
            self.calls += 1
            if self.calls == 2:
                self.at = time.perf_counter()

        def end(self):
            pass

    enc = tok(chat(tok, stage, prompt), add_special_tokens=False, return_tensors="pt").to(model.device)
    first, n = First(), enc["input_ids"].shape[1]
    sync = torch.cuda.synchronize if torch.cuda.is_available() else (lambda: None)
    sync()
    t = time.perf_counter()
    with torch.inference_mode():
        out = model.generate(**enc, max_new_tokens=max_new, do_sample=False, suppress_tokens=[tok.convert_tokens_to_ids(THOUGHT)], stop_strings=STOP[stage], tokenizer=tok, streamer=first)
    sync()
    end, ids = time.perf_counter(), out[0, n:]
    return tok.decode(ids, skip_special_tokens=True), {
        "prompt_tokens": n, "new_tokens": len(ids), "first_token_ms": round((first.at - t) * 1000, 1),
        "total_ms": round((end - t) * 1000, 1), "hit_max": len(ids) >= max_new}, ids.tolist()


def gemma(stage: str, prompt: str, context: dict) -> str:
    """context holds the stub's inputs and is ignored on purpose: the model may only see the prompt."""
    tok, model = load()
    text, gemma.last, gemma.tokens = _generate(tok, model, stage, prompt, MAX_NEW[stage])
    return START[stage] + text


gemma.load, gemma.last, gemma.tokens = load, None, None  # tokens: for scripts/build_cache.py
