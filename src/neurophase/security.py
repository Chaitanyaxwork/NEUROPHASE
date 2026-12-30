"""Bounded inspection of untrusted numerical archives."""

import zipfile
from pathlib import Path, PureWindowsPath

import numpy as np


def load_arrays(path, max_bytes=512 * 1024**2):
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        if len(entries) > 64 or len({e.filename for e in entries}) != len(entries):
            raise ValueError("Too many or duplicate array entries")
        if sum(e.file_size for e in entries) > max_bytes:
            raise ValueError("Array archive exceeds decoded size limit")
        for entry in entries:
            name = entry.filename
            if (
                Path(name).name != name
                or "\\" in name
                or PureWindowsPath(name).drive
                or not name.endswith(".npy")
            ):
                raise ValueError("Unsafe array entry")
        with np.load(path, allow_pickle=False) as arrays:
            return {name: arrays[name] for name in arrays.files}
