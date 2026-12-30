import numpy as np
import pytest

from neurophase.data import synthetic
from neurophase.microstates import align, group_templates


def test_equal_subject_group_templates():
    raw, _, _ = synthetic(seconds=10)
    x = raw.get_data()
    a = group_templates([x[:, ::4], x[:, ::5]], per_subject=100)
    b = group_templates([x[:, ::4], x[:, ::5]], per_subject=100)
    np.testing.assert_allclose(align(a.maps, b.maps)[2], 1)
    with pytest.raises(ValueError):
        group_templates([x])


def test_cohort_exclusion_and_heldout(tmp_path, monkeypatch):
    import neurophase.cohort as cohort
    from neurophase.data import physionet_metadata

    def loader(path):
        raw, _, _ = synthetic(seconds=12)
        meta = physionet_metadata(str(path))
        meta["sha256"] = {"synthetic": "test-fixture"}
        if str(path) == "S002R01.edf":
            import mne

            raw.set_annotations(mne.Annotations([0], [12], ["BAD_fixture"]))
        return raw, meta

    monkeypatch.setattr(cohort, "load_recording", loader)
    files = [f"S{s:03}R{r:02}.edf" for s in [1, 2, 3] for r in [1, 2]]
    result = cohort.analyze_cohort(files, ["S003"], tmp_path / "cohort", surrogates=19)
    assert result["heldout_subjects"] == ["S003"]
    assert "S003" not in result["training_subjects"]
    assert len(result["exclusions"]) == 1
    assert result["holm_family_size"] == 6
    assert result["paired_eyes_open_minus_closed"]["n_participants"] == 2
    assert result["paired_eyes_open_minus_closed"]["excluded_missing_pairs"] == ["S002"]
