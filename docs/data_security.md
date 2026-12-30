# Security model and limits

The workstation is for a trusted single researcher account. It uses safe YAML loading, rejects non-finite configuration numbers, bounds decoded input size (default 512 MiB), reads source headers lazily and scans QC in chunks. Full preprocessing, saved arrays and clustering still allocate memory; decoded size is not a process memory cap. Choose a smaller recording if memory is constrained. Batches bound surrogate allocations; configure `surrogate_batch` 1..1000.

Registry IDs are fixed hexadecimal strings and symlinked experiment directories are rejected. The release verifier rejects traversal, absolute/Windows/backslash paths, symlinks, duplicate members, oversized expanded archives, raw EEG and caches before extraction. The numerical archive utility enforces entry and expansion limits and uses `allow_pickle=False`. Object arrays are rejected. Application reports escape PDF markup and CSV formula prefixes. No general uploaded archive extraction is exposed by the UI.

Malformed native scientific files still enter MNE and its parsers: this is not an antivirus or hostile-file sandbox. Inspect untrusted sources in an isolated account/container. Same-account malicious replacement races and arbitrary OS access are outside the trust boundary. Source file names can reveal identities. Protected FIF split-file provenance requires review; BrainVision companion hashes are included, same-folder only.

`reports/launch/dependency_audit.json` records the actual advisory scan. No known advisories at scan time is not proof of absence of vulnerabilities. `dependency_licenses.json` inventories installed distribution metadata and license files; legal review remains required for redistribution of binaries and fonts. Re-run before every public release.
