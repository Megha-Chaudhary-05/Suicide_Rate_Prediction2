"""Plotly chart endpoints — interactive versions of every notebook visualization.

All aggregate endpoints accept the same optional filters (state, year range,
gender, age group) so the Data Explorer UI can drive every chart live.
"""

from __future__ import annotations

from typing import Annotated, Optional

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query

from ...src.ml_services import transform
from ...src.visualization import (
    fig_age_gender_bar,
    fig_age_group_bar,
    fig_correlation_heatmap,
    fig_correlation_heatmap_encoded,
    fig_diagnostic,
    fig_feature_importance,
    fig_gender_age_bar,
    fig_histogram,
    fig_state_totals,
    fig_type_bar,
    fig_type_code_bar,
    fig_year_bar,
    fig_year_line,
)
from ..dependencies import LoadedArtifacts, require_artifacts, require_cleaned_df


router = APIRouter(prefix="/data/plotly", tags=["data-explorer-plotly"])

CleanedDep = Annotated[pd.DataFrame, Depends(require_cleaned_df)]
ArtifactsDep = Annotated[LoadedArtifacts, Depends(require_artifacts)]


def _filter(
    df: pd.DataFrame,
    state: Optional[list[str]] = None,
    year_min: Optional[int] = None,
    year_max: Optional[int] = None,
    gender: Optional[list[str]] = None,
    age_group: Optional[list[str]] = None,
) -> pd.DataFrame:
    out = df
    if state:
        out = out[out["State"].isin(state)]
    if year_min is not None:
        out = out[out["Year"] >= int(year_min)]
    if year_max is not None:
        out = out[out["Year"] <= int(year_max)]
    if gender:
        out = out[out["Gender"].isin(gender)]
    if age_group:
        out = out[out["Age_group"].isin(age_group)]
    return out


class Filters:
    """Shared optional filter query params applied to every chart endpoint."""

    def __init__(self, state=None, year_min=None, year_max=None,
                 gender=None, age_group=None):
        self.state = state
        self.year_min = year_min
        self.year_max = year_max
        self.gender = gender
        self.age_group = age_group


def _use(df: pd.DataFrame, f: Filters) -> pd.DataFrame:
    out = _filter(df, f.state, f.year_min, f.year_max, f.gender, f.age_group)
    if out.empty:
        raise HTTPException(status_code=404, detail="Filters produced an empty slice.")
    return out


def filters(
    state: Optional[list[str]] = Query(None, description="State/UT names"),
    year_min: Optional[int] = Query(None, ge=2001, le=2012),
    year_max: Optional[int] = Query(None, ge=2001, le=2012),
    gender: Optional[list[str]] = Query(None),
    age_group: Optional[list[str]] = Query(None),
) -> Filters:
    return Filters(state, year_min, year_max, gender, age_group)


@router.get("/histogram", summary="Distribution histogram (Plotly)")
async def histogram(
    df: CleanedDep,
    column: str = Query("Suicide_counts"),
    bins: int = Query(40, ge=5, le=200),
    f: Filters = Depends(filters),
):
    sub = _use(df, f)
    try:
        return fig_histogram(sub, column=column, bins=bins)
    except KeyError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.get("/correlation", summary="Correlation heatmap, numeric columns (Plotly)")
async def correlation(df: CleanedDep, f: Filters = Depends(filters)):
    return fig_correlation_heatmap(_use(df, f))


@router.get("/correlation-encoded", summary="Correlation heatmap, encoded features (Plotly)")
async def correlation_encoded(df: CleanedDep, artifacts: ArtifactsDep,
                              f: Filters = Depends(filters)):
    encoded = transform(_use(df, f), artifacts.preprocessor, apply_iqr=True)
    return fig_correlation_heatmap_encoded(encoded, artifacts.preprocessor)


@router.get("/age-gender", summary="Age group x Gender bar (Plotly)")
async def age_gender(df: CleanedDep, f: Filters = Depends(filters)):
    return fig_age_gender_bar(_use(df, f))


@router.get("/state-totals", summary="State-wise totals barh (Plotly)")
async def state_totals(df: CleanedDep,
                       top_n: Optional[int] = Query(None, ge=5, le=40),
                       f: Filters = Depends(filters)):
    return fig_state_totals(_use(df, f), top_n=top_n)


@router.get("/gender-age", summary="Gender x Age group grouped bar (Plotly)")
async def gender_age(df: CleanedDep, f: Filters = Depends(filters)):
    return fig_gender_age_bar(_use(df, f))


@router.get("/year-bar", summary="Year-wise totals bar (Plotly)")
async def year_bar(df: CleanedDep, f: Filters = Depends(filters)):
    return fig_year_bar(_use(df, f))


@router.get("/year-line", summary="Year-wise trend line (Plotly)")
async def year_line(df: CleanedDep, f: Filters = Depends(filters)):
    return fig_year_line(_use(df, f))


@router.get("/age-group", summary="Age-group totals bar (Plotly)")
async def age_group(df: CleanedDep, f: Filters = Depends(filters)):
    return fig_age_group_bar(_use(df, f))


@router.get("/type-code", summary="Type_code totals barh (Plotly)")
async def type_code(df: CleanedDep, f: Filters = Depends(filters)):
    return fig_type_code_bar(_use(df, f))


@router.get("/type", summary="Top-N suicide causes barh (Plotly)")
async def type_bar(df: CleanedDep, top_n: int = Query(20, ge=5, le=50),
                   f: Filters = Depends(filters)):
    return fig_type_bar(_use(df, f), top_n=top_n)


@router.get("/diagnostic/{column}", summary="Histogram + Q-Q + Box diagnostic (Plotly)")
async def diagnostic(df: CleanedDep, column: str, f: Filters = Depends(filters)):
    try:
        return fig_diagnostic(_use(df, f), column=column)
    except KeyError as e:
        raise HTTPException(status_code=422, detail=f"Unknown column: {e}")


@router.get("/feature-importance", summary="Model feature importance (Plotly)")
async def feature_importance(artifacts: ArtifactsDep):
    model = artifacts.model
    importances = model.feature_importances_
    features = list(artifacts.preprocessor.feature_columns)
    return fig_feature_importance(dict(zip(features, importances)))


__all__ = ["router"]
