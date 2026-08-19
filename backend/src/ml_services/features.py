"""Categorical encoding helpers (inverse transform for API responses)."""

from __future__ import annotations

from typing import Iterable, Mapping

import numpy as np
import pandas as pd

from .preprocessing import PreprocessorArtifacts


def encode_single_row(
    row: Mapping[str, str | int | float],
    artifacts: PreprocessorArtifacts,
    handle_unknown: str = "error",
) -> dict[str, int | float]:
    """Encode one prediction-row dict using pre-fitted LabelEncoders.

    Returns a dict with exactly the keys in ``artifacts.feature_columns``
    (already excludes ``Type`` per config).
    """
    wanted = list(artifacts.feature_columns)
    encoded_values: dict[str, int | float] = {}
    for col in wanted:
        if col not in row:
            raise KeyError(f"Missing feature '{col}' in input row.")
        raw = str(row[col])
        le = artifacts.label_encoders.get(col)
        if le is None:
            # Numeric column (e.g. Year already int) — pass through
            encoded_values[col] = float(raw) if isinstance(raw, str) else raw
            continue
        classes = list(le.classes_)
        if raw not in classes:
            if handle_unknown == "error":
                raise ValueError(
                    f"'{raw}' is not a known category for '{col}'. "
                    f"Known: {classes}"
                )
            # mode / most_frequent = first class
            raw = classes[0]
        encoded_values[col] = int(le.transform([raw])[0])
    return encoded_values


def feature_matrix(
    encoded_df: pd.DataFrame,
    artifacts: PreprocessorArtifacts,
) -> pd.DataFrame:
    """Slice a transformed dataframe down to the model feature columns."""
    wanted = list(artifacts.feature_columns)
    missing = [c for c in wanted if c not in encoded_df.columns]
    if missing:
        raise KeyError(
            f"Transformed dataframe missing model feature columns: {missing}"
        )
    return encoded_df[wanted].copy()


def decode_series(
    values: Iterable[int],
    column: str,
    artifacts: PreprocessorArtifacts,
) -> list[str]:
    """Inverse-transform an encoded integer column back to human-readable labels."""
    le = artifacts.label_encoders.get(column)
    if le is None:
        return [str(v) for v in values]
    arr = np.asarray(list(values), dtype=int)
    return [str(x) for x in le.inverse_transform(arr)]


__all__ = [
    "decode_series",
    "encode_single_row",
    "feature_matrix",
]
