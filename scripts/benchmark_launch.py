"""Measured CPU loading/preprocessing envelope in isolated processes."""

import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def child(channels, seconds):
    from threading import Event, Thread

    import mne
    import numpy as np
    import psutil

    from neurophase.config import Preprocessing
    from neurophase.data import load_recording
    from neurophase.preprocessing import preprocess_split

    process = psutil.Process()
    maximum = [process.memory_info().rss]
    stop = Event()

    def sample():
        while not stop.wait(0.02):
            maximum[0] = max(maximum[0], process.memory_info().rss)

    monitor = Thread(target=sample)
    monitor.start()
    start = time.perf_counter()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            raw = mne.io.RawArray(
                np.random.default_rng(440).normal(0, 10e-6, (channels, seconds * 160)),
                mne.create_info(channels, 160, "eeg"),
                verbose="ERROR",
            )
            path = Path(tmp) / "benchmark_raw.fif"
            raw.save(path, overwrite=False, verbose="ERROR")
            del raw
            loading = time.perf_counter()
            loaded, _ = load_recording(path)
            loaded_seconds = time.perf_counter() - loading
            preprocessing = time.perf_counter()
            _, clean, _, _ = preprocess_split(loaded, Preprocessing(), 0.6)
            preprocessing_seconds = time.perf_counter() - preprocessing
            print(
                json.dumps(
                    dict(
                        channels=channels,
                        seconds=seconds,
                        load_qc_seconds=loaded_seconds,
                        preprocessing_seconds=preprocessing_seconds,
                        total_including_fixture_seconds=time.perf_counter() - start,
                        peak_rss_mib=maximum[0] / 1024**2,
                        clean_samples=int(clean.sum()),
                    )
                )
            )
    finally:
        stop.set()
        monitor.join()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        child(int(sys.argv[1]), int(sys.argv[2]))
    else:
        rows = []
        for channels, seconds in [(16, 60), (64, 600), (64, 1800)]:
            result = subprocess.run(
                [sys.executable, __file__, str(channels), str(seconds)],
                capture_output=True,
                text=True,
                check=True,
                env=dict(os.environ, OPENBLAS_NUM_THREADS="1"),
            )
            rows.append(json.loads(result.stdout.strip().splitlines()[-1]))
        Path("reports/launch/benchmarks.json").write_text(
            json.dumps(
                dict(
                    platform=platform.platform(),
                    processor=platform.machine(),
                    scope="Synthetic FIF loading/QC and isolated preprocessing; not full clustering/surrogate throughput; peak RSS includes fixture generation",
                    results=rows,
                ),
                indent=2,
            )
        )
