# Baseline engineering audit — 2026-12-09
Source of truth: unchanged NEUROPHASE 2.0 ZIP, SHA-256 6ae5dc0021962b6db7f81cdf74c5b04dad8c75fafb15042cb4be0efe3eaca8bc. Extracted to a separate working tree. The original archive remains recoverable. baseline_inventory.json records every original file hash; report_inventory.json inventories historical scientific outputs. All 15 source modules, tests, configuration, release scripts, examples and documentation were inspected; JSON reports were parsed and their scientific outcomes reviewed. No historical numerical results will be rewritten to improve marketing.

## Findings before implementation
| ID | Priority | Evidence / correction required |
|---|---|---|
| SCI-01 | P1 | Experiment runner preprocesses full recording before its split. Optional ICA therefore learns from held-out samples; zero-phase filters can span the split. Add explicit split-isolated processing and retain labelled legacy reproduction. |
| SCI-02 | P1 | event_segments only returns ranges. No integrated event trial selection, baseline, exclusion/split handling or trial report. |
| SCI-03 | P1 | Calibration covers only 100 binary null trials in the stored report. Expand prespecified regimes and report binomial uncertainty, including failure regimes. |
| SCI-04 | P2 | Exact-count and duration-aware nulls absent. Add only separately validated, bounded methods; never imply random Euler traversal is uniform. |
| PROD-01 | P1 | Session preview seed can differ from saved synthetic seed; upstream changes leave parameter/result provenance ambiguous. Track settings, invalidate dependent outputs and disclose preview versus saved execution. |
| PROD-02 | P1 | Failed jobs have only an error type; interrupted jobs remain running. Need atomic status, progress, cooperative cancellation and recovery. |
| PROD-03 | P1 | PDF and CSV exports, practical import guidance, restore/reopen and retention absent. |
| SEC-01 | P1 | Eager file loading and full-array QC have no allocation guard; add lazy header inspection, chunked QC and decoded-memory limits. |
| SEC-02 | P1 | Registry ID regex does not reject symlink escape; add containment checks before read/export/delete. |
| SEC-03 | P1 | ZIP validator lacks expansion limits and cross-platform backslash/drive-name rejection. |
| SEC-04 | P1 | NaN/Infinity and scalar types are incompletely rejected by dataclass configuration checks. |
| SEC-05 | P1 | Telemetry disable only lives in checkout config; installed launcher must explicitly disable it. Dependency advisory and license audits absent. |
| REL-01 | P1 | Version and archive name hardcoded; verification receipts not written on failure; platform executable suffixes incomplete. |
| REL-02 | P2 | No native Windows/Linux evidence; retain CI targets without claiming verified support. |
| BUS-01 | P1 | Commercial positioning, rights review, support terms and jurisdiction assessment absent. No business entity/support contact can be invented. |

No baseline P0 mathematical defect demonstrated at audit time. P1 changes are release gates; a passing baseline does not resolve the findings. Reproduction status is recorded in reports/launch/baseline_pytest.txt. A first invocation while dependency installation was still running correctly failed for missing pytest; it is not counted as a test run.
