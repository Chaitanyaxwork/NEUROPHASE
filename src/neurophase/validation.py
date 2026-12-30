"""Executable scientific verification with measured numerical outputs."""

import numpy as np
from scipy.stats import binomtest
from sklearn.metrics import adjusted_rand_score

from neurophase.continuous import benchmark
from neurophase.data import synthetic
from neurophase.microstates import align, backfit, cluster, gfp, peaks
from neurophase.statistics import bootstrap_mean, paired_test
from neurophase.surrogates import surrogate_test
from neurophase.syntax import compare_orders, known_process


def validate(seed=2026, repetitions=100, count=199):
    if repetitions < 1 or count < 19:
        raise ValueError("Require positive repetitions and at least 19 surrogates")
    raw, maps, truth = synthetic(seed, seconds=20, noise=0.03)
    x = raw.get_data()
    fit = cluster(x[:, peaks(x, 160)], n_init=5, seed=seed)
    labels = backfit(fit.maps, x)[0]
    high = gfp(x) > np.quantile(gfp(x), 0.3)
    recovery = float(adjusted_rand_score(truth[high], labels[high]))
    map_similarity = float(align(maps, fit.maps)[2].min())
    null_p = [
        surrogate_test(
            [known_process(1, 2000, seed=i + seed, strength=0.7)],
            2,
            count=count,
            seed=seed + 1000 + i,
        )["p_value"]
        for i in range(repetitions)
    ]
    power_p = [
        surrogate_test(
            [known_process(2, 2000, seed=i + seed, strength=0.85)],
            2,
            count=count,
            seed=seed + 2000 + i,
        )["p_value"]
        for i in range(min(20, repetitions))
    ]
    false_positives = sum(p <= 0.05 for p in null_p)
    interval = binomtest(false_positives, repetitions).proportion_ci()
    orders = {}
    for order in range(4):
        s = known_process(order, 12000, seed)
        orders[str(order)] = compare_orders([s[:8000]], [s[8000:]], 2, 4)
    rng = np.random.default_rng(seed)
    continuous = rng.normal(size=(3000, 2))
    for i in range(2, len(continuous)):
        continuous[i] = 0.85 * continuous[i - 2] + rng.normal(scale=0.2, size=2)
    prediction = benchmark([continuous[:2000]], [continuous[2000:]], (1, 2))
    coverage = 0
    for i in range(100):
        lo, hi = bootstrap_mean(np.random.default_rng(i + seed).normal(size=40), i, 500)
        coverage += lo <= 0 <= hi
    anti_conservative = binomtest(false_positives, repetitions, 0.05, alternative="greater").pvalue
    return {
        "seed": seed,
        "map_min_absolute_correlation": map_similarity,
        "high_gfp_adjusted_rand": recovery,
        "null_repetitions": repetitions,
        "surrogates_per_repetition": count,
        "false_positives": false_positives,
        "false_positive_rate": false_positives / repetitions,
        "false_positive_rate_ci_95": [interval.low, interval.high],
        "anti_conservatism_binomial_p": float(anti_conservative),
        "null_p_values": null_p,
        "power_p_values": power_p,
        "power": sum(p <= 0.05 for p in power_p) / len(power_p),
        "known_order_prediction": orders,
        "continuous_known_order": prediction,
        "bootstrap_coverage_100": coverage,
        "paired_null": paired_test([1, 2, 3, 4], [1, 2, 3, 4]),
        "passed": bool(
            recovery > 0.98
            and map_similarity > 0.98
            and anti_conservative > 0.01
            and prediction[1]["mse_standardized"] < prediction[0]["mse_standardized"] / 2
        ),
        "limits": "Finite simulation grid; does not establish universal calibration, biological validity or nonstationary-null control.",
    }
