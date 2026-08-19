"""Data cleaning + train-only fit preprocessor with IQR outlier removal.

This module corrects two anti-patterns from the original notebook while still
preserving default output parity with golden values from the notebook:

* The notebook applies IQR outlier removal *globally* before train/test split,
  which constitutes leakage.  The public API :func:`transform` still accepts a
  fitted ``PreprocessorArtifacts`` — it is the caller's responsibility to pass
  artifacts fitted on TRAIN data only.  A helper :func:`fit_transform_global`
  preserves notebook-style behaviour for parity tests.
* ``LabelEncoder`` is fit on the full dataset in the notebook.  Again we
  provide :func:`fit_preprocessor` so the encoders can be fit on a specific
  split, plus a ``handle_unknown`` option (``'error'`` by default to raise
  on unseen states during prediction).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Optional

import numpy as np
import pandas as pd
from sklearn.preprocessing import LabelEncoder

from ..config import Settings, get_settings


# ---------------------------------------------------------------------------
# Artifact container  (pickleable, saved as joblib)
# ---------------------------------------------------------------------------

@dataclass
class PreprocessorArtifacts:
    """All fitted parameters required to transform new raw rows identically.

    This is the object persisted at ``artifacts/preprocessor.joblib``.
    """

    settings_snapshot: dict[str, Any]
    label_encoders: dict[str, LabelEncoder] = field(default_factory=dict)
    # Per-column IQR bounds {col: (lower_bound, upper_bound)}
    # Applied AFTER encoding — exactly matches notebook semantics
    iqr_bounds: dict[str, tuple[float, float]] = field(default_factory=dict)
    feature_columns: tuple[str, ...] = ()
    target_column: str = "Suicide_counts"
    # Exact list of categories seen during fit for validation at predict time
    known_categories: dict[str, list[str]] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Step 1 – cleaning  (row/col filters only, no learning)
# ---------------------------------------------------------------------------

def clean_dataframe(
    df: pd.DataFrame,
    settings: Optional[Settings] = None,
) -> pd.DataFrame:
    """Apply row/column cleaning identical to notebook cells [10]-[14].

    * Drop rows where ``Type_code in dropped_type_codes``
    * Drop rows where ``Age_group in dropped_age_groups``
    * Rename ``Total → Suicide_counts``
    * ``dropna(how='any')``
    * Explicit drop-duplicates (notebook only *counts* dups — we actually drop)
    """
    settings = settings or get_settings()
    work = df.copy()

    for tc in settings.dropped_type_codes:
        work = work[work["Type_code"] != tc]
    for ag in settings.dropped_age_groups:
        work = work[work["Age_group"] != ag]

    if "Total" in work.columns and settings.target_column not in work.columns:
        work = work.rename(columns={"Total": settings.target_column})

    work = work.dropna(how="any")
    work = work.drop_duplicates().reset_index(drop=True)
    return work


def filter_india_states(
    df: pd.DataFrame,
    settings: Optional[Settings] = None,
) -> pd.DataFrame:
    """Restrict a dataframe to Indian states only.

    Drops Union Territories (A & N Islands included, per project requirement)
    and the raw aggregate ``Total (...)`` rows.  State spellings are normalised
    to the canonical names in ``Settings.india_states``.

    This is applied on top of :func:`clean_dataframe` for the API datasets —
    the notebook-parity tests keep the unfiltered behaviour so the original
    golden row counts remain reproducible.
    """
    settings = settings or get_settings()
    if "State" not in df.columns:
        return df
    work = df.copy()
    work["State"] = work["State"].replace(settings.legacy_state_renames)
    return work[work["State"].isin(settings.india_states)].reset_index(drop=True)


# ---------------------------------------------------------------------------
# Step 2 – encoding  (LEARNING – must be fit on train split only)
# ---------------------------------------------------------------------------

def _fit_label_encoders(
    df: pd.DataFrame,
    categorical_columns: tuple[str, ...],
) -> tuple[dict[str, LabelEncoder], dict[str, list[str]]]:
    encoders: dict[str, LabelEncoder] = {}
    known: dict[str, list[str]] = {}
    for col in categorical_columns:
        le = LabelEncoder()
        le.fit(df[col].astype(str))
        encoders[col] = le
        known[col] = [str(x) for x in le.classes_]
    return encoders, known


def _apply_label_encoders(
    df: pd.DataFrame,
    encoders: Mapping[str, LabelEncoder],
    handle_unknown: str = "error",
) -> pd.DataFrame:
    work = df.copy()
    for col, le in encoders.items():
        raw = work[col].astype(str)
        if handle_unknown == "error":
            unknown = set(raw.unique()) - set(le.classes_)
            if unknown:
                raise ValueError(
                    f"Column '{col}' has unseen categories: {sorted(unknown)}. "
                    f"Seen during fit: {list(le.classes_)}"
                )
        elif handle_unknown == "most_frequent":
            classes = list(le.classes_)
            mode = classes[0]
            raw = raw.map(lambda v: v if v in classes else mode)
        work[col] = le.transform(raw)
    return work


# ---------------------------------------------------------------------------
# Step 3 – IQR bounds  (LEARNING on encoded matrix)
# ---------------------------------------------------------------------------

def _fit_iqr_bounds(
    df_encoded: pd.DataFrame,
    settings: Settings,
) -> dict[str, tuple[float, float]]:
    cols = list(df_encoded.columns)
    bounds: dict[str, tuple[float, float]] = {}
    q1 = df_encoded[cols].quantile(settings.iqr_lower_quantile)
    q3 = df_encoded[cols].quantile(settings.iqr_upper_quantile)
    iqr = q3 - q1
    for c in cols:
        lower = float(q1[c] - settings.iqr_k * iqr[c])
        upper = float(q3[c] + settings.iqr_k * iqr[c])
        bounds[c] = (lower, upper)
    return bounds


def _apply_iqr_mask(
    df_encoded: pd.DataFrame,
    bounds: Mapping[str, tuple[float, float]],
) -> pd.DataFrame:
    mask = pd.Series(True, index=df_encoded.index)
    for col, (lo, hi) in bounds.items():
        mask &= df_encoded[col].between(lo, hi, inclusive="both")
    return df_encoded.loc[mask].reset_index(drop=True)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def fit_preprocessor(
    cleaned_df: pd.DataFrame,
    settings: Optional[Settings] = None,
) -> PreprocessorArtifacts:
    """Fit encoders + IQR bounds on a (cleaned) training split.

    Do not call this on the full dataset when building a real model —
    use only on `X_train.join(y_train)` or pass the train portion.
    Use :func:`fit_preprocessor_global` for notebook-parity runs.
    """
    settings = settings or get_settings()
    cat_cols = tuple(c for c in settings.categorical_columns if c in cleaned_df.columns)
    encode_cols = list(cat_cols)
    if settings.target_column not in encode_cols and settings.target_column in cleaned_df.columns:
        # Target is numeric already after rename, but notebook applies IQR to
        # all columns including target — keep in IQR, not in label encoding
        pass
    encoders, known = _fit_label_encoders(cleaned_df, cat_cols)
    encoded = _apply_label_encoders(cleaned_df, encoders, handle_unknown="error")
    # IQR on ALL columns (including target) — matches notebook cell [51]-[52]
    iqr = _fit_iqr_bounds(encoded, settings)
    feature_cols = tuple(
        c for c in settings.input_feature_columns if c in encoded.columns
    )
    return PreprocessorArtifacts(
        settings_snapshot=settings.model_dump(mode="json"),
        label_encoders=encoders,
        iqr_bounds=iqr,
        feature_columns=feature_cols,
        target_column=settings.target_column,
        known_categories=known,
    )


def fit_preprocessor_global(
    cleaned_df: pd.DataFrame,
    settings: Optional[Settings] = None,
) -> PreprocessorArtifacts:
    """Notebook-parity helper: fit artifacts on the ENTIRE cleaned dataframe.

    This reproduces the notebook's pre-split leakage behaviour exactly and is
    used only by :mod:`tests` to lock in golden values.  Do not use for new
    model training — use :func:`fit_preprocessor` on the train split.
    """
    return fit_preprocessor(cleaned_df, settings=settings)


def transform(
    cleaned_df: pd.DataFrame,
    artifacts: PreprocessorArtifacts,
    apply_iqr: bool = True,
    handle_unknown: str = "error",
) -> pd.DataFrame:
    """Transform a raw (but cleaned) dataframe using fitted artifacts.

    Parameters
    ----------
    cleaned_df:
        Already passed through :func:`clean_dataframe`.
    artifacts:
        Fitted preprocessor output.
    apply_iqr:
        If ``False``, skip IQR row removal (use when transforming a single
        prediction row that must not be dropped).
    handle_unknown:
        ``'error'`` or ``'most_frequent'`` for unseen categories.
    """
    encoded = _apply_label_encoders(cleaned_df, artifacts.label_encoders, handle_unknown)
    if apply_iqr and artifacts.iqr_bounds:
        encoded = _apply_iqr_mask(encoded, artifacts.iqr_bounds)
    return encoded.reset_index(drop=True)


__all__ = [
    "PreprocessorArtifacts",
    "clean_dataframe",
    "filter_india_states",
    "fit_preprocessor",
    "fit_preprocessor_global",
    "transform",
]
