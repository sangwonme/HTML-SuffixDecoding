"""Checks for suffix decoding, without Gemma's weights.  Usage: .venv/bin/python scripts/test_suffix.py
A tiny random model with Gemma 4's real layer code stands in; it tests exactness, not speed or quality."""
import importlib.util
import json
import random
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from genui.suffix import DEPTH, MIN_P, Cache, RequestTree, best_draft  # noqa: E402


def brute(seqs, ctx, cost, own_end):
    """The paper's rule written out directly."""
    best, rate = [], 1 / cost[1]
    for m in range(1, min(DEPTH - 1, len(ctx)) + 1):
        ends = [(s, i + m) for s in seqs for i in range(len(s) - m + 1) if s[i:i + m] == ctx[-m:]]
        if not ends:
            break
        d, p, e = [], 1.0, 1.0
        while m + len(d) < DEPTH:
            nxt = [s[i] for s, i in ends if i < len(s)]
            if not nxt:
                break
            top = max(set(nxt), key=nxt.count)
            if sum(nxt.count(t) == nxt.count(top) for t in set(nxt)) > 1:
                return None  # a tie: either choice is allowed, so do not compare
            p *= nxt.count(top) / (len(ends) + 0.5)
            if p < MIN_P:
                break
            d.append(top); e += p
            if e / cost[len(d) + 1] > rate:
                best, rate = list(d), e / cost[len(d) + 1]
            ends = [(s, i + 1) for s, i in ends if i < len(s) and s[i] == top]
    return best


def test_matching():
    rng, cost, checked, long = random.Random(0), [0] + [15.6 + 0.29 * i for i in range(DEPTH + 1)], 0, 0
    for _ in range(1500):
        words = [[rng.randrange(6) for _ in range(rng.randrange(2, 7))] for _ in range(4)]
        make = lambda n: [t for _ in range(n) for t in rng.choice(words)]
        seqs = [make(rng.randrange(1, 12)) for _ in range(rng.randrange(1, 6))]
        ctx = make(6)
        want = brute(seqs, ctx[-DEPTH:], cost, False)
        if want is not None:
            assert best_draft([Cache(seqs)], ctx, cost) == want, (seqs, ctx, want)
            checked += 1; long += len(want) > 3
        want = brute([ctx], ctx[-DEPTH:], cost, True)
        if want is not None:
            assert best_draft([RequestTree(ctx)], ctx, cost) == want, (ctx, want)
            checked += 1
    assert checked > 500 and long > 50, (checked, long)
    assert best_draft([Cache([])], [1, 2], cost) == [] and best_draft([RequestTree([1])], [1], cost) == []
    print(f"ok  matching equals the rule written out directly ({checked} random cases)")


class Tok:
    eos_token_ids = [0]
    decode = staticmethod(lambda ids: " ".join(map(str, ids)))


def tiny(seed=0):
    import mlx.core as mx
    from mlx_lm.models import gemma4_text as g
    mx.random.seed(seed)
    m = g.Model(g.ModelArgs.from_dict({"model_type": "gemma4_text", "hidden_size": 32, "num_hidden_layers": 6, "intermediate_size": 64, "num_attention_heads": 2,
        "num_key_value_heads": 1, "head_dim": 16, "global_head_dim": 16, "vocab_size": 40, "vocab_size_per_layer_input": 40, "hidden_size_per_layer_input": 8,
        "num_kv_shared_layers": 2, "sliding_window": 16, "sliding_window_pattern": 3, "layer_types": ["sliding_attention", "sliding_attention", "full_attention"] * 2}))
    mx.eval(m.parameters())
    return m


def test_exact():
    """With drafts, good or bad, the output must be exactly the plain output; plain must equal mlx-lm's own greedy output."""
    import mlx.core as mx
    from mlx_lm.generate import generate_step
    from genui.mlx_gemma import Engine
    rng, accepted, rejected, reused = random.Random(1), 0, 0, 0
    for seed in range(6):
        model = tiny(seed)
        plain, spec = Engine(model, Tok), Engine(model, Tok)
        head = [rng.randrange(1, 40) for _ in range(50)]  # longer than the sliding window
        for turn in range(6):
            ids = head + [rng.randrange(1, 40) for _ in range(rng.randrange(1, 30))]
            want, info = plain.generate("ui", ids, 60)
            reused += info["reused_tokens"]
            ref = []
            for (t, _), _i in zip(generate_step(mx.array(ids), model, max_tokens=60), range(60)):
                if int(t) == 0:
                    break
                ref.append(int(t))
            assert want == ref, "plain decoding differs from mlx-lm"
            noise = [[rng.randrange(1, 40) for _ in range(60)] for _ in range(3)]
            for cache in ([], noise, [want], [want[:20] + noise[0]] + noise):  # none, useless, perfect, right then wrong
                spec.caches = {"ui": Cache(cache)}
                got, info = spec.generate("ui", ids, 60, speculate=True)
                assert got == want, f"seed {seed} turn {turn}: drafts changed the output"
                accepted += info["accepted"]; rejected += info["drafted"] - info["accepted"]
            stop = [Tok.decode(want[7:9])]
            assert spec.generate("ui", ids, 60, stop, True)[0] == plain.generate("ui", ids, 60, stop)[0], "stop differs"
    assert accepted > 500 and rejected > 100 and reused > 500, (accepted, rejected, reused)
    plain.banned = spec.banned = want[0]
    a, b = plain.generate("ui", ids, 60)[0], spec.generate("ui", ids, 60, speculate=True)[0]
    assert a == b and want[0] not in a, "banned token"
    print(f"ok  output is identical with and without drafts ({accepted} draft tokens accepted, {rejected} rejected and rolled back)")


def test_cost_and_threads():
    """measure() leaves no trace; the server calls the model from other threads."""
    from genui.mlx_gemma import Engine
    Tok.encode = staticmethod(lambda s: [1 + ord(c) % 39 for c in s])
    e, out = Engine(tiny(), Tok), []
    want = e.generate("ui", list(range(1, 30)), 20)[0]
    e.measure(60, 2)
    assert len(e.cost) == DEPTH + 2 and e.cost[1] > 0 and "measure" not in e.kv
    th = threading.Thread(target=lambda: out.append(e.generate("ui", list(range(1, 30)), 20, speculate=True)[0])); th.start(); th.join()
    assert out == [want], out
    print("ok  cost measurement, other threads")


def test_build():
    """Failed plans and the team's requests stay out of the caches; a stopped run continues."""
    import build_cache
    from genui.stub_model import stub
    todo = build_cache.requests()
    assert len(todo) > 300 and not any(str(i).isdigit() or i.startswith("S") for i, *_ in todo)

    def model(stage, prompt, context):
        bad = stage == "plan" and context["request"] == todo[1][1]
        model.tokens, model.last = [1, 2, 3], {"hit_max": False, "total_ms": 1.0}
        return "nonsense" if bad else stub(stage, prompt, context)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        build_cache.build(model, todo[:2], tmp); build_cache.build(model, todo[:4], tmp)
        read = lambda n: [json.loads(x) for x in (tmp / n).read_text(encoding="utf-8").splitlines()]
        assert [x["id"] for x in read("done.jsonl")] == [i for i, *_ in todo[:4]]
        assert [x["id"] for x in read("plan.jsonl") if "/" not in x["id"]] == [i for k, (i, *_) in enumerate(todo[:4]) if k != 1]
        assert {x["id"] for x in read("ui.jsonl") if "/" not in x["id"]} == {i for k, (i, *_) in enumerate(todo[:4]) if k != 1}
    print("ok  cache building")


if __name__ == "__main__":
    test_matching()
    test_build()
    if importlib.util.find_spec("mlx") is None:  # the engine tests use a tiny MLX model (Apple Silicon only)
        print("skip  engine tests: no mlx")
    else:
        test_exact()
        test_cost_and_threads()
