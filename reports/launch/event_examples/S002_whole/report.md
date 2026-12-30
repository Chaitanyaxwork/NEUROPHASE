# NEUROPHASE scientific report

**Exploratory single-recording pilot — no population inference.**

NEUROPHASE is an experimental computational neuroscience research platform. It is not intended for clinical diagnosis, neurological risk prediction, treatment selection or patient management.

## Design and provenance
Experiment: 5b70c9c4af654eb085c13869fdde0395  
Participant: S002 (participant count: 1)  
Condition: motor_imagery  
Dataset: eegmmidb  
Input checksums and software versions: metadata.json. Configuration: config.json. Software: 2.1.0. Protocol: 2.1. Selection: whole_recording. See config.json for exact event and preprocessing settings.

## Quality and preprocessing
4728 / 19680 samples excluded by explicit artifact mask or short-segment rule. No transitions span exclusions. All operations and QC warnings are in metadata.json. Channels retained: 64; sampling: 160.0 Hz. Original inputs were preserved.

## Microstates
K=4; 5 starts. Training GEV=0.54590; held-out GEV=0.47130. Templates fitted to training GFP peaks only. K sensitivity is saved in results.json. Template indices have no canonical anatomical identity. Smoothed and unsmoothed labels are both saved.

![Maps](microstates.png)
![EEG, labels, transitions and null](analysis.png)

## Neural grammar
Sequence mode for inference: **jump**, unsmoothed. Descriptive dwell times refer to clock mode; edge durations are censored. CMI statistic: I(S[t];S[t−2]|S[t−1]). Observed: 0.002558 bits. Mean fitted first-order null: 0.001651 bits. Excess: 0.000908 bits. Upper-tail Monte Carlo p=0.084915, B=1000. Monte Carlo tail-probability uncertainty: [0.06755274197058324, 0.10294299899173502]. Null 95% interval: [0.0007046953781252973, 0.0029241074891869]; this is not an effect confidence interval.

This does not reject the fitted homogeneous first-order null at unadjusted 0.05 for this recording. Population confirmation is **not performed**. Multiplicity must be applied across a study's prespecified family. Parameter estimation and stationarity assumptions make this an approximate parametric bootstrap. Non-geometric dwell times, artifacts and nonstationarity can cause rejection without demonstrating neural memory.

## Held-out prediction
Chronological split with gap, independent histories, identical target samples across orders. No participant-held-out claim.

| History order | Log loss (bits/target) | Accuracy | Targets |
|---|---|---|---|
| 0 | 2.00014 | 0.241 | 2694 |
| 1 | 1.58169 | 0.365 | 2694 |
| 2 | 1.58889 | 0.353 | 2694 |
| 3 | 1.60485 | 0.361 | 2694 |
| 4 | 1.63754 | 0.353 | 2694 |

## Continuous cross-check
Window log bandpower, training-only scaling, ridge regression. These squared errors cannot be directly compared numerically with discrete log loss. Features do not represent hidden cortical states.

| History order | Held-out standardized MSE | Persistence MSE |
|---|---|---|
| 1 | 2.20819 | 1.99408 |
| 3 | 1.42048 | 1.99408 |

## Sensitivity and limits
K sensitivity and clock/jump/peak information estimates are in results.json. Smoothing is exploratory and never used for the primary p-value. A single subject cannot support a condition difference or generalisability claim. For task recordings, full-run outcomes include rest/task periods; use event segmentation for task-specific conclusions. Conditional inference does not include uncertainty in template discovery. Raw arrays in local arrays.npz contain recording data: do not share them without authorization. PDF, CSV and JSON reports may also contain participant identifiers; review before sharing.
