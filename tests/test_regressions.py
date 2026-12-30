import numpy as np
import pytest

from neurophase.config import Config, Preprocessing
from neurophase.data import inspect_recording, synthetic
from neurophase.microstates import align, backfit, cluster, peaks
from neurophase.preprocessing import preprocess
from neurophase.statistics import adjust
from neurophase.syntax import Markov, segments_from_labels, transitions


def test_peak_artifact_exclusion():
    raw, _, _ = synthetic(seconds=10)
    clean = np.ones(raw.n_times, bool)
    clean[200:400] = False
    p = peaks(raw.get_data(), 160, clean=clean, max_peaks=10)
    assert len(p) == 10 and not ((p >= 200) & (p < 400)).any()


def test_template_alignment_permutation_sign():
    maps = np.array([[1, -1, 0, 0], [0, 0, 1, -1], [1, 1, -1, -1]])
    target = maps[[2, 0, 1]] * np.array([-1, 1, -1])[:, None]
    matched, permutation, similarity, gaps = align(maps, target)
    np.testing.assert_array_equal(permutation, [1, 2, 0])
    np.testing.assert_allclose(similarity, 1)
    assert np.all(gaps > 0.9)


def test_degenerate_clustering_finite():
    x = np.tile(np.array([[1.0], [-1.0], [0.0]]), (1, 20))
    result = cluster(x, k=3, n_init=2)
    assert np.isfinite(result.maps).all()
    assert result.gev > 0.99


def test_jump_null_forbids_self_transitions():
    with pytest.raises(ValueError):
        transitions([np.array([0, 0, 1])], 2, jump=True)


def test_empty_and_invalid_sequence():
    with pytest.raises(ValueError):
        Markov(2).fit([np.array([0, -1])])
    with pytest.raises(ValueError):
        Markov(2, 3).fit([np.array([0, 1])])
    with pytest.raises(ValueError):
        segments_from_labels([0, 1], "peak")


def test_smoothing_never_crosses_gap():
    maps = np.array([[1, -1, 0], [1, 1, -2]])
    x = maps[[0, 1, 0]].T
    _, smooth = backfit(maps, x, clean=np.array([1, 0, 1], bool), minimum_samples=3)
    np.testing.assert_array_equal(smooth, [0, -1, 0])


def test_channel_validation_and_reference():
    raw, _, _ = synthetic(seconds=10)
    with pytest.raises(ValueError):
        preprocess(raw, Preprocessing(channels=["missing"]))
    out, _, _ = preprocess(raw, Preprocessing())
    np.testing.assert_allclose(out.get_data().mean(axis=0), 0, atol=1e-15)
    assert inspect_recording(raw, expected_channels=64)["errors"]


def test_ica_explicit_removal_logged():
    raw, _, _ = synthetic(seconds=10)
    out, _, log = preprocess(raw, Preprocessing(ica_components=4, ica_exclude=[0]))
    assert np.isfinite(out.get_data()).all()
    assert any(entry["operation"] == "ICA" for entry in log)


@pytest.mark.parametrize(
    "config",
    [
        {"mode": "invalid"},
        {"k": 1},
        {"surrogates": 0},
        {"n_init": 1},
        {"max_order": 0},
        {"seed": -1},
    ],
)
def test_bad_config(config):
    with pytest.raises(ValueError):
        Config.from_dict(config)


def test_invalid_pvalues():
    with pytest.raises(ValueError):
        adjust([1.1])
