"""First-order parametric-bootstrap null; shuffling is demonstration only."""

import numpy as np
from scipy.stats import beta

from neurophase.syntax import cmi2, transition_counts, transitions, validate_segments


def simulate_matrix(matrix, initial, n, count, rng):
    matrix, initial = np.asarray(matrix), np.asarray(initial)
    k = len(initial)
    if n < 1 or count < 1 or matrix.shape != (k, k):
        raise ValueError("Invalid simulation dimensions")
    if (
        (matrix < 0).any()
        or not np.allclose(matrix.sum(axis=1), 1)
        or not np.isclose(initial.sum(), 1)
    ):
        raise ValueError("Invalid probabilities")
    out = np.empty((count, n), dtype=np.int64)
    out[:, 0] = rng.choice(k, count, p=initial)
    cumulative = np.cumsum(matrix, axis=1)
    cumulative[:, -1] = 1.0
    for t in range(1, n):
        u = rng.random(count)
        out[:, t] = (u[:, None] >= cumulative[out[:, t - 1]]).sum(axis=1)
    return out


def surrogate_test(
    segments, k, count=1000, seed=2026, method="markov", jump=False, batch_size=100, checkpoint=None
):
    validate_segments(segments, k)
    if count < 19 or method not in ("markov", "shuffle"):
        raise ValueError("Need >=19 surrogates and a supported method")
    if type(batch_size) is not int or not 1 <= batch_size <= 1000:
        raise ValueError("batch_size must be 1..1000")
    matrix = transitions(segments, k, alpha=0, jump=jump)
    occupancy = np.bincount(np.concatenate(segments), minlength=k).astype(float)
    occupancy /= occupancy.sum()
    rng = np.random.default_rng(seed)
    observed = cmi2(segments, k)
    null: list[float] = []
    # Batch limits memory while retaining reproducible seeded execution.
    for offset in range(0, count, batch_size):
        if checkpoint:
            checkpoint(offset / count)
        size = min(batch_size, count - offset)
        if method == "markov":
            generated = [simulate_matrix(matrix, occupancy, len(s), size, rng) for s in segments]
        else:
            generated = [np.stack([rng.permutation(s) for _ in range(size)]) for s in segments]
        null.extend(cmi2([g[i] for g in generated], k) for i in range(size))
    null_array = np.asarray(null)
    exceed = int(np.sum(null_array >= observed - 1e-14))
    p = (1 + exceed) / (count + 1)
    lower = 0.0 if exceed == 0 else float(beta.ppf(0.025, exceed, count - exceed + 1))
    upper = 1.0 if exceed == count else float(beta.ppf(0.975, exceed + 1, count - exceed))
    return {
        "method": method,
        "jump": jump,
        "count": count,
        "seed": seed,
        "observed_cmi_bits": observed,
        "null": null,
        "null_mean_bits": float(null_array.mean()),
        "null_interval_95": np.quantile(null_array, [0.025, 0.975]).tolist(),
        "effect_bits": float(observed - null_array.mean()),
        "p_value": p,
        "monte_carlo_tail_probability_ci": [lower, upper],
        "transition_matrix": matrix.tolist(),
        "initial_occupancy": occupancy.tolist(),
        "empty_transition_rows": [
            i for i, row in enumerate(transition_counts(segments, k)) if row.sum() == 0
        ],
        "interpretation": "Approximate fitted stationary first-order null"
        if method == "markov"
        else "Demonstration only: destroys first-order dependencies",
        "confirmatory_resolution": count >= 1000,
    }
