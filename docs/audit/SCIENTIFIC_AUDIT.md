# Scientific audit
Preserve: spatial centering/GFP, eigenvector updates, polarity equivalence, multiple starts, Hungarian matching, exact aligned CMI triples, independent segment histories, equal held-out targets, train-only ridge scaling, participant sign flips and declared null limitations. Tests exercise known examples and do not establish biological ground truth.

P1 SCI-01: split preprocessing is necessary for learned ICA and filter independence; default new experiments use isolated chronological partitions. Legacy 2.0 configurations remain explicitly reproducible under legacy preprocessing. Within-recording results are never called participant independent. For events, overlapping windows and split-crossing epochs must be excluded with reasons; baseline intervals need full clean coverage.

P1 SCI-02: whole-run motor conditions include rest. New event-specific reports must expose code, mapped task, interval, exclusions, pre/post context and trial counts. Trial means are not independent participant evidence.

P1 SCI-03: freeze expanded simulation regimes before results. At least 1,000 datasets for key homogeneous first-order regimes; stress tests vary length/state count/sparsity/nonstationarity and positive-control order. Retain failures and exact binomial intervals. Sparse data/estimated null parameters/nonstationarity prevent universal claims.

P2 SCI-04: published exact k-let methods need uniformity, not merely an Euler path. A bounded dynamic-programming conditional sampler is defensible for short sequences only; separately characterize duration-aware exploratory nulls. Main first-order method stays default. References: Haydock 2025 and von Wegner 2025 in existing bibliography; Jiang et al., uShuffle, doi:10.1186/1471-2105-9-192 (official indexed article inspected 2026-12-09).

Historical negative findings: paired resting p=0.75 on three pairs; higher-order models did not improve held-out S005 prediction. Preserve all original reports and explicitly distinguish new analyses.
