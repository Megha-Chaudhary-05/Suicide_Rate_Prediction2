"""Statistics hypothesis-test router.

Wraps every public function in ``src.stats_services.hypothesis`` with a thin
HTTP POST endpoint that validates input via Pydantic and normalises errors.
"""

from __future__ import annotations

import numpy as np
from fastapi import APIRouter, HTTPException, Query

from ...src.stats_services import (
    chi_square_contingency,
    one_sample_ttest,
    paired_ttest_rel,
    two_sample_ttest_ind,
    z_test,
)
from ...src.visualization import chart_distribution, chart_qqplot, normality_test
from ..schemas.stats import (
    AVAILABLE_TESTS,
    ChiSquareRequest,
    ChiSquareResponse,
    HypothesisResponse,
    OneSampleTTestRequest,
    PairedTTestRequest,
    TwoSampleTTestRequest,
    ZTestRequest,
)


router = APIRouter(prefix="/stats", tags=["statistics"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _summary_to_fake_sample(req: ZTestRequest) -> list[float]:
    """Build a synthetic sample that matches the summary stats exactly.

    Needed so we can reuse :func:`z_test` which accepts raw data by default.
    Only used when the caller provides ``sample_mean`` / ``sample_std`` /
    ``sample_size`` instead of ``data``.
    """
    assert req.sample_mean is not None and req.sample_std is not None
    assert req.sample_size is not None
    # Perfectly representative sample: n-1 copies of μ, one outlier to set s.
    n = int(req.sample_size)
    mean, std = float(req.sample_mean), float(req.sample_std)
    if n < 2 or std <= 0:
        raise HTTPException(
            status_code=422,
            detail="summary-mode z-test requires n >= 2 and sample_std > 0.",
        )
    last = mean + std * np.sqrt(n - 1)
    data = [mean] * (n - 1) + [float(last)]
    return data


def _guard(e: Exception, status: int = 422) -> HTTPException:
    return HTTPException(status_code=status, detail=str(e))


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get("/tests", summary="List available hypothesis tests")
async def list_tests() -> list[dict]:
    return [t.model_dump() for t in AVAILABLE_TESTS]


@router.post("/z-test", response_model=HypothesisResponse, summary="One-sample z-test")
async def run_ztest(req: ZTestRequest):
    try:
        if req.data is not None:
            data = req.data
        elif req.sample_mean is not None and req.sample_std and req.sample_size:
            data = _summary_to_fake_sample(req)
        else:
            raise HTTPException(
                422,
                "Provide either `data` OR all of `sample_mean`, `sample_std`, `sample_size`.",
            )
        res = z_test(
            data=data,
            null_value=req.null_value,
            alternative=req.alternative,
            alpha=req.alpha,
            population_std=req.population_std,
        )
        return res.to_dict()
    except HTTPException:
        raise
    except Exception as e:  # pragma: no cover - safety net
        raise _guard(e)


@router.post(
    "/t-test/one-sample",
    response_model=HypothesisResponse,
    summary="One-sample t-test",
)
async def run_one_sample_ttest(req: OneSampleTTestRequest):
    try:
        return one_sample_ttest(
            data=req.data,
            popmean=req.popmean,
            alternative=req.alternative,
            alpha=req.alpha,
        ).to_dict()
    except Exception as e:
        raise _guard(e)


@router.post(
    "/t-test/two-sample",
    response_model=HypothesisResponse,
    summary="Two-sample independent t-test",
)
async def run_two_sample_ttest(req: TwoSampleTTestRequest):
    try:
        return two_sample_ttest_ind(
            sample_a=req.sample_a,
            sample_b=req.sample_b,
            equal_var=req.equal_var,
            alternative=req.alternative,
            alpha=req.alpha,
        ).to_dict()
    except Exception as e:
        raise _guard(e)


@router.post(
    "/t-test/paired",
    response_model=HypothesisResponse,
    summary="Paired t-test (related samples)",
)
async def run_paired_ttest(req: PairedTTestRequest):
    try:
        return paired_ttest_rel(
            before=req.before,
            after=req.after,
            alternative=req.alternative,
            alpha=req.alpha,
        ).to_dict()
    except Exception as e:
        raise _guard(e)


@router.post(
    "/chi-square",
    response_model=ChiSquareResponse,
    summary="Pearson chi-square test of independence",
)
async def run_chi_square(req: ChiSquareRequest):
    try:
        return chi_square_contingency(
            observed=req.observed,
            alpha=req.alpha,
        ).to_dict()
    except Exception as e:
        raise _guard(e)


@router.get("/plots/distribution", summary="Distribution + KDE JSON for a sample")
async def plot_distribution(
    data: str = Query(
        ...,
        description="Comma-separated numeric values",
        examples=["98,102,110,105,95,120,100"],
    ),
    bins: int = Query(20, ge=5, le=100),
):
    try:
        values = [float(x) for x in data.split(",") if x.strip() != ""]
        return chart_distribution(values, bins=bins)
    except Exception as e:
        raise _guard(e)


@router.get("/plots/qq", summary="Q-Q plot JSON for a sample")
async def plot_qq(
    data: str = Query(
        ...,
        description="Comma-separated numeric values",
        examples=["98,102,110,105,95,120,100"],
    ),
):
    try:
        values = [float(x) for x in data.split(",") if x.strip() != ""]
        return chart_qqplot(values)
    except Exception as e:
        raise _guard(e)


@router.get("/plots/normality", summary="D'Agostino-Pearson normality test")
async def test_normality(
    data: str = Query(
        ...,
        description="Comma-separated numeric values",
        examples=["98,102,110,105,95,120,100,101,96,108"],
    ),
):
    try:
        values = [float(x) for x in data.split(",") if x.strip() != ""]
        return normality_test(values)
    except Exception as e:
        raise _guard(e)
