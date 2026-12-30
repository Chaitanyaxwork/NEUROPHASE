# Local data and privacy

NEUROPHASE processes files on the local computer. No login, recording upload, AI service, activation server or application telemetry is required. The launcher explicitly disables Streamlit usage statistics and binds 127.0.0.1. Dependency installation, explicit PhysioNet acquisition and operator-run vulnerability audits use the network; ordinary analysis can run offline after installation.

Original files remain at the selected source path. The chosen storage directory (default `results`) holds SQLite configuration paths and UUID experiment directories. `arrays.npz` includes original and processed EEG; `results.json`, reports and figures may identify participants. Failure messages may contain local paths. Public configuration exports remove the source directory but are not anonymization. Review every export before sharing. Never upload private recordings to a public issue.

Retention is user controlled: Experiment Manager offers explicit selection and confirmation before removing a non-running experiment. This removes its derived files and registry row, not the source recording. Backups, operating-system snapshots, temporary files and secure erasure remain the institution's responsibility. There is no timed deletion policy hidden in the application.

Use an encrypted OS volume, separate OS accounts, controlled backups and least-privilege folder permissions. The product has no multi-user authentication, encryption key management or audit trail suitable for regulated clinical hosting. Do not expose Streamlit publicly without a separately reviewed authenticated deployment. Local-first operation alone does not establish legal compliance.
