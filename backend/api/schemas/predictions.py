"""Pydantic schemas for the suicides prediction endpoints."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


# Resolve known categories lazily — they're only known after preprocessor is
# fitted; the validators below consult the global artifacts via
# dependencies.loaded_artifacts when available, otherwise fall back to stringly
# typed input.

class CauseFeatures(BaseModel):
    """One input record for the extended causes prediction model.

    The model predicts the suicide ``Count`` attributed to a cause from
    ``(State, Year, Cause, Gender)``.  ``Year`` may be a future year to get a
    forward-looking estimate.
    """

    State: str = Field(..., description="Indian state name (exact match required)")
    Year: int = Field(..., ge=2001, le=2100, description="Dataset spans 2001-2012 + 2018-2022; future years are forecast")
    Cause: str = Field(..., description="Normalised cause label (exact match required)")
    Gender: str = Field(pattern=r"^(Male|Female|Transgender)$")


class PredictionResponse(BaseModel):
    predicted_suicide_counts: float
    rmse_model_reference: Optional[float] = None
    prediction_interval_low: Optional[float] = None
    prediction_interval_high: Optional[float] = None
    features: dict


class BatchPredictionItem(BaseModel):
    features: dict
    predicted_suicide_counts: float


class BatchPredictionResponse(BaseModel):
    items: list[BatchPredictionItem]
    n: int
    mean_predicted: float


class ModelMetadata(BaseModel):
    model_type: str = "RandomForestRegressor"
    hyperparameters: dict
    train_metrics: dict
    test_metrics: dict
    feature_importance: list[dict]
    training_timestamp_utc: Optional[str] = None
    git_sha: Optional[str] = None
    input_features: list[str]
    known_categories: dict[str, list[str]]
