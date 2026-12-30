# Security audit and threat boundary
Local, single-user trusted workstation; input files and their metadata remain untrusted. No authenticated network deployment is implemented. Do not claim isolation from arbitrary vulnerabilities inside EDF parsers or full compliance certification.

P1 actions: bounds before decoding large recordings; streaming QC; strict finite configurations and safe YAML; explicit allow_pickle=False plus archive-size validation; path containment/symlink rejection for experiment operations; portable ZIP path/expansion checks; escaped PDF metadata; atomic JSON writes; report exports with explicit no-overwrite; telemetry off in launcher; dependency advisory and full resolved dependency-license inventory. Retention must never touch original inputs. Exported annotation/subject metadata can still identify people: give the owner a precise privacy explanation and an explicit review step.

Dependency vulnerability findings are pending a live advisory scan. No absence-of-vulnerabilities claim is made from static inspection. Support contact, encryption-at-rest, institutional policies and security patch ownership require owner setup before paid operations.
