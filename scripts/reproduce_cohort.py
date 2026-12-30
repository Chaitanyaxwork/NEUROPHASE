"""Explicit acquisition/reproduction of exploratory protocol Amendment A."""

import argparse
from pathlib import Path

from neurophase.cohort import analyze_cohort
from neurophase.data import acquire

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    files = []
    for subject in ("S001", "S002", "S003", "S004", "S005"):
        missing = [r for r in (1, 2, 3, 4) if not (args.data / f"{subject}R{r:02}.edf").exists()]
        if missing and args.download:
            acquire(subject, missing, args.data)
        files.extend(args.data / f"{subject}R{r:02}.edf" for r in (1, 2, 3, 4))
    result = analyze_cohort(files, ["S005"], args.output)
    print(result["paired_eyes_open_minus_closed"])
