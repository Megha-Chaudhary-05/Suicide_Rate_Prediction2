"""Prediction + model metadata router (extended causes model).

The deployed model predicts ``Count`` from ``(State, Year, Cause, Gender)`` —
the four dimensions shared by the legacy (2001-2012) and NCRB (2018-2022)
causes datasets.
"""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Annotated

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from ...src.config import get_settings
from ...src.ml_services import (
    feature_importance,
    predict_single,
)
from ...src.ml_services.features import encode_single_row
from ...src.visualization import chart_feature_importance
from ..dependencies import LoadedArtifacts, require_causes_artifacts
from ..schemas.predictions import (
    BatchPredictionItem,
    BatchPredictionResponse,
    CauseFeatures,
    ModelMetadata,
    PredictionResponse,
)


router = APIRouter(prefix="/predict", tags=["predictions"])


ArtifactsDep = Annotated[LoadedArtifacts, Depends(require_causes_artifacts)]


def _encode_predict_one(
    row: CauseFeatures,
    preprocessor,
    model,
) -> tuple[dict, float]:
    """Encode one feature vector and run prediction against the causes model."""
    try:
        encoded = encode_single_row(
            row.model_dump(), preprocessor, handle_unknown="error"
        )
    except (KeyError, ValueError) as e:
        raise HTTPException(status_code=422, detail=str(e))
    input_df = pd.DataFrame([encoded])[list(preprocessor.feature_columns)]
    predicted = predict_single(model, input_df)
    return encoded, predicted


@router.post(
    "",
    response_model=PredictionResponse,
    summary="Predict suicides for a single (State, Year, Cause, Gender) input",
)
async def predict_one(row: CauseFeatures, artifacts: ArtifactsDep):
    pre, model = artifacts.causes_preprocessor, artifacts.causes_model
    encoded, predicted = _encode_predict_one(row, pre, model)
    rmse_ref = None
    lo, hi = None, None
    if hasattr(model, "estimators_"):
        arr = pd.DataFrame([encoded])[list(pre.feature_columns)].to_numpy()
        per_tree = [est.predict(arr)[0] for est in model.estimators_]
        rmse_ref = float(pd.Series(per_tree).std())
        lo = float(max(0.0, predicted - 1.96 * rmse_ref))
        hi = float(predicted + 1.96 * rmse_ref)
    return PredictionResponse(
        predicted_suicide_counts=float(round(predicted, 4)),
        rmse_model_reference=round(rmse_ref, 4) if rmse_ref is not None else None,
        prediction_interval_low=round(lo, 4) if lo is not None else None,
        prediction_interval_high=round(hi, 4) if hi is not None else None,
        features=row.model_dump(),
    )


@router.post(
    "/batch",
    response_model=BatchPredictionResponse,
    summary="Predict suicides for a batch of inputs (CSV upload)",
)
async def predict_batch(
    artifacts: ArtifactsDep,
    file: UploadFile = File(
        ...,
        description=(
            "UTF-8 CSV with header row; columns: State,Year,Cause,Gender"
        ),
    ),
):
    pre, model = artifacts.causes_preprocessor, artifacts.causes_model
    content = await file.read()
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise HTTPException(status_code=422, detail=f"CSV decode error: {e}")

    try:
        df = pd.read_csv(io.StringIO(text))
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"CSV parse error: {e}")

    required = ["State", "Year", "Cause", "Gender"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise HTTPException(
            status_code=422,
            detail=f"Missing required columns: {missing}. Found: {list(df.columns)}",
        )

    items: list[BatchPredictionItem] = []
    preds: list[float] = []
    for _, raw_row in df.iterrows():
        try:
            cf = CauseFeatures(
                State=str(raw_row["State"]),
                Year=int(raw_row["Year"]),
                Cause=str(raw_row["Cause"]),
                Gender=str(raw_row["Gender"]),
            )
            encoded, predicted = _encode_predict_one(cf, pre, model)
        except Exception as e:
            raise HTTPException(
                status_code=422,
                detail=f"Row failed: {dict(raw_row)}. Error: {e}",
            )
        preds.append(predicted)
        items.append(
            BatchPredictionItem(
                features={c: raw_row[c] for c in required},
                predicted_suicide_counts=float(round(predicted, 4)),
            )
        )
    return BatchPredictionResponse(
        items=items,
        n=len(items),
        mean_predicted=float(round(pd.Series(preds).mean(), 4)) if preds else 0.0,
    )


@router.get(
    "/feature-importances",
    summary="Causes RandomForest feature importance chart JSON",
)
async def get_feature_importances(artifacts: ArtifactsDep):
    model = artifacts.causes_model
    features = list(artifacts.causes_preprocessor.feature_columns)
    series = feature_importance(model, features)
    return chart_feature_importance(series)


@router.get(
    "/metadata",
    response_model_exclude_none=True,
    summary="Metadata describing the currently deployed causes model",
)
async def get_model_metadata(artifacts: ArtifactsDep):
    pre, model = artifacts.causes_preprocessor, artifacts.causes_model
    snapshot = pre.settings_snapshot or {}
    features = list(pre.feature_columns)

    train_metrics = snapshot.get("train_metrics", {})
    test_metrics = snapshot.get("test_metrics", {})
    hyperparameters = snapshot.get("hyperparameters", {})
    stored_importances = snapshot.get("feature_importance", [])

    if not stored_importances:
        importances = feature_importance(model, features)
        stored_importances = [
            {"feature": str(f), "importance": round(float(v), 6)}
            for f, v in importances.items()
        ]
    return {
        "model_type": snapshot.get("model_type", type(model).__name__),
        "training_pipeline": snapshot.get("training_pipeline", ""),
        "hyperparameters": hyperparameters,
        "train_metrics": train_metrics,
        "test_metrics": test_metrics,
        "feature_importance": stored_importances,
        "training_timestamp_utc": snapshot.get(
            "trained_at_utc", datetime.now(timezone.utc).isoformat()
        ),
        "row_counts": {
            "cleaned": snapshot.get("dataset_rows"),
            "post_iqr": None,
            "train": snapshot.get("train_rows"),
            "test": snapshot.get("test_rows"),
        },
        "input_features": features,
        "known_categories": pre.known_categories,
    }
