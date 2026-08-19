"""Pydantic schemas for the data explorer / charts endpoints."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class DataSummary(BaseModel):
    rows_cleaned: int
    rows_after_iqr: int
    columns: int
    feature_columns: list[str]
    target_column: str
    n_states: int
    n_type_codes: int
    n_types: int
    n_age_groups: int
    year_min: Optional[int] = None
    year_max: Optional[int] = None
    total_suicides: float
    mean_suicides_per_row: float


class PagedData(BaseModel):
    page: int
    page_size: int
    total_pages: int
    total_rows: int
    columns: list[str]
    rows: list[dict[str, Any]]


class FilterParams(BaseModel):
    state: Optional[list[str]] = Field(None, description="Filter by State (OR)")
    year_min: Optional[int] = None
    year_max: Optional[int] = None
    type_code: Optional[list[str]] = None
    gender: Optional[list[str]] = None
    age_group: Optional[list[str]] = None
    search_type: Optional[str] = Field(None, description="Substring filter on Type column")
    page: int = Field(1, ge=1)
    page_size: int = Field(50, ge=1, le=500)
