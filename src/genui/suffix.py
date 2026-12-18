"""Suffix matching and draft length of the paper (sections 3.1 to 3.3), for any token sequences: screens or API plans.

A tree holds token paths of up to DEPTH tokens with counts. Cache is fixed (earlier outputs of the model);
RequestTree is the current prompt plus the output so far and grows. best_draft() tries every suffix length in
every tree, follows the most frequent path with p_i = prod n_j/(N_j+0.5) until p < MIN_P, and returns the path and
length that maximize E(k)/C(k+1). It returns [] when an ordinary one-token step is the fastest choice.
"""
from __future__ import annotations

from collections import Counter

import numpy as np

DEPTH, MIN_P = 24, 0.2


class Cache:
    """All suffixes of the cached outputs, sorted, so each tree node is one range of rows."""

    def __init__(self, seqs):
        rows = []
        for s in seqs:
            a = np.full(len(s) + DEPTH, -1, np.int64)  # int64: searchsorted on int32 casts the column every time (50x slower)
            a[:len(s)] = s
            rows.append(np.lib.stride_tricks.sliding_window_view(a, DEPTH)[:len(s)])
        w = np.concatenate(rows) if rows else np.zeros((0, DEPTH), np.int64)
        self.w = w[np.lexsort(w.T[::-1])]
        self.best = {}

    def matches(self, ctx):
        """(m, node) for every suffix of ctx that occurs; node = (lo, hi, depth)"""
        for m in range(1, min(DEPTH - 1, len(ctx)) + 1):
            lo, hi = 0, len(self.w)
            for d, t in enumerate(ctx[-m:]):
                col = self.w[lo:hi, d]
                lo, hi = lo + int(np.searchsorted(col, t, "left")), lo + int(np.searchsorted(col, t, "right"))
            if lo == hi:
                return  # a longer suffix cannot occur either
            yield m, (lo, hi, m)

    def top(self, node):
        """most frequent next token, its count, visits to this node, next node"""
        if node not in self.best:
            lo, hi, d = node
            toks, first, n = np.unique(self.w[lo:hi, d], return_index=True, return_counts=True)
            n[toks < 0] = 0  # an output ended here
            i = int(n.argmax())
            self.best[node] = (int(toks[i]), int(n[i]), hi - lo, (lo + int(first[i]), lo + int(first[i] + n[i]), d + 1))
        return self.best[node]


class RequestTree:
    def __init__(self, tokens=()):
        self.t, self.after = [], {}
        self.extend(tokens)

    def extend(self, tokens):
        for x in tokens:
            self.t.append(x)
            self.after.setdefault(x, []).append(len(self.t))

    def matches(self, ctx):
        """ctx must be the end of the tokens added so far; node = positions that follow the suffix"""
        t, pos = self.t, self.after.get(ctx[-1], [])
        for m in range(1, min(DEPTH - 1, len(ctx)) + 1):
            if len(pos) < 2:
                return  # only the current end itself
            yield m, pos
            if m < len(ctx):
                pos = [p for p in pos if p > m and t[p - m - 1] == ctx[-m - 1]]

    def top(self, pos):
        t = self.t
        nxt = [t[p] for p in reversed(pos) if p < len(t)]  # newest first, so it wins ties
        if not nxt:
            return -1, 0, len(pos), []
        tok, n = Counter(nxt).most_common(1)[0]
        return tok, n, len(pos), [p + 1 for p in pos if p < len(t) and t[p] == tok]


def best_draft(trees, ctx, cost):
    """cost[n] = time of one forward pass over n tokens, n = 1..DEPTH"""
    ctx = ctx[-DEPTH:]
    best, rate = [], 1 / cost[1]
    for tree in trees:
        for m, node in tree.matches(ctx):
            draft, p, expected = [], 1.0, 1.0
            while m + len(draft) < DEPTH:
                tok, n, total, node = tree.top(node)
                p *= n / (total + 0.5)
                if p < MIN_P:
                    break
                draft.append(tok)
                expected += p
                if expected / cost[len(draft) + 1] > rate:
                    best, rate = list(draft), expected / cost[len(draft) + 1]
    return best
