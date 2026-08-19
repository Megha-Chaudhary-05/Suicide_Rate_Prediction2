"""FastAPI application package.

Public items re-exported for convenience: main, routers, schemas, dependencies.
"""

from .dependencies import (
    LoadedArtifacts,
    lifespan,
    require_artifacts,
    require_causes_artifacts,
    require_causes_df,
    require_cleaned_df,
)
from .routers import (
    causes_router,
    data_router,
    plotly_router,
    predictions_router,
    stats_router,
)
from .schemas import (
    AVAILABLE_TESTS,
    Alternative,
    CauseFeatures,
    ChiSquareRequest,
    ChiSquareResponse,
    DataSummary,
    FilterParams,
    ForecastRequest,
    ForecastResult,
    HypothesisResponse,
    ModelMetadata,
    OneSampleTTestRequest,
    PagedData,
    PairedTTestRequest,
    PredictionResponse,
    TestInfo,
    TwoSampleTTestRequest,
    ZTestRequest,
)

__all__ = [
    "AVAILABLE_TESTS",
    "Alternative",
    "CauseFeatures",
    "ChiSquareRequest",
    "ChiSquareResponse",
    "DataSummary",
    "FilterParams",
    "ForecastRequest",
    "ForecastResult",
    "HypothesisResponse",
    "LoadedArtifacts",
    "ModelMetadata",
    "OneSampleTTestRequest",
    "PagedData",
    "PairedTTestRequest",
    "PredictionResponse",
    "TestInfo",
    "TwoSampleTTestRequest",
    "ZTestRequest",
    "causes_router",
    "data_router",
    "lifespan",
    "plotly_router",
    "predictions_router",
    "require_artifacts",
    "require_causes_artifacts",
    "require_causes_df",
    "require_cleaned_df",
    "stats_router",
]
