# Limitations and unsupported claims
This is research software, not a clinically validated product. Tests validate defined mathematical examples and workflow mechanics, not a universal neuroscience interpretation.

- Published first-order generative null logic is independently implemented; the full Paper B LEMON experiment and original implementation are not reproduced. Exact transition-count/word-preserving surrogates and semi-Markov nulls are not implemented. Naive shuffling is never the default.
- Stationarity is assumed by the primary null. Estimating parameters from the tested sequence yields an approximate parametric bootstrap. Calibration is measured on a finite simulation grid, not proven for arbitrary sparse, nonstationary data. No claim that CMI rejection uniquely identifies neural memory.
- Finite-sample entropy bias, state discretization, artifact thresholds and temporal preprocessing affect outcomes. Censoring of boundary dwell durations is flagged. Information rate estimates are finite-history plug-in estimates.
- K selection exposes held-out GEV, stability and duplicate-map similarity. There is no validated automatic optimal-K decision, canonical-state identification or confidence interval for anatomical correspondence.
- Microstate smoothing is a documented greedy neighboring-state merge, not a hidden semi-Markov model. Isolated segments shorter than a requested minimum remain unchanged when no valid neighbor exists.
- EEG preprocessing is a configurable baseline, not an automated expert artifact adjudicator. Severe artifact exclusions in the pilot limit representativeness. ICA exclusions require researcher judgment; no automatic EOG labeling.
- Default experiments are whole-run. Task-specific analysis requires explicit annotation segmentation. No default transition crosses removed gaps, trials supplied separately or recording boundaries.
- Continuous analysis is linear ridge prediction of window log-bandpower. It tests a different observable and does not reconstruct latent neural states. Chronological holdout alone does not test participant generalisation; cohort API uses explicit held-out subjects.
- Real-data studies are exploratory and small. Amendment A followed the S001 pilot; no independent large-cohort confirmatory study is claimed. A paired five-person exact test has very limited p-value resolution.
- BrainVision companions must be local to the header; split FIF provenance is not supported. Standard montage is automatically attached only for recognized PhysioNet names. EDF export is tested through an optional development dependency.
- Report export is Markdown/JSON/PNG, not typeset PDF. No cloud, clinical classifier, deep learning, automated ICA component labelling or external AI service.
- Static checking uses mypy with untyped function-body checking; it is not a fully strict typed public API. Native macOS ARM64 Python 3.12 was executed; Windows/Linux are CI targets but not claimed locally verified.
