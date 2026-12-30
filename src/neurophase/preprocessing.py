"""Copy-based preprocessing; exclusion masks never concatenate across artifacts."""

import mne
import numpy as np
from scipy.ndimage import maximum_filter1d
from scipy.signal import hilbert

from neurophase.config import Preprocessing
from neurophase.data import inspect_recording


def intervals(mask: np.ndarray, min_length=1) -> list[tuple[int, int]]:
    changes = np.diff(np.r_[False, np.asarray(mask, bool), False].astype(int))
    return [
        (int(a), int(b))
        for a, b in zip(np.where(changes == 1)[0], np.where(changes == -1)[0], strict=True)
        if b - a >= min_length
    ]


def phase(x: np.ndarray) -> np.ndarray:
    return np.angle(hilbert(x, axis=-1))


def preprocess(raw, config: Preprocessing, seed=2026):
    config.validate(float(raw.info["sfreq"]))
    quality = inspect_recording(raw)
    if quality["errors"]:
        raise ValueError("; ".join(quality["errors"]))
    out = raw.copy().load_data()
    chosen = config.channels or [
        name
        for name, kind in zip(raw.ch_names, raw.get_channel_types(), strict=True)
        if kind == "eeg"
    ]
    if len(chosen) < 2 or not set(chosen) <= set(raw.ch_names):
        raise ValueError("Missing or insufficient selected channels")
    if any(raw.get_channel_types(picks=[n])[0] != "eeg" for n in chosen):
        raise ValueError("Microstate input must contain EEG channels")
    log: list[dict] = [
        {
            "operation": "channel_selection",
            "retained": chosen,
            "excluded": [n for n in raw.ch_names if n not in chosen],
        }
    ]
    out.pick(chosen)
    if config.reference == "average":
        out.set_eeg_reference("average", projection=False, verbose="ERROR")
    log.append({"operation": "reference", "value": config.reference})
    # Identify original high-amplitude samples before filtering can spread contamination.
    bad = np.max(np.abs(out.get_data()), axis=0) > config.artifact_uv * 1e-6
    for a in out.annotations:
        if a["description"].lower().startswith("bad"):
            start = max(0, int((a["onset"] - out.first_time) * out.info["sfreq"]))
            stop = min(
                out.n_times,
                int(np.ceil((a["onset"] - out.first_time + a["duration"]) * out.info["sfreq"])),
            )
            bad[start:stop] = True
    original_bad = intervals(bad)
    for f in config.notch:
        out.notch_filter([f], method="iir", verbose="ERROR")
    out.filter(
        config.low,
        config.high,
        method="iir",
        iir_params={"order": 4, "ftype": "butter"},
        verbose="ERROR",
    )
    log.append(
        {
            "operation": "zero_phase_iir",
            "low": config.low,
            "high": config.high,
            "order": 4,
            "notch": config.notch,
        }
    )
    if config.ica_exclude:
        if config.low < 1:
            raise ValueError("ICA requires >=1 Hz high-pass in this implementation")
        rank = int(np.linalg.matrix_rank(out.get_data()))
        components = config.ica_components or rank
        if not 2 <= components <= rank:
            raise ValueError("ICA components must be between 2 and EEG rank")
        ica = mne.preprocessing.ICA(n_components=components, random_state=seed, max_iter=1000)
        ica.fit(out, verbose="ERROR")
        if any(i < 0 or i >= components for i in config.ica_exclude):
            raise ValueError("ICA exclusion index out of range")
        ica.apply(out, exclude=config.ica_exclude, verbose="ERROR")
        log.append(
            {
                "operation": "ICA",
                "excluded_components": config.ica_exclude,
                "components": components,
                "seed": seed,
                "reason": "explicit researcher selection",
            }
        )
    original_sfreq = raw.info["sfreq"]
    if config.resample:
        out.resample(config.resample, verbose="ERROR")
        log.append(
            {
                "operation": "resample",
                "from": original_sfreq,
                "to": config.resample,
                "annotations": "preserved in seconds",
            }
        )
    bad = np.max(np.abs(out.get_data()), axis=0) > config.artifact_uv * 1e-6
    ratio = out.info["sfreq"] / original_sfreq
    for start, stop in original_bad:
        bad[int(np.floor(start * ratio)) : int(np.ceil(stop * ratio))] = True
    pad = int(np.ceil(config.artifact_pad_s * out.info["sfreq"]))
    bad = maximum_filter1d(bad.astype(int), size=2 * pad + 1).astype(bool)
    ranges = intervals(~bad, max(1, int(config.min_segment_s * out.info["sfreq"])))
    clean = np.zeros(out.n_times, dtype=bool)
    for a, b in ranges:
        clean[a:b] = True
    log.append(
        {
            "operation": "artifact_mask",
            "threshold_uv": config.artifact_uv,
            "padding_s": config.artifact_pad_s,
            "excluded_samples": int((~clean).sum()),
            "clean_intervals": ranges,
            "reason": "amplitude, BAD annotation or short segment",
        }
    )
    return out, clean, log


def event_segments(raw, description: str) -> list[tuple[int, int]]:
    """End-exclusive event ranges; no fabricated transitions between trials."""
    return [
        (
            max(0, round((a["onset"] - raw.first_time) * raw.info["sfreq"])),
            min(
                raw.n_times,
                round((a["onset"] - raw.first_time + a["duration"]) * raw.info["sfreq"]),
            ),
        )
        for a in raw.annotations
        if a["description"] == description
    ]


def preprocess_split(raw, config, fraction, seed=2026):
    """Filter/resample disjoint partitions; fit optional ICA on training only."""
    from dataclasses import replace

    cut = int(raw.n_times * fraction)
    sfreq = float(raw.info["sfreq"])
    if min(cut, raw.n_times - cut) < 16:
        raise ValueError("Partitions too short for preprocessing")
    parts, masks, logs = [], [], []
    for start, stop in ((0, cut), (cut, raw.n_times)):
        part = raw.copy().crop(start / sfreq, (stop - 1) / sfreq)
        out, clean, log = preprocess(part, replace(config, ica_exclude=[]), seed)
        parts.append(out)
        masks.append(clean)
        logs.append(log)
    if config.ica_exclude:
        if config.low < 1:
            raise ValueError("ICA requires >=1 Hz high-pass")
        rank = int(np.linalg.matrix_rank(parts[0].get_data()))
        components = config.ica_components or rank
        if not 2 <= components <= rank or any(i < 0 or i >= components for i in config.ica_exclude):
            raise ValueError("Invalid training ICA components")
        ica = mne.preprocessing.ICA(n_components=components, random_state=seed, max_iter=1000)
        ica.fit(parts[0], verbose="ERROR")
        for i, part in enumerate(parts):
            ica.apply(part, exclude=config.ica_exclude, verbose="ERROR")
            bad = np.max(np.abs(part.get_data()), axis=0) > config.artifact_uv * 1e-6
            pad = int(np.ceil(config.artifact_pad_s * part.info["sfreq"]))
            masks[i] &= ~maximum_filter1d(bad.astype(int), size=2 * pad + 1).astype(bool)
    split = int(parts[0].n_times)
    out = mne.concatenate_raws(parts, verbose="ERROR")
    return (
        out,
        np.concatenate(masks),
        [
            {
                "operation": "isolated_chronological_preprocessing",
                "split_sample": split,
                "partitions": logs,
                "ica_fit": "training_only" if config.ica_exclude else "disabled",
                "ica_excluded": config.ica_exclude,
            }
        ],
        split,
    )
