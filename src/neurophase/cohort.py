"""Exploratory cohort with explicitly held-out people and fixed group templates."""

from pathlib import Path

import numpy as np
import pandas as pd

from neurophase.config import Preprocessing
from neurophase.continuous import benchmark, features
from neurophase.data import load_recording
from neurophase.experiments import write_json
from neurophase.microstates import backfit, gev, group_templates, peaks
from neurophase.preprocessing import intervals, preprocess
from neurophase.statistics import adjust, compare_participants
from neurophase.surrogates import surrogate_test
from neurophase.syntax import compare_orders, segments_from_labels, transitions


def analyze_cohort(files, heldout_subjects, output, seed=2026, surrogates=1000, k=4):
    """Freeze split before calling. Explicit files prevent accidental cohort expansion."""
    output = Path(output)
    if output.exists():
        raise FileExistsError("Cohort output already exists")
    recordings = []
    exclusions = []
    requested_subjects = set()
    channel_names = None
    for file in files:
        raw, meta = load_recording(file)
        if "subject" not in meta:
            raise ValueError("Cohort adapter currently requires PhysioNet filenames")
        requested_subjects.add(meta["subject"])
        out, clean, operations = preprocess(raw, Preprocessing(), seed)
        if not clean.any():
            exclusions.append(
                {
                    "subject": meta["subject"],
                    "run": meta["run"],
                    "condition": meta["condition"],
                    "reason": "No clean segments under frozen artifact rule",
                    "sha256": meta["sha256"],
                    "samples": int(raw.n_times),
                    "excluded_samples": int(raw.n_times),
                }
            )
            continue
        if channel_names is not None and out.ch_names != channel_names:
            raise ValueError("Cohort channel names/order mismatch")
        channel_names = out.ch_names
        recordings.append({"raw": out, "clean": clean, "meta": meta, "operations": operations})
    subjects = sorted({r["meta"]["subject"] for r in recordings})
    if not set(heldout_subjects) < set(subjects) or not heldout_subjects:
        raise ValueError("Held-out subjects must be a nonempty proper subset")
    training_subjects = sorted(set(subjects) - set(heldout_subjects))
    subject_peaks = []
    for subject in training_subjects:
        values = []
        for record in recordings:
            if record["meta"]["subject"] == subject:
                x = record["raw"].get_data()
                p = peaks(
                    x, record["raw"].info["sfreq"], clean=record["clean"], max_peaks=1000, seed=seed
                )
                values.append(x[:, p])
        subject_peaks.append(np.concatenate(values, axis=1))
    fit = group_templates(subject_peaks, k=k, per_subject=400, seed=seed)
    rows: list[dict] = []
    train_segments: list[np.ndarray] = []
    test_segments: list[np.ndarray] = []
    train_features: list[np.ndarray] = []
    test_features: list[np.ndarray] = []
    matrices = []
    for record in recordings:
        raw, clean, meta = record["raw"], record["clean"], record["meta"]
        x = raw.get_data()
        labels = backfit(fit.maps, x, clean)[0]
        segments = segments_from_labels(labels, "jump")
        null = surrogate_test(segments, k, count=surrogates, seed=seed, jump=True)
        heldout = meta["subject"] in heldout_subjects
        (test_segments if heldout else train_segments).extend(segments)
        f = [
            features(x[:, a:b], raw.info["sfreq"])[0]
            for a, b in intervals(clean)
            if (b - a) / raw.info["sfreq"] >= 3
        ]
        (test_features if heldout else train_features).extend(f)
        matrix = transitions(segments, k, alpha=0.5, jump=True)
        matrices.append(matrix)
        rows.append(
            {
                "subject": meta["subject"],
                "condition": meta["condition"],
                "run": meta["run"],
                "heldout": heldout,
                "samples": int(raw.n_times),
                "excluded_samples": int((~clean).sum()),
                "gev": gev(fit.maps, x[:, clean]),
                "value": null["observed_cmi_bits"],
                "effect_bits": null["effect_bits"],
                "p_value": null["p_value"],
                "surrogate": null,
                "sha256": meta["sha256"],
                "transition_matrix": matrix.tolist(),
            }
        )
    for row, corrected in zip(
        rows,
        adjust([r["p_value"] for r in rows] + [1.0] * len(exclusions))[: len(rows)],
        strict=True,
    ):
        row["holm_p"] = float(corrected)
    paired = compare_participants(pd.DataFrame(rows), "eyes_open", "eyes_closed", seed=seed)
    paired["excluded_missing_pairs"] = sorted(requested_subjects - set(paired["included_subjects"]))
    result = {
        "scope": "exploratory small cohort; protocol Amendment A; not population confirmation",
        "training_subjects": training_subjects,
        "heldout_subjects": heldout_subjects,
        "participants": len(subjects),
        "requested_recordings": len(files),
        "exclusions": exclusions,
        "holm_family_size": len(files),
        "recordings": len(rows),
        "seed": seed,
        "surrogates": surrogates,
        "k": k,
        "channels": channel_names,
        "group_template_subject_weighting": "equal 400 peak samples per training subject (or common minimum)",
        "rows": rows,
        "paired_eyes_open_minus_closed": paired,
        "heldout_discrete_models": compare_orders(train_segments, test_segments, k),
        "heldout_continuous_models": benchmark(train_features, test_features),
        "mean_subject_transition_matrix": np.mean(
            [
                np.mean([matrices[i] for i, r in enumerate(rows) if r["subject"] == s], axis=0)
                for s in subjects
            ],
            axis=0,
        ).tolist(),
        "limitations": [
            "Small cohort",
            "S001 informed feasibility",
            "Full motor runs include T0 rest",
            "Severe exclusions may limit representativeness",
            "No physiological ground truth",
            "Fixed shared templates do not capture all individual variation",
        ],
    }
    output.mkdir(parents=True)
    write_json(output / "cohort_results.json", result)
    np.savez_compressed(
        output / "group_templates.npz", maps=fit.maps, channel_names=np.asarray(channel_names)
    )
    pd.DataFrame(
        [
            {
                key: r[key]
                for key in (
                    "subject",
                    "condition",
                    "run",
                    "heldout",
                    "samples",
                    "excluded_samples",
                    "gev",
                    "value",
                    "effect_bits",
                    "p_value",
                    "holm_p",
                )
            }
            for r in rows
        ]
    ).to_csv(output / "participant_outcomes.csv", index=False)
    return result
