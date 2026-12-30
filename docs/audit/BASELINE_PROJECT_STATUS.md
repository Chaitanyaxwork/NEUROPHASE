# NEUROPHASE 2.0 — project status

## Implemented capabilities
A working Python 3.12 research package, CLI and 13-page Streamlit application. EEG EDF/EDF+, single-file FIF and BrainVision ingestion; provenance and quality reports; copy-based filtering/referencing/resampling/channel selection; explicit optional ICA; padded artifact masks and event segmentation; synthetic generator; deliberate PhysioNet acquisition; immutable SQLite experiments, report generation, saved arrays, configuration export and numerical reruns.

## Scientific algorithms
Independent GFP/peak selection, polarity-invariant eigenvector K-means with multiple starts and empty-cluster handling, GEV, held-out K sensitivity, unsmoothed and duration-merged back-fitting, Hungarian matching and training-subject-only pooled templates. Sparse regularized Markov models (orders 0–6), aligned conditional entropy and CMI, lag MI, occupancy/dwell/recurrence, posterior transition intervals. First-order generative surrogate testing (primary), naive shuffle demonstration, empirical p-values and Monte Carlo uncertainty. Continuous log-bandpower ridge autoregression with training-only scaling. Participant-level paired permutations, bootstrap intervals, Cohen dz, Holm and BH.

## Executed validation
Development suite: **71 passed, 0 failed, 0 skipped** (reports/pytest.txt; final extracted-copy checks recorded separately). Mathematical recovery: minimum planted-map correlation 0.9998839; adjusted Rand 1.0 on the specified high-GFP subset. First-order calibration: 5/100 false positives, 95% exact binomial interval 1.643–11.283%; 199 surrogates per trial. Planted second-order detection: 20/20; bootstrap coverage 95/100. Known orders 0–3 tested. Signal filtering, phase extraction, resampling, annotation preservation, all three format roundtrips, zero-field handling, artifact gaps, polarity and explicit ICA executed.

Ruff and mypy executed successfully; mypy checks 15 source modules with untyped body checking, not fully strict public typing. Wheel and sdist built. Installed dependencies compatible. UI AppTest opened all 13 pages and exercised a full synthetic analytical workflow. CLI commands and numerical reproduction tested. Clean extracted-archive installation and actual server startup also passed; see release verification details below.

## Real-data investigations
Actual PhysioNet inventory discovered 109 subjects. Downloaded 20 recordings: S001–S005, runs 1–4. No raw EEG is included in the repository or ZIP. Four S001 pilot analyses used 1,000 first-order surrogates each. Motor execution had p=0.316683 (non-rejection). Pilot results are exploratory.

Exploratory Amendment A fit group templates only on S001–S004 and held out S005. Under unchanged artifact rules, 6/20 recordings had no clean segments; 14 were analyzed. Exclusions and all input hashes are recorded. Holm correction retains the planned family of 20, assigning unavailable outcomes no rejection. Seven retained recordings reject the fitted null after that correction, but this is not a population confirmation.

Only S001, S002 and S005 had both resting conditions: paired eyes-open minus closed CMI mean −0.018811 bits; bootstrap interval [−0.066050, 0.032904]; exact sign-flip p=0.75. S003 and S004 are explicitly missing pairs. On held-out S005, order-one log loss was 1.581534 bits versus 1.585167 for order two; higher order did **not** improve prediction. Continuous lag-three MSE 10.909755 was worse than lag-one 4.746548 and persistence 3.682463. These negative findings are retained. Feature-target count is 34, not 34 independent participants.

36 exploratory sensitivity combinations (K=3–6 × 0/20/40 ms duration merging × clock/jump/peak modes) were executed on S001R01 with 199 surrogates per combination; results and BH q-values are supplied. Do not treat these correlated analyses as independent replications.

Single-recording real-data rerun and synthetic rerun produced identical numerical results. The complete cohort rerun from final code also matched numerically, including input hashes. All studies remain exploratory: no large independent confirmatory cohort has been performed.

## Limitations and unsupported capabilities
Not a clinical system. No proof of universal null calibration or cortical ground truth. Surrogates preserve low-order properties asymptotically, not exact counts. Full Paper B/LEMON replication, exact word-preserving surrogates, semi-Markov nulls, automatic canonical naming, automatic optimal K, automatic ICA artifact labelling and PDF export are not implemented. Detailed limits: docs/limitations.md. Severe artifact exclusions restrict biological interpretation. Windows/Linux have a CI configuration but were not executed locally; native macOS ARM64 Python 3.12 was tested.

## Installation
From extracted NEUROPHASE: `python3.12 -m venv .venv`, activate `.venv/bin/activate`, `python -m pip install -r requirements-lock.txt`, then `python -m pip install '.[dev]'`. Run `neurophase demo --synthetic` and `neurophase app`. See README.md for all CLI commands, optional acquisition, cohort reproduction and GitHub publishing. Nothing has been pushed to GitHub.

## Release verification
**Passed: 15 executed independent release checks.** A candidate ZIP was inventoried, CRC/SHA-256 checked, extracted into a separate temporary directory, installed in a new Python 3.12 virtual environment with pinned dependencies, and tested. All 71 extracted-copy tests passed with zero failures/skips. Ruff, formatting, mypy, dependency compatibility, installed CLI help/version, full synthetic pipeline, saved outputs, numerical rerun and 100-repetition scientific calibration passed. An actual Streamlit process returned HTTP 200 and `ok` on its localhost health endpoint and was then stopped. Full outputs: reports/independent_verification.json and reports/extracted_pytest.txt.

The final archive adds this receipt and release-status documentation to the verified candidate. Its exact bytes are independently rechecked with a second clean installation; the final receipt is placed alongside the ZIP as RELEASE_VERIFICATION.json. This external receipt and ZIP checksum avoid self-referential hashes. The embedded receipt explicitly identifies the earlier candidate hash, not the final ZIP. Inventory is RELEASE_MANIFEST.json; the ZIP SHA-256 is external to avoid circular hashing. Raw datasets, private registries, caches, virtual environments and machine-specific source paths are excluded.
