# Algorithm guide
See scientific_methods.md for definitions and source citations. Code entry points:
- `data.load_recording`, `inspect_recording`, `synthetic`, `acquire`.
- `preprocessing.preprocess`: copy, select, reference, filter, optional explicit ICA, resample, padded artifact mask.
- `microstates.cluster`, `backfit`, `align`, `group_templates`, `selection`.
- `syntax.Markov`, `compare_orders`, `information`, `cmi2`, `mutual_information`, `sequence_statistics`.
- `surrogates.surrogate_test`: batched Markov Monte Carlo; deterministic seed, finite-length null and Monte Carlo interval.
- `continuous.features`, `benchmark`: train-only scaling, independent recording histories and same held-out targets.
- `statistics.compare_participants`, `paired_test`, `bootstrap_mean`, `adjust`.
- `cohort.analyze_cohort`: explicit subject split, equal-subject training templates, held-out people, per-subject condition contrasts.
- `experiments.run`, `reproduce`: immutable folders and local registry; public metadata uses basenames.

The algorithm is CPU-only. Runtime grows with channels squared during clustering and sequence length × surrogate count during inference. The engine limits peak samples, Markov order and K in experiment configs. Sparse Markov contexts use dictionaries; exact CMI2 uses a K³ count tensor. Higher-history information uses observed tuples rather than dense K^order arrays.

Stability across initializations is descriptive, not a confidence interval for correspondence. Match margins may be negative when the global assignment chooses a locally non-best match: this signals ambiguous correspondence. Cross-validation GEV is descriptive and does not automatically choose K; the protocol fixes a primary K and exposes alternatives. Global convergence is not guaranteed. Duplicate/degenerate template solutions remain visible through pairwise similarity.
