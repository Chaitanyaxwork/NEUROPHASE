# Troubleshooting
Use Python 3.12 and an isolated environment. The tested dependency lock is supplied; `pip check` should show no conflicts. If another platform cannot use the lock, install supported ranges with `pip install '.[dev]'` and rerun tests, recording the new environment.

No peaks/too little clean data: inspect QC, source units, chosen channels and artifact mask. Adjust thresholds only with justification and record the change. Never erase artifacts merely to obtain significance. Bad Nyquist settings raise errors; choose low-pass below both input and output Nyquist. A missing montage permits numerical analysis but cannot produce justified scalp maps.

Downloads can fail because of DNS, TLS or server resets. Retry only files not already present. Do not disable TLS verification. CLI error exit 2 means input/configuration/acquisition failure. Failed experiments remain marked failed. Missing source input prevents a rerun; reacquire matching files and verify hashes.

If a surrogate test rejects, examine dwell times, stationarity, smoothing, clean-data amount and K sensitivity. A null result is a valid result. Re-run calibration after changing estimators or surrogate generation.

Streamlit runs on localhost. If port 8501 is busy: `python -m streamlit run src/neurophase/interface.py --server.port 8502 --server.address 127.0.0.1`. Normal analysis requires no network. Never expose this local research app publicly with private EEG paths.
