"""Prespecified launch calibration; outputs every regime including failed calibration."""

import json
import time
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

from neurophase.surrogates import simulate_matrix, surrogate_test
from neurophase.syntax import known_process

REGIMES = [
    dict(name="binary_stationary", k=2, n=500, datasets=1000, kind="null"),
    dict(name="four_state_stationary", k=4, n=500, datasets=1000, kind="null"),
    dict(name="short_sparse", k=6, n=100, datasets=100, kind="sparse"),
    dict(name="nonstationary_stress", k=2, n=500, datasets=100, kind="nonstationary"),
    dict(name="order2_power", k=2, n=500, datasets=100, kind="order2"),
    dict(name="order3_stress_cmi2", k=2, n=500, datasets=100, kind="order3"),
]


def main():
    output = Path("reports/launch/calibration.json")
    protocol = {
        "seed": 713920,
        "surrogates": 1000,
        "batch_size": 1000,
        "alpha": 0.05,
        "regimes": REGIMES,
        "claim": "Prespecified finite simulation grid; no universal calibration or paper replication",
    }
    Path("reports/launch/calibration_protocol.json").write_text(json.dumps(protocol, indent=2))
    results = []
    for regime in REGIMES:
        start = time.perf_counter()
        pvalues = []
        k, n = regime["k"], regime["n"]
        for i in range(regime["datasets"]):
            seed = protocol["seed"] + 10000 * len(results) + i
            rng = np.random.default_rng(seed)
            matrix = np.full((k, k), 0.3 / (k - 1))
            np.fill_diagonal(matrix, 0.7)
            if regime["kind"].startswith("order"):
                s = known_process(int(regime["kind"][-1]), n, seed, 0.85)
            elif regime["kind"] == "nonstationary":
                s = np.concatenate(
                    [
                        simulate_matrix(
                            np.array([[0.95, 0.05], [0.05, 0.95]]), np.ones(2) / 2, n // 2, 1, rng
                        )[0],
                        simulate_matrix(np.ones((2, 2)) * 0.5, np.ones(2) / 2, n - n // 2, 1, rng)[
                            0
                        ],
                    ]
                )
            else:
                if regime["kind"] == "sparse":
                    matrix = np.full((k, k), 0.02 / (k - 1))
                    np.fill_diagonal(matrix, 0.98)
                s = simulate_matrix(matrix, np.ones(k) / k, n, 1, rng)[0]
            pvalues.append(surrogate_test([s], k, 1000, seed + 100000, batch_size=1000)["p_value"])
        rejected = sum(p <= 0.05 for p in pvalues)
        ci = binomtest(rejected, len(pvalues)).proportion_ci()
        results.append(
            {
                **regime,
                "rejections": rejected,
                "rate": rejected / len(pvalues),
                "exact_binomial_ci95": [ci.low, ci.high],
                "seconds": time.perf_counter() - start,
                "p_values": pvalues,
            }
        )
        output.write_text(json.dumps({"protocol": protocol, "results": results}, indent=2))
        print(regime["name"], rejected, len(pvalues), flush=True)


if __name__ == "__main__":
    main()
