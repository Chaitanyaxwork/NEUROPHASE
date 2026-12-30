# NEUROPHASE scientific report

**Exploratory single-recording pilot — no population inference.**

NEUROPHASE is an experimental computational neuroscience research platform. It is not intended for clinical diagnosis, neurological risk prediction, treatment selection or patient management.

## Design and provenance
Experiment: bdd98e95bdad4b4da8567021c9545328  
Participant: S001 (participant count: 1)  
Condition: motor_execution  
Dataset: eegmmidb  
Input checksums and software versions: metadata.json. Configuration: config.json. Protocol: docs/research_protocol.md v1.0.

## Quality and preprocessing
17982 / 20000 samples excluded by explicit artifact mask or short-segment rule. No transitions span exclusions. All operations and QC warnings are in metadata.json. Channels retained: 64; sampling: 160.0 Hz. Original inputs were preserved.

## Microstates
K=4; 10 starts. Training GEV=0.65250; held-out GEV=0.55894. Templates fitted to training GFP peaks only. K sensitivity is saved in results.json. Template indices have no canonical anatomical identity. Smoothed and unsmoothed labels are both saved.

![Maps](microstates.png)
![EEG, labels, transitions and null](analysis.png)

## Neural grammar
Sequence mode for inference: **jump**, unsmoothed. Descriptive dwell times refer to clock mode; edge durations are censored. CMI statistic: I(S[t];S[t−2]|S[t−1]). Observed: 0.020000 bits. Mean fitted first-order null: 0.017793 bits. Excess: 0.002206 bits. Upper-tail Monte Carlo p=0.316683, B=1000. Monte Carlo tail-probability uncertainty: [0.28726221195132196, 0.34582560760668785]. Null 95% interval: [0.008086611804030742, 0.031064429447233796]; this is not an effect confidence interval.

This does not reject the fitted homogeneous first-order null at unadjusted 0.05 for this recording. Population confirmation is **not performed**. Multiplicity must be applied across a study's prespecified family. Parameter estimation and stationarity assumptions make this an approximate parametric bootstrap. Non-geometric dwell times, artifacts and nonstationarity can cause rejection without demonstrating neural memory.

## Held-out prediction
Chronological split with gap, independent histories, identical target samples across orders. No participant-held-out claim.

| History order | Log loss (bits/target) | Accuracy | Targets |
|---|---|---|---|
| 0 | 2.02642 | 0.276 | 490 |
| 1 | 1.66707 | 0.335 | 490 |
| 2 | 1.85522 | 0.333 | 490 |
| 3 | 1.93030 | 0.312 | 490 |
| 4 | 2.04409 | 0.308 | 490 |

## Continuous cross-check
Window log bandpower, training-only scaling, ridge regression. These squared errors cannot be directly compared numerically with discrete log loss. Features do not represent hidden cortical states.

| History order | Held-out standardized MSE | Persistence MSE |
|---|---|---|
| 1 | 1.92531 | 2.70213 |
| 3 | 1.80027 | 2.70213 |

## Sensitivity and limits
K sensitivity and clock/jump/peak information estimates are in results.json. Smoothing is exploratory and never used for the primary p-value. A single subject cannot support a condition difference or generalisability claim. For task recordings, full-run outcomes include rest/task periods; use event segmentation for task-specific conclusions. Conditional inference does not include uncertainty in template discovery. Source datasets are not included in public exports.
