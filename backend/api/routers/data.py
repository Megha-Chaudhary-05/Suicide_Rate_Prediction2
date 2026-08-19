"""Data explorer + dashboard charts router."""

from __future__ import annotations

from typing import Annotated, Optional

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query

from ...src.visualization import (
    chart_correlation_matrix,
    chart_diagnostic,
    chart_histogram_numeric,
    chart_suicides_by_age_gender,
    chart_suicides_by_age_group,
    chart_suicides_by_gender_age_group,
    chart_suicides_by_state,
    chart_suicides_by_type,
    chart_suicides_by_type_code,
    chart_suicides_year_line,
    chart_suicides_year_trend,
)
from ..dependencies import LoadedArtifacts, require_artifacts, require_cleaned_df
from ..schemas.data import DataSummary, FilterParams, PagedData


router = APIRouter(prefix="/data", tags=["data-explorer"])


CleanedDep = Annotated[pd.DataFrame, Depends(require_cleaned_df)]
ArtifactsDep = Annotated[LoadedArtifacts, Depends(require_artifacts)]


def _apply_filter(df: pd.DataFrame, p: FilterParams) -> pd.DataFrame:
    out = df
    if p.state:
        out = out[out["State"].isin(p.state)]
    if p.year_min is not None:
        out = out[out["Year"] >= int(p.year_min)]
    if p.year_max is not None:
        out = out[out["Year"] <= int(p.year_max)]
    if p.type_code:
        out = out[out["Type_code"].isin(p.type_code)]
    if p.gender:
        out = out[out["Gender"].isin(p.gender)]
    if p.age_group:
        out = out[out["Age_group"].isin(p.age_group)]
    if p.search_type:
        out = out[out["Type"].astype(str).str.contains(p.search_type, case=False, na=False)]
    return out


@router.get("/summary", response_model=DataSummary, summary="High-level dataset overview")
async def data_summary(artifacts: ArtifactsDep, df: CleanedDep):
    pre = artifacts.preprocessor
    numeric_cols = df.select_dtypes(include="number")
    total_suicides = float(numeric_cols["Suicide_counts"].sum()) if "Suicide_counts" in numeric_cols else 0.0
    return {
        "rows_cleaned": int(df.shape[0]),
        # The states-only dataframe served here no longer matches the IQR
        # row count baked into the legacy preprocessor snapshot, so both
        # counts now report the served (states-only) row total.
        "rows_after_iqr": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "feature_columns": list(pre.feature_columns) if pre else list(df.select_dtypes(include="number").columns),
        "target_column": pre.target_column if pre else "Suicide_counts",
        "n_states": int(df["State"].nunique()),
        "n_type_codes": int(df["Type_code"].nunique()),
        "n_types": int(df["Type"].nunique()),
        "n_age_groups": int(df["Age_group"].nunique()),
        "year_min": int(df["Year"].min()) if "Year" in df.columns else None,
        "year_max": int(df["Year"].max()) if "Year" in df.columns else None,
        "total_suicides": total_suicides,
        "mean_suicides_per_row": float(total_suicides / max(1, df.shape[0])),
    }


@router.get("/states", summary="Unique states present in the dataset")
async def list_states(df: CleanedDep):
    return sorted([str(x) for x in df["State"].dropna().unique().tolist()])


@router.get("/type-codes", summary="Unique Type_code categories")
async def list_type_codes(df: CleanedDep):
    return sorted([str(x) for x in df["Type_code"].dropna().unique().tolist()])


@router.get("/age-groups", summary="Unique Age_group categories")
async def list_age_groups(df: CleanedDep):
    return sorted([str(x) for x in df["Age_group"].dropna().unique().tolist()])


@router.get("/genders", summary="Unique Gender categories")
async def list_genders(df: CleanedDep):
    return sorted([str(x) for x in df["Gender"].dropna().unique().tolist()])


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------

@router.get("/charts/correlation")
async def corr_matrix(df: CleanedDep):
    return chart_correlation_matrix(df)


@router.get("/charts/histogram")
async def histogram(
    df: CleanedDep,
    column: str = Query("Suicide_counts"),
    bins: int = Query(20, ge=5, le=100),
):
    try:
        return chart_histogram_numeric(df, column=column, bins=bins)
    except KeyError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.get("/charts/age-gender")
async def age_gender_chart(
    df: CleanedDep,
    state: Optional[str] = None,
    year: Optional[int] = None,
):
    sub = df
    if state:
        sub = sub[sub["State"] == state]
    if year is not None:
        sub = sub[sub["Year"] == int(year)]
    if sub.empty:
        raise HTTPException(status_code=404, detail="Filter produced an empty slice.")
    return chart_suicides_by_age_gender(sub)


@router.get("/charts/by-state")
async def by_state_chart(
    df: CleanedDep,
    year: Optional[int] = None,
    top_n: Optional[int] = Query(None, ge=5, le=100),
):
    sub = df if year is None else df[df["Year"] == int(year)]
    if sub.empty:
        raise HTTPException(status_code=404, detail="Filter produced empty slice.")
    return chart_suicides_by_state(sub, top_n=top_n)


@router.get("/charts/year-trend")
async def year_trend(df: CleanedDep):
    return chart_suicides_year_trend(df)


@router.get("/charts/year-line")
async def year_line(df: CleanedDep):
    return chart_suicides_year_line(df)


@router.get("/charts/by-age-group")
async def by_age(df: CleanedDep):
    return chart_suicides_by_age_group(df)


@router.get("/charts/by-gender-age-group")
async def by_gender_age(df: CleanedDep):
    return chart_suicides_by_gender_age_group(df)


@router.get("/charts/by-type-code")
async def by_type_code(df: CleanedDep):
    return chart_suicides_by_type_code(df)


@router.get("/charts/by-type")
async def by_type(
    df: CleanedDep,
    top_n: int = Query(40, ge=5, le=100),
):
    return chart_suicides_by_type(df, top_n=top_n)


@router.get("/charts/diagnostic/{column}")
async def diagnostic(column: str, df: CleanedDep):
    try:
        return chart_diagnostic(df, column)
    except KeyError as e:
        raise HTTPException(status_code=422, detail=f"Unknown column: {e}")


# ---------------------------------------------------------------------------
# Paginated raw rows
# ---------------------------------------------------------------------------

@router.get("/raw", response_model=PagedData, summary="Paginated rows with optional filters")
async def raw_rows(
    df: CleanedDep,
    state: Optional[list[str]] = Query(None),
    year_min: Optional[int] = None,
    year_max: Optional[int] = None,
    type_code: Optional[list[str]] = Query(None),
    gender: Optional[list[str]] = Query(None),
    age_group: Optional[list[str]] = Query(None),
    search_type: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
):
    params = FilterParams(
        state=state,
        year_min=year_min,
        year_max=year_max,
        type_code=type_code,
        gender=gender,
        age_group=age_group,
        search_type=search_type,
        page=page,
        page_size=page_size,
    )
    sub = _apply_filter(df, params)
    total = int(sub.shape[0])
    total_pages = max(1, (total + page_size - 1) // page_size)
    start = (page - 1) * page_size
    end = start + page_size
    slice_df = sub.iloc[start:end]
    rows = slice_df.where(pd.notnull(slice_df), None).to_dict(orient="records")
    return PagedData(
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        total_rows=total,
        columns=list(sub.columns),
        rows=[{k: (None if pd.isna(v) else v) for k, v in r.items()} for r in rows],
    )
