import numpy as np
import pytest

from neurophase.syntax import (
    Markov,
    cmi2,
    compare_orders,
    entropy_counts,
    information,
    known_process,
    segments_from_labels,
    sequence_statistics,
    transition_counts,
)


def test_entropy_exact():
    assert entropy_counts([1, 1, 1, 1]) == 2
    assert entropy_counts([0, 5]) == 0


def test_boundaries_never_cross():
    seg = segments_from_labels([0, 0, 1, -1, 2, 2, 0], "jump")
    assert [s.tolist() for s in seg] == [[0, 1], [2, 0]]
    assert transition_counts(seg, 3)[1, 2] == 0
    assert Markov(3, 2).fit([np.array([0, 1, 0])]).counts[(0, 1)][0] == 1


def test_cmi_aligned_definition():
    s = known_process(2, n=8000)
    assert abs(cmi2([s], 2) - information([s], 2)["history_cmi_bits"]) < 1e-12
    assert cmi2([s], 2) > 0.4
    assert cmi2([known_process(1, n=8000)], 2) < 0.01


@pytest.mark.parametrize("order", [0, 1, 2, 3])
def test_known_markov_prediction(order):
    s = known_process(order, n=12000)
    rows = compare_orders([s[:8000]], [s[8000:]], 2, max_order=4)
    # Models with sufficient history should improve substantially over insufficient ones.
    if order:
        assert rows[order]["log_loss_bits"] < rows[order - 1]["log_loss_bits"] - 0.15
    else:
        assert all(abs(r["log_loss_bits"] - 1) < 0.025 for r in rows)
    assert len({r["n_targets"] for r in rows}) == 1


def test_sparse_posterior():
    m = Markov(3, 3).fit([np.array([0, 1, 2, 0])])
    np.testing.assert_allclose(m.probability([2, 2, 2]), [1 / 3] * 3)
    bounds = m.posterior_intervals([0, 1, 2])
    assert bounds.shape == (2, 3) and (bounds[0] < bounds[1]).all()


def test_dwell():
    stats = sequence_statistics([np.array([0, 0, 1, 1, 1])], 2, 10)
    assert stats["mean_dwell_s"] == [0.2, 0.3]
    assert stats["occupancy"] == [0.4, 0.6]
