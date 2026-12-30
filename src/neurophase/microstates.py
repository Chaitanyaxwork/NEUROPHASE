"""Independent polarity-invariant eigenvector K-means and back-fitting."""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.signal import find_peaks


def centered(x):
    x = np.asarray(x, dtype=float)
    if x.ndim != 2 or not np.isfinite(x).all():
        raise ValueError("Expected finite two-dimensional topographies")
    return x - x.mean(axis=0, keepdims=True)


def gfp(x):
    return np.std(x, axis=0, ddof=0)


def normalize_maps(maps):
    maps = centered(np.asarray(maps).T).T
    norms = np.linalg.norm(maps, axis=1, keepdims=True)
    if np.any(norms < 1e-20):
        raise ValueError("Zero-field template")
    return maps / norms


def peaks(x, sfreq, distance_ms=10.0, clean=None, max_peaks=None, seed=2026, quantile=0.0):
    if not 0 <= quantile < 1 or distance_ms <= 0:
        raise ValueError("Invalid peak selection")
    power = gfp(x)
    valid = np.ones(len(power), dtype=bool) if clean is None else np.asarray(clean, bool)
    if not valid.any():
        raise ValueError("No clean samples")
    found, _ = find_peaks(power, distance=max(1, round(distance_ms * sfreq / 1000)))
    found = found[valid[found] & (power[found] > max(1e-20, np.quantile(power[valid], quantile)))]
    if max_peaks and len(found) > max_peaks:
        found = np.sort(np.random.default_rng(seed).choice(found, max_peaks, replace=False))
    return found


def correlations(maps, x):
    maps = normalize_maps(maps)
    x = centered(x)
    norms = np.linalg.norm(x, axis=0)
    return maps @ x / np.maximum(norms, 1e-30)


def gev(maps, x):
    weights = gfp(x) ** 2
    if weights.sum() == 0:
        return 0.0
    return float(np.sum(weights * np.max(correlations(maps, x) ** 2, axis=0)) / weights.sum())


def align(reference, target):
    if np.shape(reference) != np.shape(target):
        raise ValueError("Template shapes/channel order must agree")
    r, t = normalize_maps(reference), normalize_maps(target)
    sim = np.abs(r @ t.T)
    rows, cols = linear_sum_assignment(-sim)
    matched = t[cols].copy()
    matched *= np.where(np.sum(r * matched, axis=1) >= 0, 1, -1)[:, None]
    gaps = [sim[i, j] - np.max(np.delete(sim[i], j)) for i, j in zip(rows, cols, strict=True)]
    return matched, cols, sim[rows, cols], np.array(gaps)


@dataclass
class ClusterResult:
    maps: np.ndarray
    gev: float
    start_gev: list[float]
    stability: list[float]
    iterations: int
    converged: bool


def cluster(x, k=4, n_init=10, seed=2026, max_iter=200, tol=1e-6):
    x = centered(x)
    norms = np.linalg.norm(x, axis=0)
    x = x[:, norms > 1e-20]
    if k < 2 or n_init < 2 or x.shape[1] < k:
        raise ValueError("Need K>=2, multiple starts and at least K nonzero maps")
    rng = np.random.default_rng(seed)
    runs = []
    energy = np.sum(x * x)
    for _ in range(n_init):
        maps = normalize_maps(x[:, rng.choice(x.shape[1], k, replace=False)].T)
        previous = np.inf
        converged = False
        for iteration in range(max_iter):
            projection = maps @ x
            labels = np.argmax(projection**2, axis=0)
            residual = np.sum(x * x, axis=0) - np.max(projection**2, axis=0)
            for state in range(k):
                members = x[:, labels == state]
                if members.shape[1]:
                    _, vectors = np.linalg.eigh(members @ members.T)
                    maps[state] = vectors[:, -1]
                else:
                    idx = int(np.argmax(residual))
                    maps[state] = x[:, idx] / np.linalg.norm(x[:, idx])
                    residual[idx] = -np.inf
            loss = 1 - np.sum(np.max((maps @ x) ** 2, axis=0)) / energy
            if abs(previous - loss) <= tol * max(abs(previous), 1e-12) and np.isfinite(previous):
                converged = True
                break
            previous = loss
        # Canonical polarity makes repeated saved arrays deterministic.
        maps *= np.where(maps[np.arange(k), np.argmax(abs(maps), axis=1)] >= 0, 1, -1)[:, None]
        runs.append((gev(maps, x), maps.copy(), iteration + 1, converged))
    best = max(runs, key=lambda v: v[0])
    stability = [float(align(best[1], r[1])[2].mean()) for r in runs]
    return ClusterResult(best[1], best[0], [r[0] for r in runs], stability, best[2], best[3])


def backfit(maps, x, clean=None, minimum_samples=1):
    scores = correlations(maps, x) ** 2
    valid = np.linalg.norm(centered(x), axis=0) > 1e-20
    if clean is not None:
        valid &= np.asarray(clean, bool)
    original = np.argmax(scores, axis=0)
    original[~valid] = -1
    smoothed = original.copy()
    # Merge short runs into the adjacent state's best aggregate fit; never cross invalid gaps.
    while minimum_samples > 1:
        bounds = np.r_[0, np.flatnonzero(np.diff(smoothed)) + 1, len(smoothed)]
        changed = False
        for a, b in zip(bounds[:-1], bounds[1:], strict=True):
            if smoothed[a] < 0 or b - a >= minimum_samples:
                continue
            candidates = set()
            if a > 0 and smoothed[a - 1] >= 0:
                candidates.add(smoothed[a - 1])
            if b < len(smoothed) and smoothed[b] >= 0:
                candidates.add(smoothed[b])
            candidates.discard(smoothed[a])
            if candidates:
                target = max(sorted(candidates), key=lambda s: scores[s, a:b].sum())
                smoothed[a:b] = target
                changed = True
                break  # Recompute boundaries after each merge.
        if not changed:
            break
    return original, smoothed


def selection(train, test, ks=(3, 4, 5, 6), n_init=10, seed=2026):
    results = []
    for k in ks:
        fitted = cluster(train, k, n_init, seed)
        results.append(
            {
                "k": k,
                "train_gev": fitted.gev,
                "heldout_gev": gev(fitted.maps, test),
                "stability": float(np.mean(fitted.stability)),
                "max_pairwise_similarity": float(
                    np.max(np.abs(fitted.maps @ fitted.maps.T) - np.eye(k))
                ),
            }
        )
    return results


def group_templates(subject_peaks: list[np.ndarray], k=4, per_subject=200, seed=2026):
    if len(subject_peaks) < 2:
        raise ValueError("Need at least two training subjects")
    rng = np.random.default_rng(seed)
    n = min(per_subject, min(x.shape[1] for x in subject_peaks))
    pooled = np.concatenate(
        [x[:, rng.choice(x.shape[1], n, replace=False)] for x in subject_peaks], axis=1
    )
    return cluster(pooled, k=k, seed=seed)
