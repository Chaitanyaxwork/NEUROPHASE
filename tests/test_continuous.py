import numpy as np

from neurophase.continuous import autocorrelation, benchmark, features


def test_bandpower_and_timing():
    t = np.arange(1600) / 160
    x, times = features(np.array([np.sin(2 * np.pi * 10 * t)]), 160)
    assert len(x) == 20 and times[0] == 0.25
    assert np.argmax(x.mean(axis=0)) == 1


def test_continuous_known_order():
    rng = np.random.default_rng(1)
    x = rng.normal(size=(6000, 2))
    for i in range(2, len(x)):
        x[i] = 0.85 * x[i - 2] + rng.normal(scale=0.2, size=2)
    rows = benchmark([x[:4000]], [x[4000:]], orders=(1, 2))
    assert rows[1]["mse_standardized"] < rows[0]["mse_standardized"] / 2
    assert rows[0]["n_targets"] == rows[1]["n_targets"]
    assert autocorrelation(x, 2)[1].mean() > 0.8


def test_recording_boundaries():
    a = np.arange(40).reshape(20, 2)
    rows = benchmark([a, a], [a, a], orders=(1, 3))
    assert rows[0]["n_targets"] == 34
