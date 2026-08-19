"""FastAPI routers package."""

from .causes import router as causes_router
from .data import router as data_router
from .plotly import router as plotly_router
from .predictions import router as predictions_router
from .stats import router as stats_router

__all__ = [
    "causes_router",
    "data_router",
    "plotly_router",
    "predictions_router",
    "stats_router",
]
