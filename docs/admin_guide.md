# Administration and release operations

Use a dedicated Python virtual environment and OS-controlled storage. Back up SQLite and experiment directories together while no jobs run. Original sources require separate backups. Reproduction depends on unchanged source bytes, configuration, version and dependencies. Keep the legacy 2.0 release for historical re-analysis.

The queue uses one local worker per process. CPU-heavy clustering stages are not forcibly killed; cancellation is checked between stages and surrogate batches. Interrupted-job recovery checks owner process liveness; PID reuse and missing owner metadata require manual review. No distributed execution or job resumption from partially computed arrays is promised.

Run pytest, Ruff, Mypy and `python -m build`; create the release with `python scripts/build_release.py`. Then independently verify that exact ZIP using `python scripts/verify_release.py dist/NEUROPHASE-LAUNCH-READY.zip --install --log /outside/archive-verification.json`. Any archive modification invalidates that receipt. Keep the SHA-256 and detached receipt beside the artifact.

Before publishing, review source ownership, dependency notices, screenshots, reports and paths; establish support and security contacts. Create an owner-controlled GitHub repository, add this clean source tree, inspect `git diff --cached`, commit, configure the remote, and push only after the owner's authorization. No repository has been published by this build. CI workflow availability is not evidence that remote CI ran.
