"""Uniform exact transition-count conditioning for short sequences only.

Dynamic programming counts distinct vertex sequences, not labelled Euler edges.
A hard state budget fails closed rather than returning a biased random walk.
"""

import random
from functools import lru_cache

import numpy as np

from neurophase.syntax import transition_counts, validate_segments


def exact_transition_surrogates(sequence, k, count=1000, seed=2026, max_states=100000):
    validate_segments([sequence], k)
    sequence = np.asarray(sequence, dtype=int)
    if len(sequence) > 32 or len(sequence) < 2 or not 1 <= count <= 10000:
        raise ValueError("Exact conditional sampler supports 2..32 samples and 1..10000 draws")
    initial = tuple(int(v) for v in transition_counts([sequence], k).ravel())
    start, end = int(sequence[0]), int(sequence[-1])
    visited = 0

    @lru_cache(maxsize=None)
    def completions(current, remaining):
        nonlocal visited
        visited += 1
        if visited > max_states:
            raise ValueError("Exact DP state budget exceeded; no approximate fallback")
        if not any(remaining):
            return int(current == end)
        total = 0
        for nxt in range(k):
            index = current * k + nxt
            if remaining[index]:
                updated = list(remaining)
                updated[index] -= 1
                total += completions(nxt, tuple(updated))
        return total

    total = completions(start, initial)
    rng = random.Random(seed)
    output = []
    for _ in range(count):
        current, remaining = start, initial
        path = [start]
        while any(remaining):
            draw = rng.randrange(completions(current, remaining))
            for nxt in range(k):
                index = current * k + nxt
                if not remaining[index]:
                    continue
                updated = list(remaining)
                updated[index] -= 1
                remaining_next = tuple(updated)
                weight = completions(nxt, remaining_next)
                if draw < weight:
                    current, remaining = nxt, remaining_next
                    path.append(nxt)
                    break
                draw -= weight
        output.append(path)
    return np.asarray(output), {
        "distinct_sequences": total,
        "dp_states": visited,
        "preserves": "length, start/end, transition counts, occupancy",
        "scope": "Uniform conditional first-order null for short sequences; not arbitrary word preservation",
    }
