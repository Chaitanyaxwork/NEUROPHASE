# Audit resolution and residual risk

Baseline findings are retained in the five audit documents; this is their release disposition.

| Finding | Resolution/evidence | Remaining boundary |
|---|---|---|
| SCI01 leakage | split preprocessing, training ICA, per-segment peaks; perturb-heldout isolation test | legacy configs and labelled UI preview retain old behavior |
| SCI02 events | independent trials, baselines, exclusions, reports; synthetic annotation integration and real R04 pilot | short contaminated data can fail; no population event claim |
| SCI03 calibration | 2×1,000 stationary datasets, B1,000; 4 stress/power regimes | finite grid, no universal claim |
| SCI04 alternative nulls | uniform bounded DP sampler, exhaustive test | semi-Markov/arbitrary-word tests deferred until validated |
| PROD01 state/provenance | saved synthetic source seed, downstream invalidation, explicit preview labels | saved experiment reruns from source; no arbitrary intermediate restore |
| PROD02 reliability | atomic metadata writes, status/failure, cooperative background jobs, dead-owner recovery, cancellation tests | same-process abandoned state and PID reuse need operator review |
| PROD03 export/workflow | PDF/CSV, import inspection, event page, reopen/retention, launch guide | no unattended retention or multi-user service |
| SEC01 resources | lazy reader, chunk QC, decoded limit, configurable batches, measured benchmarks | no hard process RSS cap or full out-of-core pipeline |
| SEC02 paths | symlink/containment checks, explicit IDs | trusted single-user filesystem; no same-account hostile race defense |
| SEC03 archives | extraction expansion/entry/portable path guards, safe NPZ | parsers are not a hostile-file sandbox |
| SEC04 types | scalar/list/finite validation, regression tests | valid inputs can still exceed algorithmic capacity |
| SEC05 telemetry/dependencies | launcher flag, advisory scan, license inventory | not a compliance certification; owner must resolve license-text gaps |
| REL01 packaging | versioned build, bounded extraction, detached failure receipt, Windows executable names | exact final receipt must be regenerated after any ZIP modification |
| REL02 platforms | CI matrix and honest documentation | native Windows/Linux/Intel execution unavailable |
| BUS01 commercialization | research/legal/market docs, MIT maintained, launch drafts | entity, ownership, contacts, contracts and customer validation require owner/external evidence |

No unresolved demonstrated P0 mathematical defect is known from executed tests. Remaining external P1 gates are not silently marked passed. This is a research evaluation distribution, not an unconditional paid-commercial compliance attestation.
