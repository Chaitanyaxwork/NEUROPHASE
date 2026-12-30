"""MNE recording adapters, provenance and deliberate PhysioNet acquisition."""

import hashlib
import re
import urllib.request
from pathlib import Path

import mne
import numpy as np

BASE = "https://physionet.org/files/eegmmidb/1.0.0/"
CITATION = "Schalk G (2009). EEG Motor Movement/Imagery Dataset v1.0.0. doi:10.13026/C28G6P"


def sha256(path: str | Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def source_hashes(path: str | Path) -> dict:
    """Hash BrainVision companions as well as its header; public keys are basenames."""
    path = Path(path)
    paths = [path]
    if path.suffix.lower() == ".vhdr":
        for key in ("DataFile", "MarkerFile"):
            match = re.search(rf"^{key}=(.+)$", path.read_text(errors="replace"), re.M)
            if match:
                companion = (path.parent / match[1].strip()).resolve()
                if companion.parent != path.parent.resolve():
                    raise ValueError("BrainVision companions must be in the header directory")
                paths.append(companion)
    return {p.name: sha256(p) for p in paths}


def physionet_metadata(name: str) -> dict:
    match = re.fullmatch(r"S(\d{3})R(\d{2})\.edf", Path(name).name, re.I)
    if not match:
        return {}
    subject, run = int(match[1]), int(match[2])
    if not 1 <= run <= 14:
        raise ValueError("Unknown PhysioNet run")
    condition = (
        "eyes_open"
        if run == 1
        else "eyes_closed"
        if run == 2
        else "motor_execution"
        if run in (3, 5, 7, 9, 11, 13)
        else "motor_imagery"
    )
    bilateral = run in (5, 6, 9, 10, 13, 14)
    events = {
        "T0": "rest",
        "T1": "both_fists" if bilateral else "left_fist",
        "T2": "both_feet" if bilateral else "right_fist",
    }
    if run <= 2:
        events = {"T0": condition}
    return {
        "dataset": "eegmmidb",
        "dataset_version": "1.0.0",
        "subject": f"S{subject:03}",
        "run": run,
        "condition": condition,
        "event_mapping": events,
        "citation": CITATION,
        "license": "Open Data Commons Attribution License v1.0",
    }


def load_recording(path: str | Path, max_decoded_mb=512):
    path = Path(path)
    loaders = {
        ".edf": mne.io.read_raw_edf,
        ".fif": mne.io.read_raw_fif,
        ".vhdr": mne.io.read_raw_brainvision,
    }
    if path.suffix.lower() not in loaders:
        raise ValueError("Supported formats: EDF/EDF+, FIF, BrainVision .vhdr")
    source_hashes(path)
    raw = loaders[path.suffix.lower()](path, preload=False, verbose="ERROR")
    decoded = len(raw.ch_names) * raw.n_times * 8
    if decoded > max_decoded_mb * 1024**2:
        raw.close()
        raise ValueError(
            f"Decoded recording exceeds {max_decoded_mb} MiB limit; crop externally or explicitly increase limit"
        )
    metadata = physionet_metadata(path.name)
    if metadata:
        mne.datasets.eegbci.standardize(raw)
        raw.set_montage("standard_1005", on_missing="warn", verbose="ERROR")
    report = inspect_recording(
        raw, expected_sfreq=160 if metadata else None, expected_channels=64 if metadata else None
    )
    if metadata:
        unknown = sorted(set(raw.annotations.description) - set(metadata["event_mapping"]))
        if unknown:
            report["warnings"].append(
                "Unsupported annotation codes retained: " + ", ".join(unknown)
            )
    if report["errors"]:
        raise ValueError("; ".join(report["errors"]))
    return raw, {
        **metadata,
        "source_name": path.name,
        "sha256": source_hashes(path),
        "quality": report,
        "synthetic": False,
    }


def inspect_recording(raw, expected_sfreq=None, expected_channels=None) -> dict:
    errors, warnings = [], []
    sums = np.zeros(len(raw.ch_names))
    squares = sums.copy()
    finite = True
    for start in range(0, raw.n_times, 100000):
        chunk = raw.get_data(start=start, stop=min(start + 100000, raw.n_times))
        finite = finite and bool(np.isfinite(chunk).all())
        sums += chunk.sum(axis=1)
        squares += (chunk * chunk).sum(axis=1)
    if len(raw.ch_names) < 2 or raw.n_times < 3:
        errors.append("Need at least two channels and three samples")
    if not finite:
        errors.append("Non-finite samples")
    eeg = mne.pick_types(raw.info, eeg=True, exclude=[])
    if len(eeg) < 2:
        errors.append("Insufficient EEG channels or invalid channel types")
    if expected_sfreq and not np.isclose(raw.info["sfreq"], expected_sfreq):
        errors.append("Sampling frequency differs from expected dataset frequency")
    if expected_channels and len(eeg) != expected_channels:
        errors.append("Missing or unexpected EEG channels")
    locations = np.array([raw.info["chs"][i]["loc"][:3] for i in eeg])
    if not np.isfinite(locations).all() or np.any(np.linalg.norm(locations, axis=1) == 0):
        warnings.append("Missing montage coordinates; topography plots unavailable")
    sd = np.sqrt(np.maximum(0, squares / raw.n_times - (sums / raw.n_times) ** 2))
    median = np.median(sd[sd > 0]) if np.any(sd > 0) else 0
    flagged = [
        raw.ch_names[i]
        for i in range(len(sd))
        if sd[i] < 1e-12 or (median > 0 and sd[i] > 10 * median)
    ]
    if flagged:
        warnings.append("Flat/extreme channels flagged for review; not removed")
    return {
        "channels": raw.ch_names,
        "types": raw.get_channel_types(),
        "sfreq": float(raw.info["sfreq"]),
        "samples": int(raw.n_times),
        "duration_s": float(raw.n_times / raw.info["sfreq"]),
        "annotations": [
            {
                "onset": float(a["onset"] - raw.first_time),
                "duration": float(a["duration"]),
                "description": str(a["description"]),
            }
            for a in raw.annotations
        ],
        "channel_locations": np.nan_to_num(locations).tolist(),
        "flagged_channels": flagged,
        "errors": errors,
        "warnings": warnings,
    }


def discover_remote() -> dict:
    """Explicit network operation. Inventory comes from the actual server listing."""
    with urllib.request.urlopen(BASE, timeout=30) as response:
        html = response.read().decode()
    subjects = sorted(set(re.findall(r'href="(S\d{3})/"', html)))
    if not subjects:
        raise ValueError("Server listing did not contain subjects")
    return {
        "dataset": "eegmmidb",
        "version": "1.0.0",
        "subjects": subjects,
        "subject_count": len(subjects),
        "citation": CITATION,
        "license": "Open Data Commons Attribution License v1.0",
    }


def acquire(subject: str, runs: list[int], destination: str | Path) -> list[str]:
    if not re.fullmatch(r"S\d{3}", subject) or any(r not in range(1, 15) for r in runs):
        raise ValueError("Expected Snnn and run numbers 1..14")
    if subject not in discover_remote()["subjects"]:
        raise ValueError("Subject not present in remote inventory")
    dest = Path(destination)
    dest.mkdir(parents=True, exist_ok=True)
    paths = []
    for run in runs:
        name = f"{subject}R{run:02}.edf"
        path = dest / name
        if path.exists():
            raise FileExistsError(f"Refusing to overwrite {name}")
        import tempfile

        # Own temporary directory prevents deleting another download's partial file.
        with tempfile.TemporaryDirectory(prefix="neurophase-download-", dir=dest) as temp:
            part = Path(temp) / name
            with urllib.request.urlopen(BASE + subject + "/" + name, timeout=60) as response:
                with part.open("xb") as f:
                    total = 0
                    while chunk := response.read(1 << 20):
                        total += len(chunk)
                        if total > 1024**3:
                            raise ValueError("Download exceeds 1 GiB file limit")
                        f.write(chunk)
            load_recording(part)
            # Hard-link creation is atomic and fails if destination appeared meanwhile.
            import os

            os.link(part, path)
        paths.append(str(path))
    return paths


def discover_local(directory: str | Path) -> list[dict]:
    return [
        {"file": p.name, **physionet_metadata(p.name)}
        for p in sorted(Path(directory).rglob("*"))
        if p.suffix.lower() in (".edf", ".fif", ".vhdr")
    ]


def synthetic(seed=2026, seconds=40.0, sfreq=160.0, k=4, noise=0.12):
    """Known templates with signed 10 Hz activity and semi-Markov dwell periods."""
    rng = np.random.default_rng(seed)
    names = [
        "Fp1",
        "Fp2",
        "F3",
        "F4",
        "F7",
        "F8",
        "C3",
        "C4",
        "Cz",
        "P3",
        "P4",
        "Pz",
        "O1",
        "O2",
        "T7",
        "T8",
    ]
    templates = rng.normal(size=(k, len(names)))
    templates -= templates.mean(axis=1, keepdims=True)
    templates /= np.linalg.norm(templates, axis=1, keepdims=True)
    n = int(seconds * sfreq)
    labels = np.empty(n, dtype=int)
    cursor, state = 0, 0
    while cursor < n:
        duration = int(rng.integers(10, 25))
        labels[cursor : cursor + duration] = state
        cursor += duration
        state = int(rng.choice([s for s in range(k) if s != state]))
    amplitude = 25e-6 * np.sin(2 * np.pi * 10 * np.arange(n) / sfreq)
    x = templates[labels].T * amplitude + rng.normal(scale=noise * 25e-6, size=(len(names), n))
    raw = mne.io.RawArray(x, mne.create_info(names, sfreq, "eeg"), verbose="ERROR")
    raw.set_montage("standard_1020", verbose="ERROR")
    raw.set_annotations(mne.Annotations([0], [seconds], ["SYNTHETIC"]))
    return raw, templates, labels
