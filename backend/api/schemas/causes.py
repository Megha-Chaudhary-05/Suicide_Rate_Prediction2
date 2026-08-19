"""Pydantic schemas for the extended causes dataset + forecast endpoints."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class CausesSummary(BaseModel):
    n_states: int
    n_causes: int
    total_rows: int
    total_suicides: float
    legacy_years: tuple[int, int]
    ncrb_years: tuple[int, int]
    year_min: int
    year_max: int
    gap_years: list[int]
    states: list[str]
    causes: list[str]
    notes: list[str]


class YearPoint(BaseModel):
    year: int
    total: float


class YearlyTrend(BaseModel):
    years: list[YearPoint]
    gap_years: list[int]


class CauseShare(BaseModel):
    cause: str
    count: float
    share_pct: float
    r2: Optional[float] = None
    rank: Optional[int] = None


class ForecastRequest(BaseModel):
    year: Optional[int] = Field(
        None, ge=2001, le=2100, description="Target year; defaults to next year"
    )


class ForecastResult(BaseModel):
    year: int
    last_observed_year: int
    predicted_total: float
    growth_pct: Optional[float] = None
    historical: list[YearPoint]
    cause_shares: list[CauseShare]
    top_causes: list[CauseShare]
    gap_years: list[int]
    method: str
    notes: list[str]
