"""Participant-level inference, explicitly paired and multiplicity-aware."""

import itertools

import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests


def adjust(p_values, method="holm"):
    p = np.asarray(p_values, dtype=float)
    if p.ndim != 1 or not len(p) or not np.isfinite(p).all() or ((p < 0) | (p > 1)).any():
        raise ValueError("Expected finite p-values in [0,1]")
    if method not in ("holm", "fdr_bh"):
        raise ValueError("Supported corrections: holm, fdr_bh")
    return multipletests(p, method=method)[1]


def bootstrap_mean(values, seed=2026, count=2000):
    values = np.asarray(values, dtype=float)
    if len(values) < 2 or not np.isfinite(values).all() or count < 100:
        raise ValueError("Need >=2 finite participant values and >=100 resamples")
    rng = np.random.default_rng(seed)
    draws = rng.choice(values, size=(count, len(values)), replace=True).mean(axis=1)
    return np.quantile(draws, [0.025, 0.975]).tolist()


def paired_test(a, b, seed=2026, count=10000):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if a.shape != b.shape or a.ndim != 1 or len(a) < 2 or not np.isfinite(a - b).all():
        raise ValueError("Need at least two complete finite participant pairs")
    diff = a - b
    observed = abs(diff.mean())
    if len(diff) <= 16:
        null = np.array(
            [abs(np.mean(diff * signs)) for signs in itertools.product((-1, 1), repeat=len(diff))]
        )
        p = float(np.mean(null >= observed - 1e-14))
        exact = True
    else:
        rng = np.random.default_rng(seed)
        null = np.abs((rng.choice([-1, 1], (count, len(diff))) * diff).mean(axis=1))
        p = float((1 + np.sum(null >= observed - 1e-14)) / (count + 1))
        exact = False
    sd = float(np.std(diff, ddof=1))
    return {
        "n_participants": len(diff),
        "mean_difference": float(diff.mean()),
        "cohen_dz": float(diff.mean() / sd) if sd > 0 else None,
        "bootstrap_ci_95": bootstrap_mean(diff, seed),
        "p_value": p,
        "exact_sign_flip": exact,
        "permutations": len(null),
    }


def compare_participants(frame: pd.DataFrame, a: str, b: str, value="value", seed=2026):
    required = {"subject", "condition", value}
    if not required <= set(frame.columns):
        raise ValueError("Need subject, condition and value columns")
    selected = frame[frame.condition.isin([a, b])]
    if not np.isfinite(selected[value].to_numpy(dtype=float)).all():
        raise ValueError("Nonfinite participant outcome; exclude explicitly before comparison")
    # Multiple recordings averaged within subject/condition, never counted as people.
    pivot = selected.groupby(["subject", "condition"])[value].mean().unstack()
    if not {a, b} <= set(pivot.columns):
        raise ValueError("Both conditions required")
    complete = pivot[[a, b]].dropna()
    result = paired_test(complete[a], complete[b], seed)
    return {
        **result,
        "condition_a": a,
        "condition_b": b,
        "included_subjects": complete.index.astype(str).tolist(),
        "excluded_missing_pairs": pivot.index.difference(complete.index).astype(str).tolist(),
        "recordings_per_subject_condition": selected.groupby(["subject", "condition"])
        .size()
        .to_dict()
        .__str__(),
    }
