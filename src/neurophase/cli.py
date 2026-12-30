"""Local research command-line interface."""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from neurophase import __version__
from neurophase.config import Config, Preprocessing
from neurophase.data import acquire, discover_local, discover_remote, load_recording, synthetic
from neurophase.experiments import Registry, compare_experiments, reproduce, run, write_json
from neurophase.microstates import backfit, cluster, peaks
from neurophase.preprocessing import preprocess
from neurophase.syntax import information, segments_from_labels, sequence_statistics
from neurophase.validation import validate


def parser():
    p = argparse.ArgumentParser(
        prog="neurophase",
        description="Local EEG neural-state grammar research. Not clinical software.",
    )
    p.add_argument("--root", default="results", help="Local experiment registry/output directory")
    subs = p.add_subparsers(dest="command", required=True)
    subs.add_parser("version", help="Print package version")
    inspect = subs.add_parser("inspect", help="Inspect EDF/FIF/BrainVision quality and provenance")
    inspect.add_argument("recording")
    for command in ("preprocess", "discover-states", "analyze-sequence"):
        sub = subs.add_parser(command, help=f"Run {command} on a recording")
        sub.add_argument("recording")
        sub.add_argument("--output", required=True, help="New output path; never overwritten")
        sub.add_argument("--k", type=int, default=4)
    demo = subs.add_parser("demo", help="Run explicitly synthetic end-to-end experiment")
    demo.add_argument("--synthetic", required=True, action="store_true")
    demo.add_argument("--surrogates", type=int, default=99)
    experiment = subs.add_parser("run-experiment", help="Run a validated YAML/JSON experiment")
    experiment.add_argument("config")
    experiments = subs.add_parser("experiments", help="List or compare immutable experiments")
    exp_sub = experiments.add_subparsers(dest="action", required=True)
    exp_sub.add_parser("list")
    cmp = exp_sub.add_parser("compare")
    cmp.add_argument("ids", nargs="+")
    for command in ("reproduce", "report", "export-config"):
        sub = subs.add_parser(command)
        sub.add_argument("id")
    validation = subs.add_parser("validate", help="Execute scientific simulation/calibration suite")
    validation.add_argument("--output", default="validation.json")
    validation.add_argument("--repetitions", type=int, default=100)
    validation.add_argument("--surrogates", type=int, default=199)
    data = subs.add_parser(
        "dataset", help="Explicit acquisition and inventory; never runs at app startup"
    )
    ds = data.add_subparsers(dest="action", required=True)
    ds.add_parser("remote-inventory")
    local = ds.add_parser("local-inventory")
    local.add_argument("directory")
    download = ds.add_parser("download")
    download.add_argument("subject")
    download.add_argument("runs", nargs="+", type=int)
    download.add_argument("--destination", required=True)
    subs.add_parser("app", help="Launch local Streamlit workstation")
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        command = args.command
        result: Any = None
        if command == "version":
            result = __version__
        elif command == "inspect":
            _, result = load_recording(args.recording)
        elif command in ("preprocess", "discover-states", "analyze-sequence"):
            output = Path(args.output)
            if output.exists() or output.with_suffix(".operations.json").exists():
                raise FileExistsError("Output exists; choose a new path")
            raw = (
                synthetic()[0]
                if args.recording == "synthetic"
                else load_recording(args.recording)[0]
            )
            out, clean, log = preprocess(raw, Preprocessing())
            if command == "preprocess":
                if output.suffix != ".fif":
                    raise ValueError("Preprocessing output must end in .fif")
                out.save(output, overwrite=False, verbose="ERROR")
                write_json(output.with_suffix(".operations.json"), log)
            else:
                x = out.get_data()
                fit = cluster(x[:, peaks(x, out.info["sfreq"], clean=clean)], k=args.k)
                labels = backfit(fit.maps, x, clean)[0]
                segments = segments_from_labels(labels)
                result = {"maps": fit.maps.tolist(), "labels": labels.tolist(), "gev": fit.gev}
                if command == "analyze-sequence":
                    result.update(
                        {
                            "sequence": sequence_statistics(segments, args.k, out.info["sfreq"]),
                            "information": information(segments, 2),
                        }
                    )
                write_json(output, result)
            result = {"saved": str(output)}
        elif command == "demo":
            identifier, _ = run(Config(surrogates=args.surrogates), args.root)
            result = {"experiment_id": identifier, "synthetic": True}
        elif command == "run-experiment":
            identifier, _ = run(Config.load(args.config), args.root)
            result = {"experiment_id": identifier}
        elif command == "experiments":
            result = (
                Registry(args.root).list()
                if args.action == "list"
                else compare_experiments(args.ids, args.root)
            )
        elif command == "reproduce":
            identifier, equal = reproduce(args.id, args.root)
            result = {"experiment_id": identifier, "numeric_results_equal": equal}
            if not equal:
                print(json.dumps(result))
                return 1
        elif command in ("report", "export-config"):
            path = Registry(args.root).path(args.id) / (
                "report.md" if command == "report" else "config.json"
            )
            print(path.read_text())
            return 0
        elif command == "validate":
            if Path(args.output).exists():
                raise FileExistsError("Validation output exists")
            result = validate(repetitions=args.repetitions, count=args.surrogates)
            write_json(args.output, result)
            print(json.dumps({"passed": result["passed"], "output": args.output}))
            return 0 if result["passed"] else 1
        elif command == "dataset":
            if args.action == "remote-inventory":
                result = discover_remote()
            elif args.action == "local-inventory":
                result = discover_local(args.directory)
            else:
                result = acquire(args.subject, args.runs, args.destination)
        elif command == "app":
            return subprocess.call(
                [
                    sys.executable,
                    "-m",
                    "streamlit",
                    "run",
                    str(Path(__file__).with_name("interface.py")),
                    "--server.address",
                    "127.0.0.1",
                    "--browser.gatherUsageStats",
                    "false",
                ]
            )
        print(json.dumps(result, indent=2))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
