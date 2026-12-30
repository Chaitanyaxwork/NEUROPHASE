import numpy as np
import pytest
from sklearn.metrics import adjusted_rand_score

from neurophase.data import synthetic
from neurophase.microstates import align, backfit, cluster, gev, gfp, peaks, selection


def test_gfp_definition():
    np.testing.assert_allclose(gfp(np.array([[1, 3], [-1, -3]])), [1, 3])


def test_recovery_and_polarity():
    raw, true, labels = synthetic(seconds=20, noise=0.03)
    x = raw.get_data()
    indices = peaks(x, 160)
    fitted = cluster(x[:, indices], n_init=5)
    assert align(true, fitted.maps)[2].min() > 0.98
    predicted, _ = backfit(fitted.maps, x)
    high = gfp(x) > np.quantile(gfp(x), 0.3)
    assert adjusted_rand_score(labels[high], predicted[high]) > 0.98
    np.testing.assert_array_equal(predicted, backfit(fitted.maps, -x)[0])
    assert gev(fitted.maps, x) > 0.95


def test_multiple_starts_reproducible():
    raw, _, _ = synthetic(seconds=10)
    x = raw.get_data()[:, ::8]
    a, b = cluster(x, n_init=3), cluster(x, n_init=3)
    np.testing.assert_array_equal(a.maps, b.maps)
    assert len(a.stability) == 3


def test_zero_and_invalid_maps():
    with pytest.raises(ValueError):
        cluster(np.zeros((3, 10)))
    labels, _ = backfit([[1, -1], [1, 1.1]], np.zeros((2, 8)))
    assert (labels == -1).all()


def test_smoothing_gap_and_original():
    maps = np.array([[1, -1, 0], [1, 1, -2]])
    x = maps[[0, 0, 1, 0, 0, 1, 1, 1]].T
    clean = np.ones(8, bool)
    clean[4] = False
    a, b = backfit(maps, x, clean, minimum_samples=2)
    assert a[2] == 1 and b[2] == 0
    assert a[4] == b[4] == -1


def test_selection_heldout():
    raw, _, _ = synthetic(seconds=10)
    x = raw.get_data()
    rows = selection(x[:, :800:5], x[:, 800::5], ks=[3, 4], n_init=3)
    assert len(rows) == 2
    assert all(0 <= r["heldout_gev"] <= 1 for r in rows)
