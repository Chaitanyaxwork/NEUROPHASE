"""Audit a release ZIP; optionally install/test its extracted copy in a clean venv."""

import argparse
import hashlib
import json
import os
import subprocess
import tempfile
import time
import urllib.request
import venv
import zipfile
from pathlib import Path, PureWindowsPath


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def audit(archive, destination):
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        if len(names) > 10000 or sum(e.file_size for e in z.infolist()) > 1024**3:
            raise ValueError("Archive exceeds extraction resource limit")
        if len(names) != len(set(names)):
            raise ValueError("Duplicate archive entries")
        for name in names:
            path = Path(name)
            if (
                "\\" in name
                or PureWindowsPath(name).drive
                or not path.parts
                or path.is_absolute()
                or ".." in path.parts
                or path.parts[0] != "NEUROPHASE"
            ):
                raise ValueError(f"Unsafe/top-level archive entry: {name}")
            if any(
                p
                in {
                    ".venv",
                    "__pycache__",
                    ".pytest_cache",
                    ".mypy_cache",
                    ".ruff_cache",
                    ".git",
                    "datasets",
                    "results",
                    "dist",
                }
                for p in path.parts
            ):
                raise ValueError(f"Unwanted archive entry: {name}")
            if path.suffix in {".pyc", ".edf", ".fif", ".sqlite", ".eeg", ".vmrk"}:
                raise ValueError(f"Unwanted raw/cache file: {name}")
            mode = (z.getinfo(name).external_attr >> 16) & 0o170000
            if mode == 0o120000:
                raise ValueError("Symlinks not allowed")
        if z.testzip() is not None:
            raise ValueError("ZIP CRC validation failed")
        z.extractall(destination)
    root = Path(destination) / "NEUROPHASE"
    required = [
        "README.md",
        "LICENSE",
        "CITATION.cff",
        "PROJECT_STATUS.md",
        "pyproject.toml",
        "RELEASE_MANIFEST.json",
        "src/neurophase/interface.py",
        "src/neurophase/surrogates.py",
        "tests/test_surrogates.py",
        "docs/research_protocol.md",
        ".github/workflows/tests.yml",
    ]
    for name in required:
        if not (root / name).is_file():
            raise ValueError(f"Missing {name}")
    manifest = json.loads((root / "RELEASE_MANIFEST.json").read_text())
    expected = {entry["path"] for entry in manifest["files"]}
    actual = {str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()} - {
        "RELEASE_MANIFEST.json"
    }
    if expected != actual:
        raise ValueError("Manifest inventory mismatch")
    for entry in manifest["files"]:
        path = root / entry["path"]
        if digest(path) != entry["sha256"] or path.stat().st_size != entry["bytes"]:
            raise ValueError(f"Checksum mismatch: {entry['path']}")
    return root, names


def verify(archive, install=False, log_path=None, wheel=None, sdist=None):
    report = {"archive_sha256": digest(archive), "checks": [], "passed": False}
    report["distribution_hashes"] = {str(Path(p).name): digest(p) for p in (wheel, sdist) if p}
    with tempfile.TemporaryDirectory(prefix="neurophase-independent-") as temporary:
        temp = Path(temporary)
        root, names = audit(archive, temp)
        report["archive_contents"] = names
        report["checks"].append(
            {
                "check": "archive inventory, CRC, safe paths and SHA-256 manifest",
                "passed": True,
                "files": len(names),
            }
        )
        if install:
            environment = temp / "clean-env"
            venv.EnvBuilder(with_pip=True).create(environment)
            binary = environment / ("Scripts" if os.name == "nt" else "bin")
            python = binary / ("python.exe" if os.name == "nt" else "python")
            cli = binary / ("neurophase.exe" if os.name == "nt" else "neurophase")
            env = dict(os.environ, MPLCONFIGDIR=str(temp / "mpl"), PYTHONNOUSERSITE="1")
            env.pop("PYTHONPATH", None)

            def execute(label, command):
                print(label, flush=True)
                completed = subprocess.run(
                    [str(c) for c in command],
                    cwd=root,
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=300,
                )
                output = (completed.stdout + completed.stderr).replace(
                    str(temp), "<verification-temp>"
                )
                for artifact in (wheel, sdist):
                    if artifact:
                        output = output.replace(
                            str(Path(artifact).resolve().parent), "<distribution-directory>"
                        )
                report["checks"].append(
                    {
                        "check": label,
                        "returncode": completed.returncode,
                        "output": output,
                        "passed": completed.returncode == 0,
                    }
                )
                if completed.returncode:
                    raise RuntimeError(f"{label} failed: {output[-4000:]}")
                return completed.stdout

            execute(
                "locked dependency clean install",
                [python, "-m", "pip", "install", "-r", "requirements-lock.txt"],
            )
            execute(
                "install extracted project",
                [python, "-m", "pip", "install", "--no-build-isolation", "."],
            )
            for artifact, label in ((sdist, "source distribution"), (wheel, "wheel")):
                if artifact:
                    execute(
                        "install exact delivered " + label,
                        [
                            python,
                            "-m",
                            "pip",
                            "install",
                            "--no-deps",
                            "--no-build-isolation",
                            "--force-reinstall",
                            Path(artifact).resolve(),
                        ],
                    )
                    execute(label + " entry point", [cli, "version"])
            execute("dependency compatibility", [python, "-m", "pip", "check"])
            execute("full extracted pytest suite", [python, "-m", "pytest", "-q"])
            execute(
                "Ruff",
                [
                    binary / ("ruff.exe" if os.name == "nt" else "ruff"),
                    "check",
                    "src",
                    "tests",
                    "scripts",
                    "examples",
                ],
            )
            execute(
                "Ruff formatting",
                [
                    binary / ("ruff.exe" if os.name == "nt" else "ruff"),
                    "format",
                    "--check",
                    "src",
                    "tests",
                    "scripts",
                    "examples",
                ],
            )
            execute(
                "mypy", [binary / ("mypy.exe" if os.name == "nt" else "mypy"), "src/neurophase"]
            )
            execute("CLI help", [cli, "--help"])
            execute("CLI version", [cli, "version"])
            execute(
                "complete synthetic pipeline",
                [cli, "--root", temp / "runs", "demo", "--synthetic", "--surrogates", "99"],
            )
            listing = execute(
                "saved output registry", [cli, "--root", temp / "runs", "experiments", "list"]
            )
            identifier = json.loads(listing)[0]["id"]
            execute(
                "experiment numerical reproduction",
                [cli, "--root", temp / "runs", "reproduce", identifier],
            )
            execute(
                "scientific calibration",
                [
                    cli,
                    "validate",
                    "--output",
                    temp / "validation.json",
                    "--repetitions",
                    "100",
                    "--surrogates",
                    "199",
                ],
            )
            for filename in [
                "arrays.npz",
                "report.md",
                "report.pdf",
                "models.csv",
                "trials.csv",
                "analysis.png",
                "microstates.png",
                "config.json",
                "metadata.json",
                "results.json",
            ]:
                if not (temp / "runs" / identifier / filename).is_file():
                    raise ValueError(f"Missing saved pipeline output: {filename}")
            # OS assigns a free local port; terminate only this owned subprocess.
            import socket

            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            with (temp / "server.log").open("w") as log:
                process = subprocess.Popen(
                    [
                        str(python),
                        "-m",
                        "streamlit",
                        "run",
                        str(root / "src/neurophase/interface.py"),
                        "--server.headless",
                        "true",
                        "--server.address",
                        "127.0.0.1",
                        "--server.port",
                        str(port),
                        "--browser.gatherUsageStats",
                        "false",
                    ],
                    cwd=root,
                    env=env,
                    stdout=log,
                    stderr=log,
                )
                try:
                    healthy = False
                    for _ in range(100):
                        if process.poll() is not None:
                            break
                        try:
                            with urllib.request.urlopen(
                                f"http://127.0.0.1:{port}/_stcore/health", timeout=1
                            ) as response:
                                healthy = response.status == 200 and response.read() == b"ok"
                            if healthy:
                                break
                        except OSError:
                            time.sleep(0.1)
                    if not healthy:
                        raise RuntimeError("Application HTTP health check failed")
                    report["checks"].append(
                        {
                            "check": "actual Streamlit process startup and HTTP health",
                            "passed": True,
                        }
                    )
                finally:
                    process.terminate()
                    process.wait(timeout=10)
        report["passed"] = True
    if log_path:
        Path(log_path).write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument(
        "--install",
        action="store_true",
        help="Install dependencies in a new venv; requires network or pip cache",
    )
    parser.add_argument("--log", type=Path)
    parser.add_argument("--wheel", type=Path)
    parser.add_argument("--sdist", type=Path)
    args = parser.parse_args()
    try:
        result = verify(args.archive, args.install, args.log, args.wheel, args.sdist)
    except Exception as exc:
        if args.log:
            args.log.write_text(
                json.dumps(
                    {"archive_sha256": digest(args.archive), "passed": False, "failure": str(exc)},
                    indent=2,
                )
            )
        raise
    print(
        json.dumps(
            {
                "passed": result["passed"],
                "checks": len(result["checks"]),
                "archive_sha256": result["archive_sha256"],
            }
        )
    )
