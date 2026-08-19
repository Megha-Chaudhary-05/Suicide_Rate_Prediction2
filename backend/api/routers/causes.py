"""Extended causes dataset + forecast router.

Serves the merged 2001-2012 + 2018-2022 cause-level dataset, its
visualisations, and the year/cause forecast.  Geography is states-only
(A & N Islands and other Union Territories excluded by design).
"""

from __future__ import annotations

from typing import Annotated, Optional

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query

from ...src.config import get_settings
from ...src.ml_services.causes_data import (
    DEFAULT_TARGET,
    load_causes_dataset,
)
from ...src.ml_services.causes_forecast import (
    annual_totals,
    cause_by_year_totals,
    forecast_year,
)
from ...src.visualization import (
    fig_causes_breakdown,
    fig_causes_forecast,
    fig_causes_trend,
)
from ..dependencies import LoadedArtifacts, require_causes_artifacts, require_causes_df
from ..schemas.causes import (
    CausesSummary,
    CauseShare,
    ForecastRequest,
    ForecastResult,
    YearlyTrend,
    YearPoint,
)


router = APIRouter(prefix="/causes", tags=["causes"])

CausesDfDep = Annotated[pd.DataFrame, Depends(require_causes_df)]
CausesArtifactsDep = Annotated[LoadedArtifacts, Depends(require_causes_artifacts)]


@router.get("/summary", response_model=CausesSummary, summary="Extended causes dataset overview")
async def causes_summary(df: CausesDfDep):
    settings = get_settings()
    totals = annual_totals(df)
    gap_years = sorted(
        set(range(int(totals["year"].min()), int(totals["year"].max()) + 1))
        - set(int(y) for y in totals["year"].unique())
    )
    return {
        "n_states": int(df["State"].nunique()),
        "n_causes": int(df["Cause"].nunique()),
        "total_rows": int(df.shape[0]),
        "total_suicides": float(df[DEFAULT_TARGET].sum()),
        "legacy_years": (2001, 2012),
        "ncrb_years": (2018, 2022),
        "year_min": int(df["Year"].min()),
        "year_max": int(df["Year"].max()),
        "gap_years": gap_years,
        "states": sorted(df["State"].unique().tolist()),
        "causes": sorted(df["Cause"].unique().tolist()),
        "notes": [
            "States only (A & N Islands and other Union Territories removed).",
            "Legacy years use the 2001-2012 Kaggle dataset; 2018-2022 rows are "
            "NCRB 'Suicides by Causes' data, normalised to the same cause taxonomy.",
            "No causes data is available for 2013-2017 - shown as a gap.",
        ],
    }


@router.get("/yearly-trend", response_model=YearlyTrend, summary="Annual suicide totals (extended)")
async def causes_yearly_trend(df: CausesDfDep):
    totals = annual_totals(df)
    observed = set(int(y) for y in totals["year"].unique())
    gap_years = sorted(
        set(range(int(totals["year"].min()), int(totals["year"].max()) + 1)) - observed
    )
    return YearlyTrend(
        years=[YearPoint(year=int(r["year"]), total=float(r["total"])) for _, r in totals.iterrows()],
        gap_years=gap_years,
    )


def _observed_shares(df: pd.DataFrame, year: Optional[int]) -> list[dict]:
    year = int(year) if year is not None else int(df["Year"].max())
    if year not in set(int(y) for y in df["Year"].unique()):
        raise HTTPException(status_code=404, detail=f"No causes data for year {year}.")
    sub = df[df["Year"] == year]
    per_cause = sub.groupby("Cause", as_index=False)[DEFAULT_TARGET].sum()
    total = float(per_cause[DEFAULT_TARGET].sum()) or 1.0
    rows = []
    for _, r in per_cause.iterrows():
        rows.append(
            {
                "cause": str(r["Cause"]),
                "count": float(r[DEFAULT_TARGET]),
                "share_pct": round(100.0 * float(r[DEFAULT_TARGET]) / total, 2),
            }
        )
    return sorted(rows, key=lambda s: (-s["share_pct"], s["cause"]))


@router.get("/shares", response_model=list[CauseShare], summary="Cause share % for a year (observed)")
async def causes_shares(
    df: CausesDfDep,
    year: Optional[int] = Query(None, ge=1900, le=2100),
):
    rows = _observed_shares(df, year)
    for i, r in enumerate(rows, start=1):
        r["rank"] = i
    return rows


@router.get("/charts/trend", summary="Extended yearly trend chart (Plotly)")
async def causes_trend_chart(df: CausesDfDep):
    totals = annual_totals(df)
    observed = set(int(y) for y in totals["year"].unique())
    gap_years = sorted(
        set(range(int(totals["year"].min()), int(totals["year"].max()) + 1)) - observed
    )
    return fig_causes_trend(totals, gap_years)


@router.get("/charts/breakdown", summary="Cause share bar chart (Plotly)")
async def causes_breakdown_chart(
    df: CausesDfDep,
    year: Optional[int] = Query(None, ge=1900, le=2100),
    top_n: int = Query(10, ge=3, le=28),
):
    rows = _observed_shares(df, year)
    chosen = int(year) if year is not None else int(df["Year"].max())
    return fig_causes_breakdown(rows, top_n=top_n, year=str(chosen))


@router.post("/predict-year", response_model=ForecastResult, summary="Forecast total + cause % for a year")
async def predict_causes_year(
    body: ForecastRequest,
    df: CausesDfDep,
    artifacts: CausesArtifactsDep,
):
    fc = forecast_year(year=body.year)
    shares = [
        CauseShare(
            cause=c["cause"],
            count=round(float(c["count"]), 2),
            share_pct=float(c["share_pct"]),
            r2=float(c.get("r2") or 0.0),
            rank=int(c.get("rank") or 0),
        )
        for c in fc.cause_shares
    ]
    return ForecastResult(
        year=fc.year,
        last_observed_year=fc.last_observed_year,
        predicted_total=fc.predicted_total,
        growth_pct=fc.growth_pct,
        historical=[
            YearPoint(year=int(h["year"]), total=float(h["total"]))
            for h in fc.historical
        ],
        cause_shares=shares,
        top_causes=shares[:5],
        gap_years=fc.gap_years,
        method=fc.method,
        notes=fc.notes,
    )


@router.get("/charts/forecast", summary="Historical + forecast chart (Plotly)")
async def causes_forecast_chart(
    df: CausesDfDep,
    artifacts: CausesArtifactsDep,
    year: Optional[int] = Query(None, ge=1900, le=2100),
):
    fc = forecast_year(year=year)
    return fig_causes_forecast(fc)


__all__ = ["router"]
