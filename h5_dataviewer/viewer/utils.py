"""Shared helpers for H5 loading and plotting."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

TRIAL_NAME_RE = re.compile(r"^trial_(\d+)$")


def trial_sort_key(name: str) -> int:
    """Return the numeric suffix of a trial name for natural trial sorting."""
    match = TRIAL_NAME_RE.match(name)
    if not match:
        raise ValueError(f"Invalid trial name: {name}")
    return int(match.group(1))


def is_trial_name(name: str) -> bool:
    """Return True if name matches trial_<integer> exactly."""
    return TRIAL_NAME_RE.match(name) is not None


def sorted_trial_names(names: Iterable[str]) -> list[str]:
    """Filter and sort trial names by their numeric suffix."""
    return sorted((name for name in names if is_trial_name(name)), key=trial_sort_key)


def target_key(target: tuple[float, float], precision: int = 6) -> tuple[float, float]:
    """Normalize target coordinates so tiny floating point differences share a color."""
    return (round(float(target[0]), precision), round(float(target[1]), precision))


def find_h5_files(folder: str | Path) -> list[Path]:
    """Return .h5 and .hdf5 files in a folder, sorted by filename."""
    path = Path(folder)
    if not path.is_dir():
        return []
    files = [p for p in path.iterdir() if p.is_file() and p.suffix.lower() in {".h5", ".hdf5"}]
    return sorted(files, key=lambda p: p.name.lower())

