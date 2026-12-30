"""Explicit annotation epochs; unrelated trials never share transitions or lag windows."""

import numpy as np

from neurophase.preprocessing import intervals
from neurophase.syntax import segments_from_labels, sequence_statistics


def select_trials(raw, clean, split, gap, descriptions, pre=0.0, post=0.0, baseline=()):
    sfreq = float(raw.info["sfreq"])
    trials = []
    occupied = np.zeros(raw.n_times, bool)
    for index, ann in enumerate(raw.annotations):
        if ann["description"] not in descriptions:
            continue
        onset = float(ann["onset"] - raw.first_time)
        start = round((onset - pre) * sfreq)
        stop = round((onset + ann["duration"] + post) * sfreq)
        bstart, bstop = (
            (round((onset + b) * sfreq) for b in baseline) if baseline else (start, start)
        )
        reason = None
        if start < 0 or stop > raw.n_times or bstart < 0 or bstop > raw.n_times:
            reason = "recording_boundary"
        elif stop <= start or (baseline and bstop <= bstart):
            reason = "empty_interval"
        elif not (stop <= split and bstop <= split or min(start, bstart) >= split + gap):
            reason = "split_or_gap_boundary"
        elif occupied[start:stop].any():
            reason = "overlapping_trial"
        elif not clean[start:stop].all() or (baseline and not clean[bstart:bstop].all()):
            reason = "artifact_or_short_clean_interval"
        partition = "train" if stop <= split else "test"
        row = dict(
            trial=index,
            event=str(ann["description"]),
            onset_s=onset,
            duration_s=float(ann["duration"]),
            start=start,
            stop=stop,
            baseline_start=bstart,
            baseline_stop=bstop,
            partition=partition,
            exclusion=reason,
        )
        trials.append(row)
        if reason is None:
            occupied[start:stop] = True
    return trials


def apply_trials(x, trials, baseline=False):
    out = x.copy()
    mask = np.zeros(x.shape[1], bool)
    for t in trials:
        if t["exclusion"] is not None:
            continue
        a, b = t["start"], t["stop"]
        if baseline:
            out[:, a:b] -= x[:, t["baseline_start"] : t["baseline_stop"]].mean(
                axis=1, keepdims=True
            )
        mask[a:b] = True
    return out, mask


def trial_segments(labels, mode, peaks, ranges):
    result: list = []
    for a, b in ranges:
        local = np.asarray(peaks)
        local = local[(local >= a) & (local < b)] - a
        result.extend(segments_from_labels(labels[a:b], mode, local))
    return result


def analytical_ranges(mask, trials=None, partition=None):
    if trials is None:
        return intervals(mask)
    result: list = []
    for t in trials:
        if t["exclusion"] is None and (partition is None or t["partition"] == partition):
            a, b = t["start"], t["stop"]
            result.extend((a + c, a + d) for c, d in intervals(mask[a:b]))
    return result


def trial_statistics(labels, trials, k, sfreq):
    rows = []
    for t in trials:
        row = dict(t)
        if t["exclusion"] is None:
            row["statistics"] = sequence_statistics(
                segments_from_labels(labels[t["start"] : t["stop"]]), k, sfreq
            )
        rows.append(row)
    return rows
