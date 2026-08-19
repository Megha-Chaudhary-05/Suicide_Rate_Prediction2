"""Pydantic request/response schemas for the statistics endpoints."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


Alternative = Literal["two-sided", "larger", "smaller"]


# ---------------------------------------------------------------------------
# Shared result shape  (matches HypothesisResult.to_dict())
# ---------------------------------------------------------------------------

class HypothesisResponse(BaseModel):
    method: str
    statistic: float
    p_value: float
    critical_value: float
    alpha: float
    degrees_of_freedom: Optional[float] = None
    confidence_interval: list[float]
    reject_null_hypothesis: bool
    interpretation: str


class ChiSquareResponse(HypothesisResponse):
    dof: int
    expected: list[list[float]]
    observed: list[list[float]]


# ---------------------------------------------------------------------------
# Z-test
# ---------------------------------------------------------------------------

class ZTestRequest(BaseModel):
    """Either raw ``data`` OR summary stats (sample_mean, sample_size, ...)."""

    data: Optional[list[float]] = Field(
        None,
        description="Raw sample observations.",
        examples=[[98, 102, 110, 105, 95]],
    )
    sample_mean: Optional[float] = Field(None, ge=-1e12, le=1e12)
    sample_size: Optional[int] = Field(None, ge=2)
    sample_std: Optional[float] = Field(None, gt=0)
    null_value: float = Field(..., description="H₀ population mean")
    alternative: Alternative = "larger"
    alpha: float = Field(0.05, ge=0.001, le=0.20)
    population_std: Optional[float] = Field(
        None,
        gt=0,
        description="If provided, classical z-test (known σ).  Otherwise sample σ fallback.",
    )


# ---------------------------------------------------------------------------
# t-tests
# ---------------------------------------------------------------------------

class OneSampleTTestRequest(BaseModel):
    data: list[float] = Field(..., min_length=3)
    popmean: float
    alternative: Alternative = "two-sided"
    alpha: float = Field(0.05, ge=0.001, le=0.20)


class TwoSampleTTestRequest(BaseModel):
    sample_a: list[float] = Field(..., min_length=3)
    sample_b: list[float] = Field(..., min_length=3)
    equal_var: bool = True
    alternative: Alternative = "two-sided"
    alpha: float = Field(0.05, ge=0.001, le=0.20)


class PairedTTestRequest(BaseModel):
    before: list[float] = Field(..., min_length=3)
    after: list[float] = Field(..., min_length=3)
    alternative: Alternative = "two-sided"
    alpha: float = Field(0.05, ge=0.001, le=0.20)


# ---------------------------------------------------------------------------
# Chi-square
# ---------------------------------------------------------------------------

class ChiSquareRequest(BaseModel):
    observed: list[list[float]] = Field(
        ...,
        min_length=2,
        description="2-D contingency table (rows × cols); at least 2×2.",
        examples=[[[60, 97], [33, 54]]],
    )
    alpha: float = Field(0.05, ge=0.001, le=0.20)


# ---------------------------------------------------------------------------
# Catalog response
# ---------------------------------------------------------------------------

class TestInfo(BaseModel):
    key: str
    name: str
    description: str
    endpoint: str
    method: str


AVAILABLE_TESTS: list[TestInfo] = [
    TestInfo(
        key="z-test",
        name="One-sample z-test",
        description=(
            "Test whether the sample mean differs from a known population mean. "
            "Pass raw data, or summary statistics."
        ),
        endpoint="/api/v1/stats/z-test",
        method="POST",
    ),
    TestInfo(
        key="ttest-1s",
        name="One-sample t-test",
        description="Compare sample mean to a hypothesised population mean.",
        endpoint="/api/v1/stats/t-test/one-sample",
        method="POST",
    ),
    TestInfo(
        key="ttest-2s",
        name="Two-sample independent t-test",
        description="Compare means of two independent samples.",
        endpoint="/api/v1/stats/t-test/two-sample",
        method="POST",
    ),
    TestInfo(
        key="ttest-paired",
        name="Paired t-test (related samples)",
        description="Before/after on the same subjects — paired differences.",
        endpoint="/api/v1/stats/t-test/paired",
        method="POST",
    ),
    TestInfo(
        key="chi2",
        name="Pearson chi-square test of independence",
        description="Test association between two categorical variables from a contingency table.",
        endpoint="/api/v1/stats/chi-square",
        method="POST",
    ),
]
