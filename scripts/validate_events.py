"""Real task-event pipeline validation; raw recordings stay outside the release."""

import json
import shutil
from pathlib import Path

import pandas as pd

from neurophase.config import Config
from neurophase.experiments import run
from neurophase.statistics import adjust, compare_participants


def main():
    rows = []
    outcomes = []
    for subject in ("S001", "S002"):
        for event in ("whole", "T0", "T1", "T2"):
            try:
                identifier, result = run(
                    Config(
                        source=str(Path("../validation-data") / f"{subject}R04.edf"),
                        n_init=5,
                        surrogates=1000,
                        k_range=[3, 4, 5],
                        events=[] if event == "whole" else [event],
                    ),
                    "../validation-runs",
                )
                out = Path("reports/launch/event_examples") / f"{subject}_{event}"
                out.mkdir(parents=True, exist_ok=True)
                for name in (
                    "report.pdf",
                    "report.md",
                    "results.json",
                    "metadata.json",
                    "config.json",
                    "models.csv",
                    "continuous.csv",
                    "trials.csv",
                    "analysis.png",
                    "microstates.png",
                ):
                    shutil.copyfile(Path("../validation-runs") / identifier / name, out / name)
                rows.append(
                    dict(
                        subject=subject,
                        event=event,
                        status="complete",
                        p_value=result["surrogate"]["p_value"],
                        accepted_trials=sum(t["exclusion"] is None for t in result["trials"]),
                        exclusions=[t for t in result["trials"] if t["exclusion"] is not None],
                    )
                )
                outcomes.append(
                    dict(
                        subject=subject,
                        condition=event,
                        value=result["surrogate"]["observed_cmi_bits"],
                    )
                )
            except Exception as exc:
                rows.append(dict(subject=subject, event=event, status="failed", error=str(exc)))
            print(subject, event, rows[-1]["status"], flush=True)
    comparisons = {}
    frame = pd.DataFrame(outcomes)
    for a, b in [("T1", "T0"), ("T2", "T0")]:
        try:
            comparisons[a + "-" + b] = compare_participants(frame, a, b)
        except ValueError as exc:
            comparisons[a + "-" + b] = {"unavailable": str(exc)}
    complete = [r for r in rows if r["status"] == "complete"]
    if complete:
        adjusted = adjust([r["p_value"] for r in complete] + [1.0] * (8 - len(complete)))
        for r, p in zip(complete, adjusted, strict=False):
            r["holm_planned_family_8"] = float(p)
    frame.to_csv("reports/launch/participant_event_outcomes.csv", index=False)
    Path("reports/launch/event_validation.json").write_text(
        json.dumps(
            {
                "scope": "Exploratory two-participant imagery-run pilot; state templates separately trained per experiment; compare CMI not state identity; no population claim",
                "runs": rows,
                "paired_comparisons": comparisons,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
