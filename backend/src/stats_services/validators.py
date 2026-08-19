"""Validators for statistics service inputs.

These are kept separate from Pydantic API schemas so that the core stat
functions can be used programmatically without the FastAPI dependency.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np


def require_min_sample(
    sample: Sequence[float] | np.ndarray,
    n: int,
    label: str = "sample",
) -> None:
    if len(list(sample)) < n:
        raise ValueError(f"{label} must contain at least {n} observations.")


def require_equal_length(
    a: Sequence[float] | np.ndarray,
    b: Sequence[float] | np.ndarray,
    label_a: str = "sample_a",
    label_b: str = "sample_b",
) -> None:
    if len(list(a)) != len(list(b)):
        raise ValueError(
            f"{label_a} and {label_b} must be the same length "
            f"({len(list(a))} vs {len(list(b))})."
        )


def require_finite_numeric(
    values: Sequence[float] | np.ndarray,
    label: str = "sample",
) -> None:
    arr = np.asarray(list(values), dtype=float)
    if np.isnan(arr).any():
        raise ValueError(f"{label} contains NaN values.")
    if np.isinf(arr).any():
        raise ValueError(f"{label} contains Inf values.")


__all__ = [
    "require_min_sample",
    "require_equal_length",
    "require_finite_numeric",
]
