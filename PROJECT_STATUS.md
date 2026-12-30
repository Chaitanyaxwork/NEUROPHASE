# NEUROPHASE 2.1 — research launch evaluation

Native platform validated: Apple Silicon macOS, Python 3.12.16. Original 2.0 source/archive retained separately; 71 baseline tests reproduced before edits. 93 tests pass in the working release; Ruff and Mypy pass. Six real-data PDFs were rendered and visually inspected. Final release verification is a detached receipt tied to the exact ZIP hash, not this status narrative.

## Implemented

Independent T0/T1/T2 annotation trials, pre/post windows, per-trial baseline and exclusion audit; chronological partition preprocessing with training-only optional ICA; per-segment peak selection; preserved legacy mode for old configurations. Original clustering, Markov models, cohort and statistical APIs retained. Exact short-sequence transition-conditioning API added with exhaustive support tests; primary fitted first-order Markov null remains.

Reports: PDF, CSV, JSON, Markdown, PNG, configuration and reproduction metadata. Continuous prediction now includes conditional moving-block bootstrap intervals in new experiments. Fourteen-page Streamlit workstation includes import inspection, event selection, background jobs, cooperative cancellation, dead-process recovery, reopened configurations and explicit retention. Lazy recording reads, chunk QC, allocation limits, bounded NPZ loading, stricter configuration validation, safe release extraction and launcher telemetry controls are included.

## Calibration evidence

All regimes use 1,000 surrogate draws per dataset. Two key regimes each use 1,000 independent datasets; stress/power regimes use 100. Reproducible script and full p-values are included.

| Regime | Datasets | Rejections | Rate | Exact binomial 95% interval |
|---|---:|---:|---:|---|
| binary_stationary | 1000 | 43 | 0.043 | 0.031–0.057 |
| four_state_stationary | 1000 | 49 | 0.049 | 0.036–0.064 |
| short_sparse | 100 | 7 | 0.070 | 0.029–0.139 |
| nonstationary_stress | 100 | 100 | 1.000 | 0.964–1.000 |
| order2_power | 100 | 100 | 1.000 | 0.964–1.000 |
| order3_stress_cmi2 | 100 | 51 | 0.510 | 0.408–0.611 |

Nonstationarity rejection does not establish neural memory. Short sparse data and longer-order alternatives are not universally calibrated or detected. No external methodology replication claim is made.

## Real-data evidence and limits

Historical 2.0 pilot retained: 20 recordings considered, 14 analyzed; paired eyes-open/eyes-closed complete participants S001/S002/S005, mean CMI difference -0.01881105 bits, p=0.75. Higher-order held-out discrete scores did not improve on order one; continuous lag-three prediction did not improve over simpler baselines. These remain historical protocol-1 results, not silently rerun 2.1 claims.

2.1 event pilot: S001 and S002 imagery run R04, whole/T0/T1/T2 attempted separately. Six complete configurations; S001 T1/T2 lacked enough clean training/held-out peaks. Paired T1–T0 and T2–T0 comparisons are unavailable because fewer than two complete participant pairs remain. Failed configurations stay in event_validation.json and multiplicity uses the planned family of eight. This is a workflow pilot, not population evidence. Source hashes and exclusions are recorded; raw EEG is excluded from the release.

## Performance and security

Measured CPU FIF loading/QC plus preprocessing on synthetic 16-channel 60-second, 64-channel 10-minute and 64-channel 30-minute records: approximately 0.11, 0.36 and 1.17 seconds. Process peak RSS approximately 116, 319 and 734 MiB, including fixture generation. Not a full clustering/surrogate benchmark or a claimed speedup. See exact timings and platform in reports/launch/benchmarks.json.

Advisory scan found no known vulnerabilities in the installed environment on 2026-12-09. It is not a penetration test. Dependency license metadata/text inventory is included; three distributions had no discoverable license text in their installed package and remain explicit owner review items. MIT project license unchanged.

## Remaining gates and limitations

- Windows/Linux/Intel Mac have instructions and CI configuration, but no native execution evidence in this session.
- Semi-Markov and scalable arbitrary-word-preserving tests remain deferred pending methodology and calibration; bounded exact transition sampling is not a substitute for all sequences.
- Complete event experiments require enough continuous-history windows; short or artifact-heavy trials fail explicitly. Interactive previews are labelled whole-recording explorations.
- Decoded limits are not hard RSS caps; full preprocessing and arrays still occupy memory. Cooperative cancellation cannot interrupt every numerical kernel. No distributed or crash-resume computation is promised.
- Source ownership, redistribution rights, entity/tax setup, support/security contacts, customer validation and jurisdiction-specific legal review remain owner dependencies before paid operations. No approval, certification, sales, customers or GitHub publication is claimed.

The filename NEUROPHASE-LAUNCH-READY.zip denotes the requested deliverable. Readiness is for a documented research evaluation release, not a claim of commercial legal compliance or clinical readiness.
