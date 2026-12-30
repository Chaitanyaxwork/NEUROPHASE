# Null models and calibration

| Method | Preserves | Removes or changes | Use and limits |
|---|---|---|---|
| Fitted stationary first-order Markov (primary) | Fitted transition probabilities in expectation; each segment length | Higher-order dependence; exact counts and durations vary | Approximate parametric bootstrap, not a distribution-free exact test; separate simulated histories per trial |
| Shuffle (demonstration) | Per-segment occupancy and length | First-order and higher-order structure | Inappropriate primary test for dependence beyond first order |
| Exact transition conditioning (Python API) | Exact transitions, start/end, length, hence occupancy | Ordering beyond constraints, when alternatives exist | Uniform over admissible vertex sequences using completion counts; 2..32 samples; hard DP budget; no approximation fallback |

`neurophase.conditional_null.exact_transition_surrogates` samples each next vertex with probability proportional to the exact number of remaining completions. These probabilities telescope to 1 / number of admissible sequences. Edges are not labelled; multiplicity factors would overcount. Exhaustive enumeration of a small binary example tests support, counts and sampled frequencies. A single admissible sequence offers no power. This API is a bounded research utility, not the default EEG inferential engine or a full arbitrary-word-preserving implementation.

Literature review: von Wegner et al. 2025, DOI 10.1016/j.compbiomed.2025.110367; uShuffle, BMC Bioinformatics 9:192 (2008), https://doi.org/10.1186/1471-2105-9-192. General Euler walks are not automatically uniform; exact k-let sampling needs a proved sampler. Longer-word preservation and production-scale exact sampling are deferred, with no unsupported implementation claim.

A semi-Markov null would preserve fitted state-conditional dwell distributions and jump transitions while destroying dependence beyond those quantities. Censored first/last dwell periods, stationary length-biased initial residual times and sparse states require validated estimation. No semi-Markov hypothesis test is shipped: calibration and initial-boundary methodology remain a research blocker. Existing synthetic generator has variable dwell times; that does not make it a validated semi-Markov null test.

Launch protocol is frozen in `reports/launch/calibration_protocol.json`; raw p-values and exact binomial intervals are in calibration.json. Two key stationary regimes use 1,000 independent datasets and B=1,000 each. Stress regimes use 100 datasets. Reproduce with `python scripts/calibrate_launch.py`. Fixed seeds and batch size matter for numerical reproducibility; changing batch size changes RNG consumption, not the intended null. CMI2 is a lag-two conditional statistic, not an omnibus test of all possible long memory.

No universal calibration claim: six states with near-absorbing transitions and short sequences differ from the main grid; mixed transition regimes are deliberately nonstationary and should reject. State discovery uncertainty is not included. All observed results, including limitations and negative prediction results, are retained.
