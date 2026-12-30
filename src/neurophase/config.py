"""Strict, serializable experiment configuration."""

import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import get_args, get_origin, get_type_hints

import yaml


def validate_types(obj):
    for name, annotation in get_type_hints(type(obj)).items():
        value = getattr(obj, name)
        if annotation in (int, float, str):
            valid = (
                type(value) in (int, float) if annotation is float else type(value) is annotation
            )
            if not valid:
                raise ValueError(f"{name} has an invalid scalar type")
        elif get_origin(annotation) is list:
            item_type = get_args(annotation)[0]
            if not isinstance(value, list) or any(
                type(v) not in ((int, float) if item_type is float else (item_type,)) for v in value
            ):
                raise ValueError(f"{name} has invalid list values")
        elif value is not None and name in ("resample", "ica_components"):
            allowed = (int, float) if name == "resample" else (int,)
            if type(value) not in allowed:
                raise ValueError(f"{name} has an invalid type")


def finite_numbers(obj):
    """Reject non-finite numeric inputs before comparisons or allocation."""
    for value in obj.values():
        if isinstance(value, dict):
            finite_numbers(value)
        elif isinstance(value, list):
            finite_numbers(dict(enumerate(value)))
        elif isinstance(value, (int, float)) and (
            isinstance(value, bool) or not math.isfinite(value)
        ):
            raise ValueError("Expected finite numbers, not booleans")


@dataclass
class Preprocessing:
    low: float = 1.0
    high: float = 40.0
    notch: list[float] = field(default_factory=list)
    reference: str = "average"
    resample: float | None = None
    channels: list[str] = field(default_factory=list)
    artifact_uv: float = 200.0
    artifact_pad_s: float = 1.0
    min_segment_s: float = 2.0
    ica_exclude: list[int] = field(default_factory=list)
    ica_components: int | None = None

    def validate(self, sfreq: float) -> None:
        validate_types(self)
        finite_numbers(asdict(self))
        target = self.resample or sfreq
        if not 0 < self.low < self.high < min(sfreq, target) / 2:
            raise ValueError("Require 0 < low < high < both original and target Nyquist")
        if any(not 0 < f < sfreq / 2 for f in self.notch):
            raise ValueError("Notch frequencies must be below original Nyquist")
        if self.reference not in ("average", "original"):
            raise ValueError("reference must be average or original")
        if self.artifact_uv <= 0 or self.artifact_pad_s < 0 or self.min_segment_s <= 0:
            raise ValueError("Invalid artifact settings")


@dataclass
class Config:
    source: str = "synthetic"
    subject: str = "SYNTHETIC"
    condition: str = "synthetic"
    seed: int = 2026
    k: int = 4
    k_range: list[int] = field(default_factory=lambda: [3, 4, 5, 6])
    n_init: int = 10
    max_iter: int = 200
    peak_distance_ms: float = 10.0
    max_peaks: int = 4000
    mode: str = "jump"
    smooth_ms: float = 0.0
    max_order: int = 4
    alpha: float = 0.5
    surrogates: int = 1000
    train_fraction: float = 0.6
    gap_s: float = 1.0
    synthetic_seconds: float = 40.0
    preprocessing: Preprocessing = field(default_factory=Preprocessing)
    preprocessing_scope: str = "split"
    events: list[str] = field(default_factory=list)
    event_pre_s: float = 0.0
    event_post_s: float = 0.0
    baseline: list[float] = field(default_factory=list)
    surrogate_batch: int = 100
    max_decoded_mb: int = 512

    def validate(self) -> None:
        validate_types(self)
        finite_numbers(self.to_dict())
        for name in (
            "seed",
            "k",
            "n_init",
            "max_iter",
            "max_peaks",
            "max_order",
            "surrogates",
            "surrogate_batch",
            "max_decoded_mb",
        ):
            if type(getattr(self, name)) is not int:
                raise ValueError(f"{name} must be an integer")
        if self.preprocessing_scope not in ("split", "legacy"):
            raise ValueError("preprocessing_scope must be split or legacy")
        if not 1 <= self.surrogate_batch <= 1000 or not 1 <= self.max_decoded_mb <= 4096:
            raise ValueError("Invalid batch or decoded memory limit")
        if not isinstance(self.events, list) or any(
            e not in ("T0", "T1", "T2", "SYNTHETIC") for e in self.events
        ):
            raise ValueError("Unsupported event selection")
        if self.event_pre_s < 0 or self.event_post_s < 0:
            raise ValueError("Event padding must be nonnegative")
        if self.baseline and (
            len(self.baseline) != 2 or not self.baseline[0] < self.baseline[1] <= 0
        ):
            raise ValueError(
                "Baseline requires two increasing onset-relative times ending at or before zero"
            )
        if self.mode not in ("clock", "jump", "peak"):
            raise ValueError("mode must be clock, jump or peak")
        if not 2 <= self.k <= 12 or any(not 2 <= k <= 12 for k in self.k_range):
            raise ValueError("K must be in 2..12")
        if not 1 <= self.max_order <= 6 or self.alpha <= 0:
            raise ValueError("Require order 1..6 and alpha > 0")
        if self.n_init < 2 or self.max_iter < 1 or self.max_peaks < self.k:
            raise ValueError("Need multiple initializations and enough peaks")
        if self.surrogates < 19 or not 0.3 <= self.train_fraction <= 0.8:
            raise ValueError("Need >=19 surrogates and train_fraction 0.3..0.8")
        if self.gap_s < 0 or self.smooth_ms < 0 or self.peak_distance_ms <= 0:
            raise ValueError("Invalid temporal settings")
        if not 10 <= self.synthetic_seconds <= 3600 or self.seed < 0:
            raise ValueError("Need 10..3600 synthetic seconds and nonnegative seed")

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, obj: dict) -> "Config":
        obj = dict(obj)
        obj.setdefault("preprocessing_scope", "legacy")
        obj["preprocessing"] = Preprocessing(**obj.get("preprocessing", {}))
        result = cls(**obj)
        result.validate()
        return result

    @classmethod
    def load(cls, path: str | Path) -> "Config":
        obj = yaml.safe_load(Path(path).read_text())
        if not isinstance(obj, dict):
            raise ValueError("Configuration must be a mapping")
        return cls.from_dict(obj)
