import json

import mne
import numpy as np
import pytest

from neurophase.config import Config, Preprocessing
from neurophase.data import synthetic
from neurophase.events import apply_trials, select_trials, trial_segments
from neurophase.experiments import Registry, run
from neurophase.preprocessing import preprocess_split


def test_split_no_test_signal_leakage():
    raw, _, _ = synthetic(seconds=20)
    altered = raw.copy()
    altered._data[:, 1920:] *= 100
    a, _, _, split = preprocess_split(raw, Preprocessing(), 0.6)
    b, _, _, _ = preprocess_split(altered, Preprocessing(), 0.6)
    np.testing.assert_array_equal(a.get_data()[:, :split], b.get_data()[:, :split])


def test_independent_trials_and_exclusions():
    raw, _, _ = synthetic(seconds=30)
    raw.set_annotations(mne.Annotations([0, 3, 8, 17, 22], [2, 4, 4, 4, 4], ["T1"] * 5))
    trials = select_trials(
        raw, np.ones(raw.n_times, bool), 2880, 160, ["T1"], pre=1, baseline=[-1, 0]
    )
    assert trials[0]["exclusion"] == "recording_boundary"
    assert trials[3]["exclusion"] == "split_or_gap_boundary"
    assert [t["partition"] for t in trials if t["exclusion"] is None] == ["train", "train", "test"]
    segments = trial_segments(np.array([0, 0, 1, 1]), "clock", [], [(0, 2), (2, 4)])
    assert [s.tolist() for s in segments] == [[0, 0], [1, 1]]
    x, mask = apply_trials(raw.get_data(), trials, True)
    assert mask.sum() == 3 * 5 * 160
    assert np.isfinite(x).all()


@pytest.mark.parametrize(
    "field,value",
    [
        ("alpha", float("nan")),
        ("surrogates", 20.5),
        ("surrogate_batch", 0),
        ("event_pre_s", -1),
        ("seed", True),
    ],
)
def test_strict_config(field, value):
    with pytest.raises((ValueError, TypeError)):
        Config(**{field: value}).validate()


def test_legacy_config():
    assert Config.from_dict({"source": "synthetic"}).preprocessing_scope == "legacy"
    assert Config().preprocessing_scope == "split"


def test_registry_symlink(tmp_path):
    registry = Registry(tmp_path / "registry")
    target = tmp_path / "outside"
    target.mkdir()
    (registry.root / ("a" * 32)).symlink_to(target, target_is_directory=True)
    with pytest.raises(ValueError):
        registry.path("a" * 32)


def test_launch_pipeline_exports(tmp_path):
    from pypdf import PdfReader

    identifier, result = run(Config(surrogates=19, n_init=2, k_range=[4]), tmp_path)
    folder = tmp_path / identifier
    assert result["protocol"] == "2.1"
    assert all(
        (folder / f).stat().st_size > 0
        for f in ("report.pdf", "models.csv", "continuous.csv", "trials.csv")
    )
    text = " ".join(page.extract_text() for page in PdfReader(folder / "report.pdf").pages)
    assert "SYNTHETIC DEMONSTRATION" in text
    assert "Reproduction metadata" in text
    assert json.loads((folder / "progress.json").read_text())["fraction"] == 1


def test_exact_null_exhaustive():
    from collections import Counter
    from itertools import product

    from neurophase.conditional_null import exact_transition_surrogates
    from neurophase.syntax import transition_counts

    source = np.array([0, 0, 1, 0, 1, 1, 0])
    counts = transition_counts([source], 2)
    admissible = {
        p
        for p in product(range(2), repeat=7)
        if p[0] == 0 and p[-1] == 0 and np.array_equal(transition_counts([np.array(p)], 2), counts)
    }
    draws, meta = exact_transition_surrogates(source, 2, 10000)
    assert meta["distinct_sequences"] == len(admissible)
    frequencies = Counter(map(tuple, draws))
    assert set(frequencies) == admissible
    assert max(abs(n - 10000 / len(admissible)) for n in frequencies.values()) < 150


def test_exact_budget_fails_closed():
    from neurophase.conditional_null import exact_transition_surrogates

    with pytest.raises(ValueError, match="budget"):
        exact_transition_surrogates(np.array([0, 1, 0, 0]), 2, max_states=1)


def test_cancel_and_recover(tmp_path):
    from threading import Event

    from neurophase.experiments import write_json
    from neurophase.jobs import delete_experiment, recover

    cancel = Event()
    cancel.set()
    with pytest.raises(InterruptedError):
        run(Config(), tmp_path, cancel=cancel)
    registry = Registry(tmp_path)
    row = registry.list()[0]
    assert row["status"] == "cancelled"
    with registry.connect() as db:
        db.execute("UPDATE experiments SET status='running' WHERE id=?", (row["id"],))
    write_json(registry.path(row["id"]) / "progress.json", {"pid": 99999999})
    assert recover(tmp_path) == [row["id"]]
    delete_experiment(tmp_path, row["id"])
    assert not registry.list()


def test_npz_objects_and_limits(tmp_path):
    from neurophase.security import load_arrays

    path = tmp_path / "arrays.npz"
    np.savez(path, values=np.array([{"unsafe": True}], dtype=object))
    with pytest.raises(ValueError):
        load_arrays(path)
    np.savez(path, values=np.arange(100))
    with pytest.raises(ValueError, match="limit"):
        load_arrays(path, max_bytes=1)
    assert len(load_arrays(path)["values"]) == 100


def test_event_pipeline_actual_annotations(tmp_path):
    raw, _, _ = synthetic(seconds=40)
    raw.set_annotations(mne.Annotations([2, 10, 27, 34], [5, 5, 5, 5], ["T1"] * 4))
    source = tmp_path / "annotated_raw.fif"
    raw.save(source, verbose="ERROR")
    _, result = run(
        Config(
            source=str(source),
            events=["T1"],
            baseline=[-1, 0],
            surrogates=19,
            n_init=2,
            k_range=[4],
        ),
        tmp_path / "results",
    )
    assert len(result["trials"]) == 4
    assert all(t["exclusion"] is None for t in result["trials"])
    assert result["analysis_selection"] == "events"
