"""Model training, evaluation, persistence for the suicides RandomForest.

Wraps :class:`sklearn.ensemble.RandomForestRegressor` with hyperparameters
drawn from :class:`Settings` — default values exactly mirror notebook cell
[64] (n_estimators=500, max_depth=50, min_samples_split=50,
min_samples_leaf=10).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Optional

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (
    explained_variance_score,
    mean_absolute_error,
    mean_absolute_percentage_error,
    mean_squared_error,
    r2_score,
)

from ..config import Settings, get_settings


@dataclass
class ModelMetrics:
    """Full regression report (notebook only reported RMSE)."""

    rmse: float
    mae: float
    mape: float
    r2: float
    explained_variance: float
    n_samples: int

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        for k, v in d.items():
            if isinstance(v, (int, np.integer)):
                d[k] = int(v)
            elif isinstance(v, (float, np.floating)):
                d[k] = float(v)
        return d


def build_random_forest(
    settings: Optional[Settings] = None,
) -> RandomForestRegressor:
    s = settings or get_settings()
    return RandomForestRegressor(
        n_estimators=s.rf_n_estimators,
        max_depth=s.rf_max_depth,
        min_samples_split=s.rf_min_samples_split,
        min_samples_leaf=s.rf_min_samples_leaf,
        random_state=s.rf_random_state,
        n_jobs=-1,
    )


def train_random_forest(
    X_train: pd.DataFrame,
    y_train: pd.Series | np.ndarray,
    settings: Optional[Settings] = None,
) -> RandomForestRegressor:
    model = build_random_forest(settings=settings)
    y = np.asarray(y_train).ravel()
    model.fit(X_train, y)
    return model


def evaluate_model(
    model: RandomForestRegressor,
    X: pd.DataFrame,
    y_true: pd.Series | np.ndarray,
) -> ModelMetrics:
    y_pred = np.asarray(model.predict(X)).ravel()
    y = np.asarray(y_true).ravel()
    rmse = float(np.sqrt(mean_squared_error(y, y_pred)))
    # MAPE is undefined for rows where the actual is 0 (and explodes to ~1e9
    # with the naive y+eps trick).  Report it over the positive-actual subset
    # only, so the metric stays meaningful on this heavily-zero-skewed target.
    positive = y > 0
    if positive.any():
        mape = float(
            mean_absolute_percentage_error(y[positive], y_pred[positive])
        )
    else:
        mape = float("nan")
    return ModelMetrics(
        rmse=rmse,
        mae=float(mean_absolute_error(y, y_pred)),
        mape=mape,
        r2=float(r2_score(y, y_pred)),
        explained_variance=float(explained_variance_score(y, y_pred)),
        n_samples=int(y.shape[0]),
    )


def feature_importance(
    model: RandomForestRegressor,
    feature_names: list[str],
) -> pd.Series:
    return pd.Series(model.feature_importances_, index=feature_names).sort_values(
        ascending=False
    )


def predict_single(
    model: RandomForestRegressor,
    row: pd.DataFrame,
) -> float:
    return float(model.predict(row)[0])


__all__ = [
    "ModelMetrics",
    "build_random_forest",
    "evaluate_model",
    "feature_importance",
    "predict_single",
    "train_random_forest",
]
