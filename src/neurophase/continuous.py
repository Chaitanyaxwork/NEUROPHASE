"""Continuous EEG features and recording-held-out linear temporal prediction."""

import numpy as np
from scipy.signal import welch
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler


def features(x, sfreq, window_s=0.5, step_s=0.5, bands=((4, 8), (8, 13), (13, 30))):
    size, step = round(window_s * sfreq), round(step_s * sfreq)
    if size < 8 or step < 1 or any(not 0 <= a < b < sfreq / 2 for a, b in bands):
        raise ValueError("Invalid feature windows or bands")
    values, times = [], []
    for start in range(0, x.shape[1] - size + 1, step):
        freq, psd = welch(x[:, start : start + size], fs=sfreq, nperseg=size, axis=1)
        df = freq[1] - freq[0]
        bandpower = [np.sum(psd[:, (freq >= a) & (freq < b)], axis=1) * df for a, b in bands]
        values.append(np.log(np.maximum(np.concatenate(bandpower), 1e-30)))
        times.append((start + size / 2) / sfreq)
    if not values:
        raise ValueError("Recording too short for feature window")
    return np.asarray(values), np.asarray(times)


def autocorrelation(x, max_lag=10):
    x = np.asarray(x)
    x = x - x.mean(axis=0)
    result = []
    for lag in range(1, min(max_lag + 1, len(x))):
        a, b = x[:-lag], x[lag:]
        denom = np.sqrt(np.sum(a * a, axis=0) * np.sum(b * b, axis=0))
        result.append(
            np.divide(np.sum(a * b, axis=0), denom, out=np.zeros(x.shape[1]), where=denom > 0)
        )
    return np.asarray(result)


def _design(recordings, order, start):
    xx, yy, previous = [], [], []
    for x in recordings:
        for t in range(start, len(x)):
            xx.append(x[t - order : t].ravel())
            yy.append(x[t])
            previous.append(x[t - 1])
    if not yy:
        raise ValueError("Insufficient temporal feature history")
    return np.asarray(xx), np.asarray(yy), np.asarray(previous)


def benchmark(train_recordings, test_recordings, orders=(1, 3), ridge=1.0, uncertainty=False):
    """Inputs are distinct ordered recording arrays; no concatenation of lag histories."""
    if not train_recordings or not test_recordings or min(orders) < 1:
        raise ValueError("Need train/test recordings and positive orders")
    scaler = StandardScaler().fit(np.concatenate(train_recordings))
    train = [scaler.transform(x) for x in train_recordings]
    test = [scaler.transform(x) for x in test_recordings]
    rows = []
    for order in orders:
        x_train, y_train, _ = _design(train, order, max(orders))
        x_test, y_test, previous = _design(test, order, max(orders))
        model = Ridge(alpha=ridge).fit(x_train, y_train)
        residual = (model.predict(x_test) - y_test) ** 2
        rows.append(
            {
                "order": order,
                "mse_standardized": float(residual.mean()),
                "persistence_mse": float(np.mean((previous - y_test) ** 2)),
                "n_targets": len(y_test),
                "train_series": len(train),
                "test_series": len(test),
                "ridge_alpha": ridge,
            }
        )
        if uncertainty:
            # Moving blocks resampled within each held-out series; no cross-trial blocks.
            errors = residual.mean(axis=1)
            lengths = [max(0, len(series) - max(orders)) for series in test]
            rng = np.random.default_rng(2026)
            estimates = []
            for _ in range(500):
                selected: list = []
                cursor = 0
                for length in lengths:
                    if length:
                        values = errors[cursor : cursor + length]
                        block = min(4, length)
                        starts = rng.integers(
                            0, length - block + 1, size=int(np.ceil(length / block))
                        )
                        selected.extend(
                            np.concatenate([values[start : start + block] for start in starts])[
                                :length
                            ]
                        )
                    cursor += length
                estimates.append(np.mean(selected))
            rows[-1]["mse_block_bootstrap_ci95"] = np.quantile(estimates, [0.025, 0.975]).tolist()
            rows[-1]["uncertainty_scope"] = (
                "Conditional on fitted model; within-series moving blocks of up to 4 targets, 500 draws, seed 2026; not participant uncertainty"
            )
    return rows
