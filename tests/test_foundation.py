import mne
import numpy as np
import pytest
from scipy.signal import periodogram

from neurophase.config import Config, Preprocessing
from neurophase.data import inspect_recording, load_recording, physionet_metadata, synthetic
from neurophase.preprocessing import event_segments, intervals, phase, preprocess


def test_synthetic_reproducible():
    a, maps, labels = synthetic(seconds=10)
    b, _, _ = synthetic(seconds=10)
    np.testing.assert_array_equal(a.get_data(), b.get_data())
    assert maps.shape == (4, 16) and len(labels) == 1600
    assert not inspect_recording(a)["errors"]


def test_filter_frequency_and_source_preservation():
    fs = 160
    t = np.arange(fs * 15) / fs
    x = 1e-5 * (np.sin(2 * np.pi * 10 * t) + np.sin(2 * np.pi * 60 * t))
    raw = mne.io.RawArray(
        np.array([x, -x]), mne.create_info(["C3", "C4"], fs, "eeg"), verbose=False
    )
    original = raw.get_data().copy()
    out, mask, log = preprocess(raw, Preprocessing(high=30))
    f, p = periodogram(out.get_data()[0, 160:-160], fs)
    assert p[np.argmin(abs(f - 10))] > 1000 * p[np.argmin(abs(f - 60))]
    np.testing.assert_array_equal(original, raw.get_data())
    assert mask.all() and len(log) >= 4


def test_resample_annotation_timing():
    raw, _, _ = synthetic(seconds=10)
    raw.set_annotations(mne.Annotations([2], [1], ["T1"]))
    out, _, _ = preprocess(raw, Preprocessing(high=30, resample=100))
    assert out.n_times == 1000
    assert out.annotations.onset[0] == 2
    assert event_segments(out, "T1") == [(200, 300)]


def test_artifacts_not_bridged():
    raw, _, _ = synthetic(seconds=10)
    raw.set_annotations(mne.Annotations([4], [1], ["BAD_manual"]))
    _, mask, _ = preprocess(raw, Preprocessing(artifact_pad_s=0))
    assert not mask[640:800].any()
    assert len(intervals(mask)) == 2


def test_phase():
    t = np.arange(1600) / 160
    expected = 2 * np.pi * 10 * t - np.pi / 2
    actual = phase(np.sin(2 * np.pi * 10 * t))
    assert np.max(abs(np.angle(np.exp(1j * (actual - expected))))) < 1e-10


@pytest.mark.parametrize(
    "config", [Preprocessing(high=80), Preprocessing(notch=[100]), Preprocessing(resample=60)]
)
def test_nyquist(config):
    with pytest.raises(ValueError):
        config.validate(160)


def test_fif_roundtrip(tmp_path):
    raw, _, _ = synthetic(seconds=10)
    path = tmp_path / "test_raw.fif"
    raw.save(path, verbose=False)
    loaded, metadata = load_recording(path)
    np.testing.assert_allclose(loaded.get_data(), raw.get_data(), atol=1e-11)
    assert metadata["sha256"]


def test_edf_roundtrip(tmp_path):
    raw, _, _ = synthetic(seconds=10)
    path = tmp_path / "test.edf"
    raw.export(path, fmt="edf", verbose=False)
    loaded, _ = load_recording(path)
    np.testing.assert_allclose(loaded.get_data(), raw.get_data(), atol=1e-8)


def test_brainvision_roundtrip(tmp_path):
    raw, _, _ = synthetic(seconds=10)
    x = raw.get_data()
    (tmp_path / "test.eeg").write_bytes((x.T * 1e6).astype("<f4").tobytes())
    (tmp_path / "test.vmrk").write_text(
        "Brain Vision Data Exchange Marker File, Version 1.0\n[Common Infos]\nDataFile=test.eeg\n[Marker Infos]\nMk1=Stimulus,T1,321,160,0\n"
    )
    channels = "\n".join(f"Ch{i + 1}={n},,1,µV" for i, n in enumerate(raw.ch_names))
    (tmp_path / "test.vhdr").write_text(
        "Brain Vision Data Exchange Header File Version 1.0\n[Common Infos]\nCodepage=UTF-8\nDataFile=test.eeg\nMarkerFile=test.vmrk\nDataFormat=BINARY\nDataOrientation=MULTIPLEXED\nNumberOfChannels=16\nSamplingInterval=6250\n[Binary Infos]\nBinaryFormat=IEEE_FLOAT_32\n[Channel Infos]\n"
        + channels
    )
    loaded, metadata = load_recording(tmp_path / "test.vhdr")
    np.testing.assert_allclose(loaded.get_data(), x, atol=1e-11)
    assert len(metadata["sha256"]) == 3


def test_invalid_quality():
    raw, _, _ = synthetic(seconds=10)
    raw._data[0, 0] = np.nan
    assert inspect_recording(raw)["errors"]


def test_config_and_mappings():
    with pytest.raises(TypeError):
        Config.from_dict({"typo": 1})
    assert physionet_metadata("S001R06.edf")["event_mapping"]["T2"] == "both_feet"
    assert physionet_metadata("S001R03.edf")["condition"] == "motor_execution"
    assert physionet_metadata("S001R01.edf")["condition"] == "eyes_open"
