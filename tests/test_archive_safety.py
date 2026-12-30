import importlib.util
import zipfile
from pathlib import Path

import pytest


def verifier():
    path = Path(__file__).resolve().parents[1] / "scripts/verify_release.py"
    spec = importlib.util.spec_from_file_location("release_verifier", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    "name",
    [
        "../escape.txt",
        "/absolute.txt",
        "C:/escape.txt",
        "NEUROPHASE/../escape.txt",
        "NEUROPHASE\\evil.txt",
    ],
)
def test_archive_traversal_rejected(tmp_path, name):
    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr(name, "not trusted")
    with pytest.raises(ValueError):
        verifier().audit(archive, tmp_path / "extracted")


def test_duplicate_members_rejected(tmp_path):
    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("NEUROPHASE/a", "one")
        with pytest.warns(UserWarning):
            z.writestr("NEUROPHASE/a", "two")
    with pytest.raises(ValueError, match="Duplicate"):
        verifier().audit(archive, tmp_path / "extracted")
