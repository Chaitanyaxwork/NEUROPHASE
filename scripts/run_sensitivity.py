"""Exploratory K, smoothing and sequence-mode sensitivity on a local recording."""

import argparse
from pathlib import Path

from neurophase.config import Preprocessing
from neurophase.data import load_recording
from neurophase.experiments import write_json
from neurophase.microstates import backfit, cluster, peaks
from neurophase.preprocessing import preprocess
from neurophase.statistics import adjust
from neurophase.surrogates import surrogate_test
from neurophase.syntax import segments_from_labels


def evaluate(path, count=199):
    raw, provenance = load_recording(path)
    processed, clean, operations = preprocess(raw, Preprocessing())
    x, sfreq = processed.get_data(), processed.info["sfreq"]
    train = clean.copy()
    train[int(0.6 * len(clean)) :] = False
    training_peaks = peaks(x, sfreq, clean=train, max_peaks=4000)
    all_peaks = peaks(x, sfreq, clean=clean)
    rows = []
    for k in [3, 4, 5, 6]:
        fit = cluster(x[:, training_peaks], k=k)
        for ms in [0, 20, 40]:
            original, smoothed = backfit(
                fit.maps, x, clean, minimum_samples=max(1, round(ms * sfreq / 1000))
            )
            for mode in ["jump", "clock", "peak"]:
                segments = segments_from_labels(smoothed, mode, all_peaks)
                test = surrogate_test(segments, k, count=count, jump=mode == "jump")
                rows.append(
                    {
                        "k": k,
                        "minimum_duration_ms": ms,
                        "mode": mode,
                        "changed_samples": int((original != smoothed).sum()),
                        "observed_cmi_bits": test["observed_cmi_bits"],
                        "effect_bits": test["effect_bits"],
                        "p_value": test["p_value"],
                    }
                )
    for row, p in zip(rows, adjust([r["p_value"] for r in rows], "fdr_bh"), strict=True):
        row["bh_q"] = float(p)
    return {
        "scope": "Exploratory; repeated views of one recording, not independent participants",
        "recording": Path(path).name,
        "input_sha256": provenance["sha256"],
        "surrogates": count,
        "seed": 2026,
        "operations": operations,
        "rows": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("recording")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--surrogates", type=int, default=199)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Output exists")
    write_json(args.output, evaluate(args.recording, args.surrogates))
