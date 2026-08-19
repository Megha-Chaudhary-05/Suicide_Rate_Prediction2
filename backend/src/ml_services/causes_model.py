"""Retrained RandomForest on the *extended* causes dataset.

The model predicts ``Count`` (suicides attributed to a cause) from
``(State, Year, Cause, Gender)`` — the four dimensions common to both the
legacy (2001-2012) and NCRB (2018-2022) causes data.  Age_group is not a
feature because post-2012 NCRB rows do not carry it.

Artifacts are stored separately from the legacy model
(``causes_preprocessor.joblib`` + ``rf_causes_model.joblib``) so the two
deployments do not clobber each other.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Mapping, Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

from ..config import Settings, get_settings
from .causes_data import DEFAULT_TARGET, load_causes_dataset
from .features import feature_matrix
from .models import (
    ModelMetrics,
    evaluate_model,
    feature_importance,
    train_random_forest,
)


@dataclass
class CausesPreprocessor:
    """Fitted parameters to transform raw causes rows — the causes twin of
    :class:`PreprocessorArtifacts`, sharing its interface so the generic
    :mod:`features` helpers work unchanged.
    """

    settings_snapshot: dict[str, Any]
    label_encoders: dict[str, LabelEncoder]
    feature_columns: tuple[str, ...]
    target_column: str
    known_categories: dict[str, list[str]]
    # Kept empty for interface parity with the legacy preprocessor (no IQR
    # outlier removal — it would delete meaningful high-count rows).
    iqr_bounds: dict[str, tuple[float, float]] = field(default_factory=dict)


@dataclass
class CausesTrainingResult:
    model: object
    preprocessor: CausesPreprocessor
    train_metrics: ModelMetrics
    test_metrics: ModelMetrics
    importances: pd.Series
    dataset_rows: int
    train_rows: int
    test_rows: int
    years: tuple[int, int]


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


def fit_causes_preprocessor(
    cleaned_df: pd.DataFrame,
    settings: Optional[Settings] = None,
) -> CausesPreprocessor:
    settings = settings or get_settings()
    cat_cols = tuple(
        c for c in settings.causes_categorical_columns if c in cleaned_df.columns
    )
    encoders, known = _fit_label_encoders(cleaned_df, cat_cols)
    feature_cols = tuple(
        c for c in settings.causes_input_feature_columns if c in cleaned_df.columns
    )
    return CausesPreprocessor(
        settings_snapshot=settings.model_dump(mode="json"),
        label_encoders=encoders,
        feature_columns=feature_cols,
        target_column=DEFAULT_TARGET,
        known_categories=known,
    )


def transform_causes(
    cleaned_df: pd.DataFrame,
    artifacts: CausesPreprocessor,
    handle_unknown: str = "error",
) -> pd.DataFrame:
    """Label-encode categorical features (Year passes through as numeric)."""
    work = cleaned_df.copy()
    for col, le in artifacts.label_encoders.items():
        raw = work[col].astype(str)
        classes = list(le.classes_)
        if handle_unknown == "error":
            unknown = set(raw.unique()) - set(classes)
            if unknown:
                raise ValueError(
                    f"Column '{col}' has unseen categories: {sorted(unknown)}. "
                    f"Seen during fit: {classes}"
                )
        elif handle_unknown == "most_frequent":
            mode = classes[0]
            raw = raw.map(lambda v: v if v in classes else mode)
        work[col] = le.transform(raw)
    return work.reset_index(drop=True)


def train_causes_model(
    settings: Optional[Settings] = None,
    persist: bool = True,
) -> CausesTrainingResult:
    """Train + persist the extended RandomForest on the merged causes dataset."""
    settings = settings or get_settings()

    df = load_causes_dataset(settings=settings)
    df = df.copy()

    train_df, test_df = train_test_split(
        df,
        test_size=settings.test_size,
        random_state=settings.split_random_state,
    )
    train_df = train_df.reset_index(drop=True)
    test_df = test_df.reset_index(drop=True)

    pre = fit_causes_preprocessor(train_df, settings=settings)
    train_enc = transform_causes(train_df, pre, handle_unknown="error")
    test_enc = transform_causes(test_df, pre, handle_unknown="most_frequent")

    X_train = feature_matrix(train_enc, pre)
    y_train = train_enc[DEFAULT_TARGET]
    X_test = feature_matrix(test_enc, pre)
    y_test = test_enc[DEFAULT_TARGET]

    model = train_random_forest(X_train, y_train, settings=settings)
    train_metrics = evaluate_model(model, X_train, y_train)
    test_metrics = evaluate_model(model, X_test, y_test)
    importances = feature_importance(model, list(X_train.columns))

    snapshot = dict(pre.settings_snapshot or {})
    snapshot.update(
        {
            "model_type": type(model).__name__,
            "training_pipeline": (
                "extended causes RF (2001-2012 + 2018-2022), split 80/20, "
                "no IQR"
            ),
            "dataset_rows": int(df.shape[0]),
            "train_rows": int(X_train.shape[0]),
            "test_rows": int(X_test.shape[0]),
            "train_metrics": train_metrics.to_dict(),
            "test_metrics": test_metrics.to_dict(),
            "feature_importance": [
                {"feature": str(f), "importance": round(float(v), 6)}
                for f, v in importances.items()
            ],
            "hyperparameters": {
                "n_estimators": settings.rf_n_estimators,
                "max_depth": settings.rf_max_depth,
                "min_samples_split": settings.rf_min_samples_split,
                "min_samples_leaf": settings.rf_min_samples_leaf,
                "random_state": settings.rf_random_state,
            },
            "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        }
    )
    pre.settings_snapshot = snapshot

    if persist:
        settings.artifacts_dir.mkdir(parents=True, exist_ok=True)
        joblib.dump(pre, settings.causes_preprocessor_artifact_path)
        joblib.dump(model, settings.causes_model_artifact_path)

    return CausesTrainingResult(
        model=model,
        preprocessor=pre,
        train_metrics=train_metrics,
        test_metrics=test_metrics,
        importances=importances,
        dataset_rows=int(df.shape[0]),
        train_rows=int(X_train.shape[0]),
        test_rows=int(X_test.shape[0]),
        years=(int(df["Year"].min()), int(df["Year"].max())),
    )


__all__ = [
    "CausesPreprocessor",
    "CausesTrainingResult",
    "fit_causes_preprocessor",
    "train_causes_model",
    "transform_causes",
]
