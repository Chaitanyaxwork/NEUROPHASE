# Executed research findings
These studies are exploratory; see protocol v1.0 and Amendment A. Data: Schalk (2009), EEG Motor Movement/Imagery Dataset v1.0.0, https://doi.org/10.13026/C28G6P. Raw recordings are not redistributed.

The S001 pilot includes eyes open, eyes closed, execution and imagery. Four separate fits use training-only discovery and chronological holdout; all primary inference uses unsmoothed jump sequences. Raw p-values are 0.015984, 0.000999, 0.316683 and 0.000999 respectively. Holm across these four gives 0.031968, 0.003996, 0.316683 and 0.003996. A rejected stationary first-order null does not establish a unique neural-memory mechanism.

The follow-up cohort planned 20 recordings from five participants. The frozen artifact rule left 14 recordings; six exclusions are retained in the report. Training templates used only S001–S004, and S005 was held out. Seven recording-level tests rejected after Holm across the planned 20-test family. The paired resting-condition analysis retained only three complete subjects and did not reject (p=0.75; mean difference −0.018811 bits). This is too small for strong conclusions.

Held-out S005 discrete log loss did not improve from order one (1.581534 bits) to order two (1.585167), three (1.584127) or four (1.591636). The continuous lag-three model also performed worse than lag one and persistence. Thus the implemented experiment does not demonstrate reproducible higher-order predictive generalisation. Negative findings are reported normally.

Sensitivity results vary across representation, K and smoothing. These are correlated model choices on one recording; they cannot establish robustness across people. Full tables, exclusions, hashes and null distributions are in the JSON reports. The strongest supported conclusion is that the pipeline executes reproducibly and exposes its assumptions; biological conclusions remain tentative.
