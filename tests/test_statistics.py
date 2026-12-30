import numpy as np
import pandas as pd
import pytest

from neurophase.statistics import adjust, bootstrap_mean, compare_participants, paired_test


def test_holm_known():
    np.testing.assert_allclose(adjust([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])
    np.testing.assert_allclose(adjust([0.01, 0.04, 0.03], "fdr_bh"), [0.03, 0.04, 0.04])


def test_exact_sign_flip_and_null():
    assert paired_test([1, 1, 1], [0, 0, 0])["p_value"] == 0.25
    assert paired_test([1, 2, 3], [1, 2, 3])["p_value"] == 1
    result = paired_test(np.arange(10) + 1, np.arange(10))
    assert result["p_value"] < 0.01
    assert result["bootstrap_ci_95"] == [1, 1]


def test_bootstrap_coverage():
    covered = 0
    for seed in range(80):
        x = np.random.default_rng(seed).normal(size=40)
        lo, hi = bootstrap_mean(x, seed, count=500)
        covered += lo <= 0 <= hi
    assert 65 <= covered <= 80


def test_participant_unit_and_missing():
    frame = pd.DataFrame(
        {
            "subject": ["1", "1", "1", "2", "2", "3"],
            "condition": ["a", "a", "b", "a", "b", "a"],
            "value": [1, 3, 1, 3, 1, 5],
        }
    )
    result = compare_participants(frame, "a", "b")
    assert result["n_participants"] == 2
    assert result["mean_difference"] == 1.5
    assert result["excluded_missing_pairs"] == ["3"]
    with pytest.raises(ValueError):
        paired_test([1], [0])
