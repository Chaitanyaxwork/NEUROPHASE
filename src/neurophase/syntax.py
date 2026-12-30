"""Segment-aware neural grammar, sparse Markov prediction and information theory."""

from collections import Counter, defaultdict

import numpy as np


def validate_segments(segments, k):
    if k < 2 or not segments:
        raise ValueError("Need K>=2 and nonempty segments")
    for s in segments:
        a = np.asarray(s)
        if a.ndim != 1 or len(a) == 0 or not np.issubdtype(a.dtype, np.integer):
            raise ValueError("Sequences must be nonempty one-dimensional integer arrays")
        if (a < 0).any() or (a >= k).any():
            raise ValueError("State outside alphabet")


def segments_from_labels(labels, mode="clock", peak_indices=None):
    if mode not in ("clock", "jump", "peak"):
        raise ValueError("Unknown sequence mode")
    labels = np.asarray(labels, dtype=int)
    valid = labels >= 0
    edges = np.diff(np.r_[False, valid, False].astype(int))
    result = []
    for a, b in zip(np.where(edges == 1)[0], np.where(edges == -1)[0], strict=True):
        s = labels[a:b]
        if mode == "jump":
            s = s[np.r_[True, np.diff(s) != 0]]
        elif mode == "peak":
            if peak_indices is None:
                raise ValueError("Peak mode requires GFP peak indices")
            p = np.asarray(peak_indices)
            s = labels[p[(p >= a) & (p < b)]]
        if len(s):
            result.append(s.copy())
    return result


def transition_counts(segments, k):
    validate_segments(segments, k)
    counts = np.zeros((k, k), dtype=int)
    for s in segments:
        np.add.at(counts, (s[:-1], s[1:]), 1)
    return counts


def transitions(segments, k, alpha=0.5, jump=False):
    counts = transition_counts(segments, k)
    if jump and np.trace(counts):
        raise ValueError("Jump sequences cannot contain self transitions")
    weights = counts.astype(float) + alpha
    if jump:
        np.fill_diagonal(weights, 0)
    occupancy = np.bincount(np.concatenate(segments), minlength=k).astype(float)
    for i in range(k):
        if weights[i].sum() == 0:
            weights[i] = occupancy
            if jump:
                weights[i, i] = 0
            if weights[i].sum() == 0:
                weights[i] = 1
                if jump:
                    weights[i, i] = 0
    return weights / weights.sum(axis=1, keepdims=True)


def entropy_counts(counts):
    counts = np.asarray(counts, dtype=float)
    if (counts < 0).any() or not np.isfinite(counts).all():
        raise ValueError("Counts must be finite and nonnegative")
    total = counts.sum()
    if total == 0:
        return 0.0
    p = counts[counts > 0] / total
    return float(-np.sum(p * np.log2(p)))


def _rows(segments, order):
    arrays = [
        np.lib.stride_tricks.sliding_window_view(s, order + 1) for s in segments if len(s) > order
    ]
    if not arrays:
        raise ValueError("No segment long enough for requested order")
    return np.concatenate(arrays)


def _entropy_rows(rows):
    if rows.shape[1] == 0:
        return 0.0
    return entropy_counts(np.unique(rows, axis=0, return_counts=True)[1])


def information(segments, order=2):
    if order < 1:
        raise ValueError("Order must be >=1")
    rows = _rows(segments, order)
    h_full = _entropy_rows(rows) - _entropy_rows(rows[:, :-1])
    h_one = _entropy_rows(rows[:, -2:]) - _entropy_rows(rows[:, -2:-1])
    return {
        "order": order,
        "conditional_entropy_bits": float(max(0, h_full)),
        "history_cmi_bits": float(max(0, h_one - h_full)),
        "aligned_words": len(rows),
        "unique_words": len(np.unique(rows, axis=0)),
        "singleton_word_fraction": float(
            np.mean(np.unique(rows, axis=0, return_counts=True)[1] == 1)
        ),
    }


def cmi2(segments, k):
    """Fast I(next;previous-previous | previous), using the same triples."""
    counts = np.zeros(k**3, dtype=int)
    for s in segments:
        if len(s) >= 3:
            counts += np.bincount(s[:-2] * k * k + s[1:-1] * k + s[2:], minlength=k**3)
    if counts.sum() == 0:
        raise ValueError("Need at least one triple")
    c = counts.reshape(k, k, k)
    return max(
        0.0,
        entropy_counts(c.sum(axis=0))
        + entropy_counts(c.sum(axis=2))
        - entropy_counts(c.sum(axis=(0, 2)))
        - entropy_counts(c),
    )


def mutual_information(segments, k, lag=1):
    if lag < 1:
        raise ValueError("lag >=1 required")
    counts = np.zeros((k, k), dtype=int)
    for s in segments:
        np.add.at(counts, (s[:-lag], s[lag:]), 1)
    return max(
        0.0,
        entropy_counts(counts.sum(axis=0))
        + entropy_counts(counts.sum(axis=1))
        - entropy_counts(counts),
    )


def sequence_statistics(segments, k, sfreq):
    validate_segments(segments, k)
    total = sum(map(len, segments))
    occupancy = np.bincount(np.concatenate(segments), minlength=k) / total
    dwell: list[list[float]] = [[] for _ in range(k)]
    for s in segments:
        bounds = np.r_[0, np.flatnonzero(np.diff(s)) + 1, len(s)]
        for a, b in zip(bounds[:-1], bounds[1:], strict=True):
            dwell[s[a]].append((b - a) / sfreq)
    return {
        "occupancy": occupancy.tolist(),
        "duration_s": total / sfreq,
        "occurrence_per_s": [len(d) / (total / sfreq) for d in dwell],
        "mean_dwell_s": [float(np.mean(d)) if d else None for d in dwell],
        "dwell_s": dwell,
        "entropy_bits": entropy_counts(occupancy),
        "transition_counts": transition_counts(segments, k).tolist(),
        "transition_probability": transitions(segments, k).tolist(),
        "recurrence": {
            str(lag): float(
                sum(np.sum(s[:-lag] == s[lag:]) for s in segments if len(s) > lag)
                / max(1, sum(max(0, len(s) - lag) for s in segments))
            )
            for lag in (1, 2, 5, 10)
        },
        "boundary_dwell_censored": True,
    }


class Markov:
    def __init__(self, k, order=1, alpha=0.5):
        if k < 2 or order < 0 or alpha <= 0:
            raise ValueError("Invalid Markov parameters")
        self.k, self.order, self.alpha = k, order, alpha
        self.counts: dict[tuple, np.ndarray] = {}

    def fit(self, segments):
        validate_segments(segments, self.k)
        counts: dict[tuple, np.ndarray] = defaultdict(lambda: np.zeros(self.k, dtype=int))
        for s in segments:
            for t in range(self.order, len(s)):
                context = tuple(s[t - self.order : t]) if self.order else ()
                counts[context][s[t]] += 1
        if not counts:
            raise ValueError("Insufficient training history")
        self.counts = dict(counts)
        return self

    def probability(self, context):
        c = self.counts.get(tuple(context), np.zeros(self.k))
        return (c + self.alpha) / (c.sum() + self.k * self.alpha)

    def evaluate(self, segments, start=None):
        start = max(self.order, start or 0)
        loss, correct = [], []
        for s in segments:
            for t in range(start, len(s)):
                context = s[t - self.order : t] if self.order else ()
                p = self.probability(context)
                loss.append(-np.log2(p[s[t]]))
                correct.append(np.argmax(p) == s[t])
        if not loss:
            raise ValueError("No held-out prediction targets")
        return {
            "order": self.order,
            "log_loss_bits": float(np.mean(loss)),
            "log_likelihood_bits": -float(np.sum(loss)),
            "accuracy": float(np.mean(correct)),
            "n_targets": len(loss),
            "observed_contexts": len(self.counts),
            "full_parameter_count": self.k**self.order * (self.k - 1),
        }

    def posterior_intervals(self, context, seed=2026, samples=2000):
        c = self.counts.get(tuple(context), np.zeros(self.k))
        draws = np.random.default_rng(seed).dirichlet(c + self.alpha, samples)
        return np.quantile(draws, [0.025, 0.975], axis=0)


def compare_orders(train, test, k, max_order=4, alpha=0.5):
    return [
        Markov(k, order, alpha).fit(train).evaluate(test, start=max_order)
        for order in range(max_order + 1)
    ]


def word_frequencies(segments, length):
    return Counter(tuple(row) for row in _rows(segments, length - 1))


def known_process(order=1, n=4000, seed=2026, strength=0.9):
    """Binary process: next copies lag-order state with probability strength."""
    rng = np.random.default_rng(seed)
    s = rng.integers(0, 2, n)
    if order:
        for i in range(order, n):
            s[i] = s[i - order] if rng.random() < strength else 1 - s[i - order]
    return s
