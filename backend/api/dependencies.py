"""API-wide dependencies + lifespan startup/shutdown helpers.

The key pattern here: model artifacts are loaded ONCE at process startup,
stored on ``app.state``, and re-used for every request via the
``get_loaded_artifacts`` / ``get_loaded_model`` dependencies.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Request

from ..src.config import Settings, get_settings
from ..src.ml_services import (
    PreprocessorArtifacts,
    clean_dataframe,
    filter_india_states,
    load_raw_csv,
)
from ..src.ml_services.causes_data import load_causes_dataset


@dataclass
class LoadedArtifacts:
    """Everything loaded from ``artifacts/`` at startup."""

    preprocessor: Optional[PreprocessorArtifacts]
    model: Optional[Any]
    model_metadata: dict
    # Cleaned full dataframe (small — keep in memory for chart endpoints)
    cleaned_df: Optional[pd.DataFrame]
    # Encoded dataframe (for data explorer table)
    raw_df: Optional[pd.DataFrame]
    # Extended causes deployment (2001-2012 + 2018-2022)
    causes_preprocessor: Optional[Any] = None
    causes_model: Optional[Any] = None
    causes_df: Optional[pd.DataFrame] = None


def _try_load(
    path: Path, desc: str, log_fn=print,
):
    if not path.exists():
        log_fn(
            f"[startup] {desc} NOT FOUND at {path}. "
            "Prediction/data-explorer endpoints will return 503 until "
            "`python -m backend.training_script` is run."
        )
        return None
    return joblib.load(path)


async def load_cleaned_df_in_memory(
    settings: Settings,
) -> Optional[pd.DataFrame]:
    """Return cleaned + states-only dataframe for chart endpoints; ``None`` if CSV missing."""
    try:
        loaded = load_raw_csv(settings=settings)
    except FileNotFoundError:
        return None
    cleaned = clean_dataframe(loaded.dataframe, settings=settings)
    return filter_india_states(cleaned, settings=settings)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan — load artifacts once, attach to ``app.state``."""
    settings: Settings = get_settings()

    pre = _try_load(settings.preprocessor_artifact_path, "Preprocessor")
    model = _try_load(settings.model_artifact_path, "Trained RF model")
    causes_pre = _try_load(
        settings.causes_preprocessor_artifact_path, "Causes preprocessor"
    )
    causes_model = _try_load(
        settings.causes_model_artifact_path, "Causes RF model"
    )
    cleaned_df = await load_cleaned_df_in_memory(settings)

    causes_df = None
    try:
        causes_df = load_causes_dataset(settings)
    except FileNotFoundError:
        causes_df = None

    app.state.artifacts = LoadedArtifacts(
        preprocessor=pre,
        model=model,
        model_metadata={
            "preprocessor_path": str(settings.preprocessor_artifact_path),
            "model_path": str(settings.model_artifact_path),
        },
        cleaned_df=cleaned_df,
        raw_df=cleaned_df,
        causes_preprocessor=causes_pre,
        causes_model=causes_model,
        causes_df=causes_df,
    )

    yield

    # Nothing to tear down (joblib artifacts are process-memory only)


def require_artifacts(request: Request) -> LoadedArtifacts:
    """Dependency that raises 503 if artifacts haven't been trained yet."""
    artifacts: LoadedArtifacts = request.app.state.artifacts
    if artifacts.preprocessor is None or artifacts.model is None:
        raise HTTPException(
            status_code=503,
            detail=(
                "Model artifacts are not yet available.  Run "
                "`python -m backend.training_script` to train and persist the model."
            ),
        )
    return artifacts


def require_cleaned_df(request: Request) -> pd.DataFrame:
    artifacts: LoadedArtifacts = request.app.state.artifacts
    if artifacts.cleaned_df is None:
        settings = get_settings()
        raise HTTPException(
            status_code=503,
            detail=(
                "Dataset unavailable.  Place the suicides CSV at "
                f"{settings.suicides_raw_csv_path} and re-run training."
            ),
        )
    return artifacts.cleaned_df


def require_causes_artifacts(request: Request) -> LoadedArtifacts:
    """Dependency for the extended causes model — raises 503 if not trained."""
    artifacts: LoadedArtifacts = request.app.state.artifacts
    if artifacts.causes_preprocessor is None or artifacts.causes_model is None:
        raise HTTPException(
            status_code=503,
            detail=(
                "Causes model artifacts are not yet available.  Run "
                "`python -m backend.training_script --causes` to build them."
            ),
        )
    return artifacts


def require_causes_df(request: Request) -> pd.DataFrame:
    artifacts: LoadedArtifacts = request.app.state.artifacts
    if artifacts.causes_df is None:
        settings = get_settings()
        raise HTTPException(
            status_code=503,
            detail=(
                "Causes dataset unavailable.  Place the NCRB causes CSV at "
                f"{settings.causes_raw_csv_path} and run "
                "`python -m backend.training_script --causes`."
            ),
        )
    return artifacts.causes_df


__all__ = [
    "LoadedArtifacts",
    "lifespan",
    "require_artifacts",
    "require_causes_artifacts",
    "require_causes_df",
    "require_cleaned_df",
]
