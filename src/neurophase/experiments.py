"""Immutable experiments, SQLite registry and deterministic reruns."""

import hashlib
import importlib.metadata
import json
import platform
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from neurophase import __version__
from neurophase.config import Config
from neurophase.continuous import autocorrelation, benchmark, features
from neurophase.data import inspect_recording, load_recording, source_hashes, synthetic
from neurophase.events import (
    analytical_ranges,
    apply_trials,
    select_trials,
    trial_segments,
    trial_statistics,
)
from neurophase.microstates import backfit, cluster, gev, peaks, selection
from neurophase.preprocessing import preprocess, preprocess_split
from neurophase.reporting import figures, report_markdown
from neurophase.surrogates import surrogate_test
from neurophase.syntax import compare_orders, information, sequence_statistics


def write_json(path, obj):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")
    temporary.replace(path)


class Registry:
    def __init__(self, root="results"):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS experiments (id TEXT PRIMARY KEY, timestamp TEXT, config TEXT, status TEXT)"
            )

    def connect(self):
        return sqlite3.connect(self.root / "experiments.sqlite")

    def list(self):
        with self.connect() as db:
            return [
                dict(zip(("id", "timestamp", "status"), r, strict=True))
                for r in db.execute(
                    "SELECT id,timestamp,status FROM experiments ORDER BY timestamp DESC"
                )
            ]

    def path(self, experiment_id):
        if not re.fullmatch(r"[a-f0-9]{32}", experiment_id):
            raise ValueError("Invalid experiment identifier")
        path = self.root / experiment_id
        if path.is_symlink() or path.resolve().parent != self.root:
            raise ValueError("Experiment path escapes registry")
        if not path.is_dir():
            raise FileNotFoundError(experiment_id)
        return path

    def config(self, experiment_id):
        with self.connect() as db:
            row = db.execute(
                "SELECT config FROM experiments WHERE id=?", (experiment_id,)
            ).fetchone()
        if row is None:
            raise KeyError(experiment_id)
        return Config.from_dict(json.loads(row[0]))


def _feature_segments(signal, ranges, sfreq):
    result = []
    for a, b in ranges:
        if (b - a) / sfreq >= 3:
            result.append(features(signal[:, a:b], sfreq)[0])
    if not result:
        raise ValueError("Insufficient clean data for continuous analysis")
    return result


def run(config: Config, root="results", progress=None, cancel=None):
    config.validate()
    registry = Registry(root)
    identifier = uuid.uuid4().hex
    folder = registry.root / identifier
    folder.mkdir()
    stamp = datetime.now(timezone.utc).isoformat()
    private_config = config.to_dict()
    if config.source != "synthetic":
        private_config["source"] = str(Path(config.source).resolve())
    with registry.connect() as db:
        db.execute(
            "INSERT INTO experiments VALUES (?,?,?,?)",
            (identifier, stamp, json.dumps(private_config), "running"),
        )

    def stage(name, fraction):
        import os

        if cancel is not None and cancel.is_set():
            raise InterruptedError("Cancelled by researcher")
        write_json(
            folder / "progress.json", {"stage": name, "fraction": fraction, "pid": os.getpid()}
        )
        if progress:
            progress(name, fraction)

    try:
        stage("Loading and checking source", 0.02)
        if config.source == "synthetic":
            raw, _, _ = synthetic(config.seed, config.synthetic_seconds)
            provenance = {
                "dataset": "SYNTHETIC",
                "dataset_version": "generator-v1",
                "synthetic": True,
                "sha256": {
                    "synthetic_signal": hashlib.sha256(
                        raw.get_data().astype("<f8").tobytes()
                    ).hexdigest()
                },
                "quality": inspect_recording(raw),
            }
        else:
            raw, provenance = load_recording(config.source, config.max_decoded_mb)
        stage("Preprocessing disjoint partitions", 0.10)
        if config.preprocessing_scope == "split":
            processed, clean, operations, split = preprocess_split(
                raw, config.preprocessing, config.train_fraction, config.seed
            )
        else:
            processed, clean, operations = preprocess(raw, config.preprocessing, config.seed)
            split = int(len(clean) * config.train_fraction)
        x, sfreq = processed.get_data(), float(processed.info["sfreq"])
        gap = int(round(config.gap_s * sfreq))
        trials = None
        if config.events:
            trials = select_trials(
                processed,
                clean,
                split,
                gap,
                config.events,
                config.event_pre_s,
                config.event_post_s,
                config.baseline,
            )
            x, selected = apply_trials(x, trials, bool(config.baseline))
            clean &= selected
        train_mask, test_mask = clean.copy(), clean.copy()
        train_mask[split:] = False
        test_mask[: split + gap] = False
        stage("Discovering training microstates", 0.25)

        def selected_peaks(mask):
            if config.preprocessing_scope == "legacy" and trials is None:
                return peaks(x, sfreq, config.peak_distance_ms, mask, config.max_peaks, config.seed)
            selected = []
            for a, b in analytical_ranges(mask, trials):
                local = peaks(
                    x[:, a:b],
                    sfreq,
                    config.peak_distance_ms,
                    max_peaks=config.max_peaks,
                    seed=config.seed,
                )
                selected.extend((local + a).tolist())
            indices = np.asarray(selected, dtype=int)
            if len(indices) > config.max_peaks:
                indices = np.sort(
                    np.random.default_rng(config.seed).choice(
                        indices, config.max_peaks, replace=False
                    )
                )
            return indices

        train_peaks = selected_peaks(train_mask)
        test_peaks = selected_peaks(test_mask)
        if len(train_peaks) < max(config.k_range + [config.k]) or len(test_peaks) < config.k:
            raise ValueError("Insufficient clean training/held-out GFP peaks")
        fit = cluster(x[:, train_peaks], config.k, config.n_init, config.seed, config.max_iter)
        all_peaks = peaks(x, sfreq, config.peak_distance_ms, clean)
        labels, smoothed = backfit(
            fit.maps, x, clean, max(1, round(config.smooth_ms * sfreq / 1000))
        )
        train_labels, test_labels = labels.copy(), labels.copy()
        train_labels[~train_mask] = -1
        test_labels[~test_mask] = -1
        train_ranges = analytical_ranges(train_mask, trials, "train")
        test_ranges = analytical_ranges(test_mask, trials, "test")
        all_ranges = analytical_ranges(clean, trials)
        train = trial_segments(train_labels, config.mode, all_peaks, train_ranges)
        test = trial_segments(test_labels, config.mode, all_peaks, test_ranges)
        all_segments = trial_segments(labels, config.mode, all_peaks, all_ranges)
        clock = trial_segments(labels, "clock", all_peaks, all_ranges)
        train_features = _feature_segments(x, train_ranges, sfreq)
        test_features = _feature_segments(x, test_ranges, sfreq)
        stage("Evaluating sequence models", 0.45)
        public_config = config.to_dict()
        public_config["source"] = Path(config.source).name
        result = {
            "experiment_id": identifier,
            "analysis_selection": "events" if trials is not None else "whole_recording",
            "trials": trial_statistics(labels, trials, config.k, sfreq)
            if trials is not None
            else [],
            "split_sample": split,
            "timestamp": stamp,
            "config": public_config,
            "synthetic": config.source == "synthetic",
            "provenance": provenance,
            "subject": provenance.get("subject", config.subject),
            "condition": provenance.get("condition", config.condition),
            "sfreq": sfreq,
            "channels": processed.ch_names,
            "samples": len(clean),
            "excluded_samples": int((~clean).sum()),
            "operations": operations,
            "clustering": {
                "train_gev": fit.gev,
                "heldout_gev": gev(fit.maps, x[:, test_mask]),
                "start_gev": fit.start_gev,
                "stability": fit.stability,
                "converged": fit.converged,
                "iterations": fit.iterations,
                "training_peak_count": len(train_peaks),
            },
            "k_sensitivity": selection(
                x[:, train_peaks], x[:, test_peaks], config.k_range, config.n_init, config.seed
            ),
            "sequence": sequence_statistics(clock, config.k, sfreq),
            "information": [information(all_segments, o) for o in range(1, config.max_order + 1)],
            "mode_sensitivity": {
                m: information(trial_segments(labels, m, all_peaks, all_ranges), 2)
                for m in ("clock", "jump", "peak")
            },
            "models": compare_orders(train, test, config.k, config.max_order, config.alpha),
            "surrogate": surrogate_test(
                all_segments,
                config.k,
                config.surrogates,
                config.seed,
                jump=config.mode == "jump",
                batch_size=config.surrogate_batch,
                checkpoint=lambda fraction: stage("Surrogate simulation", 0.5 + 0.35 * fraction),
            ),
            "continuous": benchmark(
                train_features, test_features, uncertainty=config.preprocessing_scope == "split"
            ),
            "feature_autocorrelation": autocorrelation(test_features[0]).tolist(),
            "software": {
                name: importlib.metadata.version(name)
                for name in (
                    "numpy",
                    "scipy",
                    "mne",
                    "pandas",
                    "scikit-learn",
                    "statsmodels",
                    "streamlit",
                    "matplotlib",
                )
            },
            "python": platform.python_version(),
            "neurophase": __version__,
            "protocol": "2.1" if config.preprocessing_scope == "split" else "1.0-legacy",
            "validation_scope": "within_recording_chronological_holdout",
        }
        stage("Writing reports", 0.90)
        arrays = {
            "signal": x,
            "raw_signal": raw.get_data(),
            "maps": fit.maps,
            "labels": labels,
            "smoothed_labels": smoothed,
            "clean_mask": clean,
            "gfp_peaks": all_peaks,
            "channel_names": np.asarray(processed.ch_names),
        }
        np.savez_compressed(folder / "arrays.npz", **arrays)
        write_json(folder / "config.json", public_config)
        write_json(folder / "results.json", result)
        write_json(
            folder / "metadata.json",
            {
                k: result[k]
                for k in (
                    "timestamp",
                    "provenance",
                    "operations",
                    "software",
                    "python",
                    "neurophase",
                    "protocol",
                )
            },
        )
        figures(folder, result, arrays, processed.info)
        (folder / "report.md").write_text(report_markdown(result))
        from neurophase.exports import export_pdf, export_tables

        export_tables(folder, result)
        export_pdf(folder, result)
        stage("Complete", 1.0)
        with registry.connect() as db:
            db.execute("UPDATE experiments SET status='complete' WHERE id=?", (identifier,))
        return identifier, result
    except Exception as exc:
        write_json(
            folder / "failure.json",
            {
                "error_type": type(exc).__name__,
                "message": str(exc)[:1000],
                "status": "cancelled" if isinstance(exc, InterruptedError) else "failed",
            },
        )
        with registry.connect() as db:
            db.execute(
                "UPDATE experiments SET status=? WHERE id=?",
                ("cancelled" if isinstance(exc, InterruptedError) else "failed", identifier),
            )
        raise


def reproduce(identifier, root="results"):
    registry = Registry(root)
    old = json.loads((registry.path(identifier) / "results.json").read_text())
    config = registry.config(identifier)
    if config.source != "synthetic" and source_hashes(config.source) != old["provenance"]["sha256"]:
        raise ValueError("Source hashes changed; refusing reproduction")
    new_id, new = run(config, root)
    fields = ("clustering", "models", "surrogate", "continuous", "sequence", "mode_sensitivity")
    matched = all(old[k] == new[k] for k in fields)
    write_json(
        registry.path(new_id) / "reproduction.json",
        {"parent": identifier, "numeric_results_equal": matched},
    )
    return new_id, matched


def compare_experiments(identifiers, root="results"):
    registry = Registry(root)
    rows = []
    for identifier in identifiers:
        r = json.loads((registry.path(identifier) / "results.json").read_text())
        rows.append(
            {
                "id": identifier,
                "subject": r["subject"],
                "condition": r["condition"],
                "k": r["config"]["k"],
                "mode": r["config"]["mode"],
                "cmi_bits": r["surrogate"]["observed_cmi_bits"],
                "p_value": r["surrogate"]["p_value"],
            }
        )
    return rows
