# NEUROPHASE 2.1

**Local-first computational neuroscience and EEG research laboratory.**

A Python workstation for EEG microstates, neural-state temporal dependencies and reproducible computational experiments. Import EDF/FIF/BrainVision, inspect quality, discover states, select independent event trials, test a fitted first-order surrogate null and compare held-out models. Save PDF, CSV, JSON, Markdown, figures and exact configurations locally.

Research and education only. Not for diagnosis, seizure prediction, treatment, patient triage or individual clinical decisions. No clinical validation, regulatory approval or compliance certification is claimed.

## Start on macOS Apple Silicon

Install Python 3.12+, extract the ZIP into Downloads, then:

```sh
cd ~/Downloads/NEUROPHASE
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-lock.txt
python -m pip install --no-build-isolation .
neurophase --root results demo --synthetic --surrogates 99
neurophase app
```

Open http://127.0.0.1:8501. Start with synthetic data, inspect quality, run discovery and save a complete experiment. A 99-surrogate demo is not confirmatory-resolution evidence. See [installation](docs/installation.md) for wheel, Windows/Linux instructions and offline operation.

## Research workflow

Import → quality control → preprocessing → microstates → events/sequences → surrogate tests → participant comparison → experiment storage → reports.

New complete experiments isolate preprocessing across the chronological split. Old configurations load in explicit legacy mode to preserve historical behavior. Interactive previews are labelled whole-recording explorations. Event selection excludes boundary-crossing, overlapping or contaminated trials and never joins unrelated histories. Templates and model selection use training data; report held-out scores even when higher-order models do worse.

The primary null is an approximate fitted stationary Markov bootstrap. Nonstationarity, dwell structure and sparse sampling matter. Additional exact transition conditioning is available only as a bounded short-sequence Python utility. No production semi-Markov or full arbitrary-word surrogate test is claimed.

## Evidence and scope

The original 71-test baseline was reproduced before changes. Expanded tests, calibration and public-data examples are in `tests/` and `reports/launch/`. Two stationary-null calibration regimes used 1,000 datasets × 1,000 surrogates, yielding rejection rates 4.3% and 4.9%. Nonstationarity stress rejected in all 100 cases: significance is not proof of neural memory. The new two-participant event pilot retained six of eight attempted configurations; exclusions prevent paired event inference.

[Project status](PROJECT_STATUS.md) states all remaining limitations. Native Apple Silicon validation does not establish Windows/Linux support. The detached verification receipt validates only the exact archive SHA-256 it names. Historical 2.0 reports and receipts are retained as historical evidence and do not verify 2.1.

## Local data and operation

No mandatory login, cloud, paid API or telemetry. The launcher binds localhost and disables usage statistics. Explicit data acquisition and package installation use network access. SQLite and UUID experiment folders live under the chosen results directory. Raw arrays and reports may contain participant data: review exports before sharing. Retention deletes selected derived experiments, not original sources.

See [user guide](docs/user_guide.md), [events](docs/event_analysis.md), [null models](docs/null_models.md), [privacy](docs/privacy.md), [security](docs/data_security.md), [administrator guide](docs/admin_guide.md), [regulatory assessment](docs/regulatory/regulatory_assessment.md) and [launch kit](LAUNCH_KIT/README.md).

## Development and reproduction

```sh
python -m pytest -q
ruff check src tests scripts examples
ruff format --check src tests scripts examples
mypy src/neurophase
python -m build
python scripts/build_release.py
python scripts/verify_release.py dist/NEUROPHASE-LAUNCH-READY.zip --install --log ../verification.json
```

`neurophase --help` lists acquisition, inspection, experiments, reproduction and reporting commands. Real-data acquisition is explicit and raw datasets are not distributed. PhysioNet EEG Motor Movement/Imagery dataset v1.0.0: DOI 10.13026/C28G6P, ODC Attribution 1.0. Methods references and limitations are in docs/research_protocol.md and docs/null_models.md.

## License and commercialization

MIT license retained unchanged. Optional onboarding, training and research integrations are proposed services; no sales or institutional adoption is claimed. Internal pricing hypotheses are separated in docs/commercial. Ownership, licenses, legal classification, contracting entity and support contacts need qualified owner review before paid operations. Nothing has been pushed to GitHub or sent to prospective users.
