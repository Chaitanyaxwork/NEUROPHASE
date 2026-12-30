# NEUROPHASE scientific report

**Exploratory single-recording pilot — no population inference.**

NEUROPHASE is an experimental computational neuroscience research platform. It is not intended for clinical diagnosis, neurological risk prediction, treatment selection or patient management.

## Design and provenance
Experiment: 8ec5b33b3b9a4505800809c8f0f0a892  
Participant: S001 (participant count: 1)  
Condition: motor_imagery  
Dataset: eegmmidb  
Input checksums and software versions: metadata.json. Configuration: config.json. Software: 2.1.0. Protocol: 2.1. Selection: whole_recording. See config.json for exact event and preprocessing settings.

## Quality and preprocessing
9987 / 20000 samples excluded by explicit artifact mask or short-segment rule. No transitions span exclusions. All operations and QC warnings are in metadata.json. Channels retained: 64; sampling: 160.0 Hz. Original inputs were preserved.

## Microstates
K=4; 5 starts. Training GEV=0.64075; held-out GEV=0.56505. Templates fitted to training GFP peaks only. K sensitivity is saved in results.json. Template indices have no canonical anatomical identity. Smoothed and unsmoothed labels are both saved.

![Maps](microstates.png)
![EEG, labels, transitions and null](analysis.png)

## Neural grammar
Sequence mode for inference: **jump**, unsmoothed. Descriptive dwell times refer to clock mode; edge durations are censored. CMI statistic: I(S[t];S[t−2]|S[t−1]). Observed: 0.008006 bits. Mean fitted first-order null: 0.003402 bits. Excess: 0.004604 bits. Upper-tail Monte Carlo p=0.000999, B=1000. Monte Carlo tail-probability uncertainty: [0.0, 0.0036820838968656708]. Null 95% interval: [0.001476560216003353, 0.006355629774451854]; this is not an effect confidence interval.

This rejects the fitted homogeneous first-order null at unadjusted 0.05 for this recording. Population confirmation is **not performed**. Multiplicity must be applied across a study's prespecified family. Parameter estimation and stationarity assumptions make this an approximate parametric bootstrap. Non-geometric dwell times, artifacts and nonstationarity can cause rejection without demonstrating neural memory.

## Held-out prediction
Chronological split with gap, independent histories, identical target samples across orders. No participant-held-out claim.

| History order | Log loss (bits/target) | Accuracy | Targets |
|---|---|---|---|
| 0 | 2.00004 | 0.259 | 1434 |
| 1 | 1.58881 | 0.336 | 1434 |
| 2 | 1.59133 | 0.369 | 1434 |
| 3 | 1.63278 | 0.331 | 1434 |
| 4 | 1.72594 | 0.337 | 1434 |

## Continuous cross-check
Window log bandpower, training-only scaling, ridge regression. These squared errors cannot be directly compared numerically with discrete log loss. Features do not represent hidden cortical states.

| History order | Held-out standardized MSE | Persistence MSE |
|---|---|---|
| 1 | 2.01033 | 2.15509 |
| 3 | 1.56783 | 2.15509 |

## Sensitivity and limits
K sensitivity and clock/jump/peak information estimates are in results.json. Smoothing is exploratory and never used for the primary p-value. A single subject cannot support a condition difference or generalisability claim. For task recordings, full-run outcomes include rest/task periods; use event segmentation for task-specific conclusions. Conditional inference does not include uncertainty in template discovery. Raw arrays in local arrays.npz contain recording data: do not share them without authorization. PDF, CSV and JSON reports may also contain participant identifiers; review before sharing.
