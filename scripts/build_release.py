"""Assemble a clean single-root ZIP with an inventory manifest and external hash."""

import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDE = {
    ".git",
    ".venv",
    "venv",
    "dist",
    "build",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "datasets",
    "results",
}


def build():
    files = []
    for path in sorted(ROOT.rglob("*")):
        relative = path.relative_to(ROOT)
        if (
            not path.is_file()
            or path.is_symlink()
            or any(part in EXCLUDE or part.endswith(".egg-info") for part in relative.parts)
        ):
            continue
        if path.name in {"RELEASE_MANIFEST.json", ".DS_Store"} or path.suffix in {
            ".pyc",
            ".edf",
            ".fif",
            ".sqlite",
        }:
            continue
        files.append(path)
    manifest = {
        "archive_version": 1,
        "project_version": "2.1.0",
        "generation_date": datetime.now(timezone.utc).isoformat(),
        "checksum_algorithm": "SHA-256",
        "self_exclusion": "Manifest excludes itself; final archive hash is external.",
        "files": [
            {
                "path": str(p.relative_to(ROOT)),
                "bytes": p.stat().st_size,
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
            }
            for p in files
        ],
    }
    (ROOT / "RELEASE_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
    destination = ROOT / "dist"
    destination.mkdir(exist_ok=True)
    archive = destination / "NEUROPHASE-LAUNCH-READY.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in files + [ROOT / "RELEASE_MANIFEST.json"]:
            z.write(path, str(Path("NEUROPHASE") / path.relative_to(ROOT)))
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix(".zip.sha256").write_text(f"{checksum}  {archive.name}\n")
    print(json.dumps({"archive": archive.name, "files": len(files) + 1, "sha256": checksum}))


if __name__ == "__main__":
    build()
