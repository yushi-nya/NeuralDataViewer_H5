"""H5 parsing logic for neural behavior datasets."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import h5py
import numpy as np

from .utils import sorted_trial_names


@dataclass(slots=True)
class TrialData:
    """Data for one trial group."""

    name: str
    bActAligned: np.ndarray
    behaviorAligned: np.ndarray
    target: tuple[float, float]


@dataclass(slots=True)
class H5Data:
    """Loaded H5 file content used by the viewer."""

    file_path: str
    trials: list[TrialData]
    warnings: list[str] = field(default_factory=list)


class H5FormatError(RuntimeError):
    """Raised when an H5 file cannot provide any valid trial data."""


def _validate_trial_arrays(name: str, neural: np.ndarray, behavior: np.ndarray) -> list[str]:
    """Return validation problems for one trial."""
    problems: list[str] = []

    if neural.ndim != 2:
        problems.append(f"{name}: bActAligned must be 2D [T, C], got shape {neural.shape}.")
    if behavior.ndim != 2:
        problems.append(f"{name}: behaviorAligned must be 2D [T, N], got shape {behavior.shape}.")
    if neural.ndim == 2 and neural.shape[0] == 0:
        problems.append(f"{name}: bActAligned has zero time points.")
    if behavior.ndim == 2 and behavior.shape[0] == 0:
        problems.append(f"{name}: behaviorAligned has zero time points.")
    if behavior.ndim == 2 and behavior.shape[1] < 8:
        problems.append(f"{name}: behaviorAligned needs at least 8 columns, got {behavior.shape[1]}.")
    if neural.ndim == 2 and behavior.ndim == 2 and neural.shape[0] != behavior.shape[0]:
        problems.append(
            f"{name}: time length mismatch, bActAligned T={neural.shape[0]}, "
            f"behaviorAligned T={behavior.shape[0]}."
        )

    return problems


def load_h5_file(file_path: str | Path) -> H5Data:
    """Load all valid trial_<i> groups from an H5 file.

    Invalid trials are skipped and recorded in H5Data.warnings. If no valid trial remains,
    H5FormatError is raised so the GUI can show a clear message instead of crashing.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    trials: list[TrialData] = []
    warnings: list[str] = []

    try:
        with h5py.File(path, "r") as h5_file:
            trial_names = sorted_trial_names(h5_file.keys())
            if not trial_names:
                raise H5FormatError("No groups matching trial_<i> were found.")

            for name in trial_names:
                group = h5_file[name]
                if not isinstance(group, h5py.Group):
                    warnings.append(f"{name}: skipped because it is not an H5 group.")
                    continue

                missing = [dataset for dataset in ("bActAligned", "behaviorAligned") if dataset not in group]
                if missing:
                    warnings.append(f"{name}: missing required dataset(s): {', '.join(missing)}.")
                    continue

                try:
                    neural = np.asarray(group["bActAligned"][()], dtype=float)
                    behavior = np.asarray(group["behaviorAligned"][()], dtype=float)
                except Exception as exc:
                    warnings.append(f"{name}: failed to read datasets: {exc}")
                    continue

                problems = _validate_trial_arrays(name, neural, behavior)
                if problems:
                    warnings.extend(problems)
                    continue

                target = (float(behavior[0, 6]), float(behavior[0, 7]))
                trials.append(
                    TrialData(
                        name=name,
                        bActAligned=neural,
                        behaviorAligned=behavior,
                        target=target,
                    )
                )
    except OSError as exc:
        raise H5FormatError(f"Unable to open H5 file: {exc}") from exc

    if not trials:
        warning_text = "\n".join(warnings[:10])
        detail = f"\n\nFirst warnings:\n{warning_text}" if warning_text else ""
        raise H5FormatError(f"No valid trials were found in {path.name}.{detail}")

    return H5Data(file_path=str(path), trials=trials, warnings=warnings)

