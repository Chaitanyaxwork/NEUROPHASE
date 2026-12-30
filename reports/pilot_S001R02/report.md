# NEUROPHASE scientific report

**Exploratory single-recording pilot — no population inference.**

NEUROPHASE is an experimental computational neuroscience research platform. It is not intended for clinical diagnosis, neurological risk prediction, treatment selection or patient management.

## Design and provenance
Experiment: 628786393a1145258c0f381ef4fa3e57  
Participant: S001 (participant count: 1)  
Condition: eyes_closed  
Dataset: eegmmidb  
Input checksums and software versions: metadata.json. Configuration: config.json. Protocol: docs/research_protocol.md v1.0.

## Quality and preprocessing
8560 / 9760 samples excluded by explicit artifact mask or short-segment rule. No transitions span exclusions. All operations and QC warnings are in metadata.json. Channels retained: 64; sampling: 160.0 Hz. Original inputs were preserved.

## Microstates
K=4; 10 starts. Training GEV=0.70822; held-out GEV=0.67265. Templates fitted to training GFP peaks only. K sensitivity is saved in results.json. Template indices have no canonical anatomical identity. Smoothed and unsmoothed labels are both saved.

![Maps](microstates.png)
![EEG, labels, transitions and null](analysis.png)

## Neural grammar
Sequence mode for inference: **jump**, unsmoothed. Descriptive dwell times refer to clock mode; edge durations are censored. CMI statistic: I(S[t];S[t−2]|S[t−1]). Observed: 0.093880 bits. Mean fitted first-order null: 0.031775 bits. Excess: 0.062105 bits. Upper-tail Monte Carlo p=0.000999, B=1000. Monte Carlo tail-probability uncertainty: [0.0, 0.0036820838968656708]. Null 95% interval: [0.013708715928935012, 0.055056597885733465]; this is not an effect confidence interval.

This rejects the fitted homogeneous first-order null at unadjusted 0.05 for this recording. Population confirmation is **not performed**. Multiplicity must be applied across a study's prespecified family. Parameter estimation and stationarity assumptions make this an approximate parametric bootstrap. Non-geometric dwell times, artifacts and nonstationarity can cause rejection without demonstrating neural memory.

## Held-out prediction
Chronological split with gap, independent histories, identical target samples across orders. No participant-held-out claim.

| History order | Log loss (bits/target) | Accuracy | Targets |
|---|---|---|---|
| 0 | 1.97542 | 0.332 | 208 |
| 1 | 1.52115 | 0.514 | 208 |
| 2 | 1.51625 | 0.529 | 208 |
| 3 | 1.72792 | 0.370 | 208 |
| 4 | 1.88763 | 0.351 | 208 |

## Continuous cross-check
Window log bandpower, training-only scaling, ridge regression. These squared errors cannot be directly compared numerically with discrete log loss. Features do not represent hidden cortical states.

| History order | Held-out standardized MSE | Persistence MSE |
|---|---|---|
| 1 | 15.01353 | 17.35992 |
| 3 | 14.76582 | 17.35992 |

## Sensitivity and limits
K sensitivity and clock/jump/peak information estimates are in results.json. Smoothing is exploratory and never used for the primary p-value. A single subject cannot support a condition difference or generalisability claim. For task recordings, full-run outcomes include rest/task periods; use event segmentation for task-specific conclusions. Conditional inference does not include uncertainty in template discovery. Source datasets are not included in public exports.
