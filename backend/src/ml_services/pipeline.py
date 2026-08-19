"""End-to-end training pipeline.

* ``run_notebook_parity_pipeline`` — reproduces the EXACT pre-split
  preprocessing from notebook cells [10]-[67], so that tests can lock
  RMSE to the original number.
* ``run_production_pipeline`` — corrected, leakage-free version (fit IQR
  and encoders on train split only).  Output model is the one persisted
  to ``artifacts/``.
"""

from __future__ import annotations

import joblib
import pandas as pd
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from sklearn.model_selection import train_test_split

from ..config import Settings, get_settings
from .features import feature_matrix
from .loader import load_raw_csv
from .models import (
    ModelMetrics,
    evaluate_model,
    feature_importance,
    train_random_forest,
)
from .preprocessing import (
    PreprocessorArtifacts,
    clean_dataframe,
    fit_preprocessor,
    fit_preprocessor_global,
    transform,
)


@dataclass
class PipelineResult:
    model: object
    preprocessor: PreprocessorArtifacts
    train_metrics: ModelMetrics
    test_metrics: ModelMetrics
    importances: pd.Series
    cleaned_rows: int
    post_iqr_rows: int
    train_rows: int
    test_rows: int


def _split_target(encoded_df: pd.DataFrame, target: str):
    if target not in encoded_df.columns:
        raise KeyError(f"Target column '{target}' missing after transform.")
    X = encoded_df.drop(columns=[target])
    y = encoded_df[target]
    return X, y


# ---------------------------------------------------------------------------
# Notebook-parity  (leakage preserved for regression/golden-value tests)
# ---------------------------------------------------------------------------

def run_notebook_parity_pipeline(
    settings: Optional[Settings] = None,
) -> PipelineResult:
    """Run the pipeline exactly as the notebook did (leaks included).

    Used by ``tests/`` to pin the RMSE number shown in the original output.
    Never ship artifacts produced by this function.
    """
    s = settings or get_settings()

    loaded = load_raw_csv(settings=s)
    cleaned = clean_dataframe(loaded.dataframe, settings=s)

    # Notebook order: GLOBAL preprocessor fit → THEN split
    artifacts = fit_preprocessor_global(cleaned, settings=s)
    encoded = transform(cleaned, artifacts, apply_iqr=True, handle_unknown="error")

    # Notebook cell [55]-[56]: take first 6 cols, drop Type, last col = y
    X_full = feature_matrix(encoded, artifacts)
    y_full = encoded[s.target_column]

    X_train, X_test, y_train, y_test = train_test_split(
        X_full,
        y_full,
        test_size=s.test_size,
        random_state=s.split_random_state,
    )

    model = train_random_forest(X_train, y_train, settings=s)
    train_metrics = evaluate_model(model, X_train, y_train)
    test_metrics = evaluate_model(model, X_test, y_test)
    importances = feature_importance(model, list(X_full.columns))

    return PipelineResult(
        model=model,
        preprocessor=artifacts,
        train_metrics=train_metrics,
        test_metrics=test_metrics,
        importances=importances,
        cleaned_rows=int(cleaned.shape[0]),
        post_iqr_rows=int(encoded.shape[0]),
        train_rows=int(X_train.shape[0]),
        test_rows=int(X_test.shape[0]),
    )


# ---------------------------------------------------------------------------
# Notebook-exact pipeline + persistence  (the model shipped to the API)
# ---------------------------------------------------------------------------

def run_notebook_pipeline_and_save(
    settings: Optional[Settings] = None,
) -> PipelineResult:
    """Train EXACTLY like the notebook and persist the artifacts.

    This is the canonical training path for the deployed application.  It
    reproduces the original notebook steps (global label-encoding + global IQR
    outlier removal *before* the 80/20 split, ``Type`` dropped, same RF
    hyperparameters) so predictions and RMSE match the notebook, then writes:

    * ``artifacts/preprocessor.joblib``  — fitted encoders + IQR bounds +
      snapshot of training metadata (row counts, metrics, importances).
    * ``artifacts/rf_suicide_model.joblib`` — the trained RandomForest.
    * ``data/processed/suicides_processed.parquet`` — encoded, IQR-filtered rows.
    """
    s = settings or get_settings()
    result = run_notebook_parity_pipeline(settings=s)

    artifacts = result.preprocessor
    snapshot = dict(artifacts.settings_snapshot or {})
    snapshot.update(
        {
            "cleaned_rows": result.cleaned_rows,
            "post_iqr_rows": result.post_iqr_rows,
            "train_rows": result.train_rows,
            "test_rows": result.test_rows,
            "train_metrics": result.train_metrics.to_dict(),
            "test_metrics": result.test_metrics.to_dict(),
            "feature_importance": [
                {"feature": str(f), "importance": round(float(v), 6)}
                for f, v in result.importances.items()
            ],
            "hyperparameters": {
                "n_estimators": s.rf_n_estimators,
                "max_depth": s.rf_max_depth,
                "min_samples_split": s.rf_min_samples_split,
                "min_samples_leaf": s.rf_min_samples_leaf,
                "random_state": s.rf_random_state,
            },
            "model_type": type(result.model).__name__,
            "training_pipeline": "notebook-exact (global encode + IQR, split 80/20)",
            "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        }
    )
    artifacts.settings_snapshot = snapshot

    s.artifacts_dir.mkdir(parents=True, exist_ok=True)
    s.processed_data_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifacts, s.preprocessor_artifact_path)
    joblib.dump(result.model, s.model_artifact_path)

    # Encoded + IQR-filtered cache for fast Data Explorer loads.  Optional —
    # needs pyarrow; the API works from the raw CSV + in-memory clean anyway.
    try:
        loaded = load_raw_csv(settings=s)
        cleaned = clean_dataframe(loaded.dataframe, settings=s)
        encoded = transform(cleaned, artifacts, apply_iqr=True, handle_unknown="error")
        encoded.to_parquet(s.processed_parquet_path, index=False)
    except Exception as exc:  # pragma: no cover - depends on optional engine
        import warnings

        warnings.warn(
            f"Could not write processed parquet cache ({exc}). "
            "Install `pyarrow` to enable it."
        )

    return result


# ---------------------------------------------------------------------------
# Production pipeline  (train-only fit, no leakage)
# ---------------------------------------------------------------------------

def run_production_pipeline(
    settings: Optional[Settings] = None,
    save_artifacts: bool = True,
) -> PipelineResult:
    """Correct, leakage-free training pipeline.

    This is the canonical way to build the deployed model:
      1. Load + clean (row filters, dropna, rename).
      2. Train/test split FIRST.
      3. Fit encoders + IQR bounds on TRAIN portion (only).
      4. Transform TRAIN then fit model.
      5. Transform TEST with fitted artifacts, evaluate (drop rows via IQR).
      6. Optionally persist ``preprocessor.joblib`` + ``rf_suicide_model.joblib``.
    """
    s = settings or get_settings()

    loaded = load_raw_csv(settings=s)
    cleaned = clean_dataframe(loaded.dataframe, settings=s)

    # --- 2: split BEFORE any learning -------------------------------------
    train_df, test_df = train_test_split(
        cleaned,
        test_size=s.test_size,
        random_state=s.split_random_state,
    )
    train_df = train_df.reset_index(drop=True)
    test_df = test_df.reset_index(drop=True)

    # --- 3: fit artifacts on TRAIN only -----------------------------------
    artifacts = fit_preprocessor(train_df, settings=s)

    # --- 4: transform both splits -----------------------------------------
    train_enc = transform(train_df, artifacts, apply_iqr=True)
    test_enc = transform(test_df, artifacts, apply_iqr=True, handle_unknown="most_frequent")

    X_train, y_train = _split_target(train_enc, s.target_column)
    X_train = feature_matrix(train_enc.assign(**{s.target_column: y_train}), artifacts)
    X_test, y_test = _split_target(test_enc, s.target_column)
    X_test = feature_matrix(test_enc.assign(**{s.target_column: y_test}), artifacts)

    # --- 5: model ---------------------------------------------------------
    model = train_random_forest(X_train, y_train, settings=s)
    train_metrics = evaluate_model(model, X_train, y_train)
    test_metrics = evaluate_model(model, X_test, y_test)
    importances = feature_importance(model, list(X_train.columns))

    result = PipelineResult(
        model=model,
        preprocessor=artifacts,
        train_metrics=train_metrics,
        test_metrics=test_metrics,
        importances=importances,
        cleaned_rows=int(cleaned.shape[0]),
        post_iqr_rows=int(train_enc.shape[0]) + int(test_enc.shape[0]),
        train_rows=int(X_train.shape[0]),
        test_rows=int(X_test.shape[0]),
    )

    # --- 6: persist -------------------------------------------------------
    if save_artifacts:
        s.artifacts_dir.mkdir(parents=True, exist_ok=True)
        joblib.dump(artifacts, s.preprocessor_artifact_path)
        joblib.dump(model, s.model_artifact_path)
        s.processed_data_dir.mkdir(parents=True, exist_ok=True)
        pd.concat([train_enc, test_enc], ignore_index=True).to_parquet(
            s.processed_parquet_path, index=False
        )

    return result


__all__ = [
    "PipelineResult",
    "run_notebook_parity_pipeline",
    "run_notebook_pipeline_and_save",
    "run_production_pipeline",
]
