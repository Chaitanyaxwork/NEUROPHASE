import numpy as np
from scipy.stats import binomtest

from neurophase.surrogates import simulate_matrix, surrogate_test
from neurophase.syntax import known_process, transitions


def test_transition_preservation_and_word_probability():
    matrix = np.array([[0.8, 0.2], [0.3, 0.7]])
    s = simulate_matrix(matrix, [0.6, 0.4], 100000, 1, np.random.default_rng(1))[0]
    np.testing.assert_allclose(transitions([s], 2, alpha=0), matrix, atol=0.012)
    assert abs(np.mean(s == 0) - 0.6) < 0.015
    word = np.mean((s[:-2] == 0) & (s[1:-1] == 1) & (s[2:] == 0))
    assert abs(word - 0.6 * 0.2 * 0.3) < 0.005


def test_jump_diagonal_and_constant_sequence():
    s = np.array([0, 1, 2, 0, 2, 1] * 10)
    result = surrogate_test([s], 3, count=19, jump=True)
    assert np.trace(result["transition_matrix"]) == 0
    assert surrogate_test([np.zeros(100, dtype=int)], 2, count=19)["p_value"] == 1


def test_reproducibility_and_power():
    s = known_process(2, 2500)
    a = surrogate_test([s], 2, count=99)
    b = surrogate_test([s], 2, count=99)
    assert a == b
    assert a["p_value"] <= 0.02 and a["effect_bits"] > 0.3


def test_null_calibration():
    p_values = [
        surrogate_test([known_process(1, 2000, seed=i, strength=0.7)], 2, count=99, seed=i + 100)[
            "p_value"
        ]
        for i in range(40)
    ]
    rejections = sum(p <= 0.05 for p in p_values)
    # Reject an obviously anti-conservative implementation, not random individual p-values.
    assert binomtest(rejections, 40, 0.05, alternative="greater").pvalue > 0.01
    assert rejections <= 7
