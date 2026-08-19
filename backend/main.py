"""FastAPI application entry point.

Run with:
    cd backend
    uvicorn backend.main:app --reload --port 8000

Or from the project root:
    uvicorn backend.main:app --reload --port 8000
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from .api import (
    causes_router,
    data_router,
    plotly_router,
    predictions_router,
    stats_router,
)
from .api.dependencies import lifespan
from .src.config import get_settings


settings = get_settings()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Hypothesis testing toolkit + India suicides prediction ML backend. "
        "Extracted from two Jupyter notebooks into a layered architecture."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", include_in_schema=False)
async def root_redirect() -> RedirectResponse:
    return RedirectResponse(url="/docs")


@app.get("/health", tags=["meta"])
async def healthcheck() -> dict:
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
        "dataset_available": settings.suicides_raw_csv_path.exists(),
        "model_available": settings.model_artifact_path.exists(),
        "preprocessor_available": settings.preprocessor_artifact_path.exists(),
        "causes_dataset_available": settings.causes_extended_csv_path.exists(),
        "causes_model_available": settings.causes_model_artifact_path.exists(),
        "causes_preprocessor_available": settings.causes_preprocessor_artifact_path.exists(),
    }


app.include_router(stats_router, prefix="/api/v1")
app.include_router(predictions_router, prefix="/api/v1")
app.include_router(data_router, prefix="/api/v1")
app.include_router(plotly_router, prefix="/api/v1")
app.include_router(causes_router, prefix="/api/v1")
