"""Cooperative local background jobs; no telemetry or external worker service."""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from threading import Event
from typing import Any

from neurophase.experiments import Registry, run, write_json

POOL = ThreadPoolExecutor(max_workers=1, thread_name_prefix="neurophase")


@dataclass
class Job:
    cancel: Event = field(default_factory=Event)
    stage: str = "Queued"
    fraction: float = 0.0
    future: Any = None

    def update(self, stage, fraction):
        self.stage, self.fraction = stage, fraction


def submit(config, root):
    job = Job()
    job.future = POOL.submit(run, config, root, job.update, job.cancel)
    return job


def recover(root):
    """Mark only dead-process jobs interrupted; never stop an active PID."""
    registry = Registry(root)
    recovered = []
    for row in registry.list():
        if row["status"] != "running":
            continue
        folder = registry.path(row["id"])
        progress = folder / "progress.json"
        if not progress.exists():
            continue  # no owner evidence: do not guess
        pid = json.loads(progress.read_text()).get("pid")
        try:
            os.kill(int(pid), 0)
        except ProcessLookupError:
            with registry.connect() as db:
                db.execute("UPDATE experiments SET status='interrupted' WHERE id=?", (row["id"],))
            write_json(
                folder / "failure.json",
                {
                    "status": "interrupted",
                    "message": "Owner process exited; restart from saved configuration",
                },
            )
            recovered.append(row["id"])
        except (PermissionError, TypeError, ValueError):
            pass
    return recovered


def delete_experiment(root, identifier):
    """Explicit user-selected retention; never remove original recordings."""
    import shutil

    registry = Registry(root)
    row = next((r for r in registry.list() if r["id"] == identifier), None)
    if not row or row["status"] == "running":
        raise ValueError("Cannot delete unknown or running experiment")
    folder = registry.path(identifier)
    shutil.rmtree(folder)
    with registry.connect() as db:
        db.execute("DELETE FROM experiments WHERE id=?", (identifier,))
