"""Hypothesis testing services.

Pure functions extracted from [Stats Z-test.ipynb](file:///C:/Users/megha/OneDrive/Documents/Stats%20Z-test.ipynb).

Every function returns a typed dict, never prints.  Callers (API / CLI / tests)
are responsible for presentation.

All functions are deterministic wrappers around scipy / statsmodels primitives
with normalised response keys so that the FastAPI layer can return uniform
``HypothesisResult`` objects.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Sequence, Optional

import numpy as np
import scipy.stats as stats
from statsmodels.stats.weightstats import ztest as sm_ztest


Alternative = Literal["two-sided", "larger", "smaller"]


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

@dataclass
class HypothesisResult:
    """Uniform response for every hypothesis test in this module."""

    method: str
    statistic: float
    p_value: float
    critical_value: float
    alpha: float
    degrees_of_freedom: Optional[float] = None
    confidence_interval: tuple[float, float] = field(default=(float("nan"), float("nan")))
    reject_null_hypothesis: bool = False
    interpretation: str = ""

    def to_dict(self) -> dict:
        """Plain dict — FastAPI/Pydantic handles JSON serialisation."""
        return {
            "method": self.method,
            "statistic": float(self.statistic),
            "p_value": float(self.p_value),
            "critical_value": float(self.critical_value),
            "alpha": float(self.alpha),
            "degrees_of_freedom": (
                float(self.degrees_of_freedom) if self.degrees_of_freedom is not None else None
            ),
            "confidence_interval": [
                float(self.confidence_interval[0]),
                float(self.confidence_interval[1]),
            ],
            "reject_null_hypothesis": bool(self.reject_null_hypothesis),
            "interpretation": self.interpretation,
        }


def _reject(p_value: float, alpha: float) -> bool:
    return bool(p_value < alpha)


def _interpret(reject: bool, alpha: float, tails: str = "two-sided") -> str:
    verdict = (
        "Reject the null hypothesis"
        if reject
        else "Fail to reject the null hypothesis"
    )
    return (
        f"{verdict} at the α = {alpha:.3g} significance level "
        f"({tails} test)."
    )


def _coerce_array(x: Sequence[float] | np.ndarray) -> np.ndarray:
    arr = np.asarray(list(x), dtype=float)
    if arr.ndim != 1 or arr.size < 2:
        raise ValueError(
            "Sample must be a flat 1-D sequence with at least 2 observations."
        )
    if np.isnan(arr).any() or np.isinf(arr).any():
        raise ValueError("Sample contains NaN or Inf values.")
    return arr


# ---------------------------------------------------------------------------
# Z – test  (manual + statsmodels wrappers, identical semantics to notebook)
# ---------------------------------------------------------------------------

def z_test(
    data: Sequence[float] | np.ndarray,
    null_value: float,
    alternative: Alternative = "larger",
    alpha: float = 0.05,
    population_std: Optional[float] = None,
) -> HypothesisResult:
    """One-sample z-test against ``null_value``.

    Uses ``statsmodels.stats.weightstats.ztest`` which matches the library
    version in notebook cell [99] (``ztest(data, value=..., alternative=...)``).

    If ``population_std`` is provided the classical textbook formula is used
    directly — otherwise statsmodels falls back to the sample estimate and a
    warning is emitted implicitly.
    """
    if not (0 < alpha < 1):
        raise ValueError("alpha must lie in (0, 1).")
    x = _coerce_array(data)
    n = x.size
    sample_mean = float(np.mean(x))
    sample_std = float(np.std(x, ddof=1))
    std = population_std if population_std is not None else sample_std

    if alternative == "two-sided":
        q = 1 - alpha / 2
    else:
        q = 1 - alpha
    critical_value = float(stats.norm.ppf(q))

    if population_std is None:
        z_score, p_value = sm_ztest(
            x, value=null_value, alternative=alternative
        )
        z_score, p_value = float(z_score), float(p_value)
    else:
        z_score = (sample_mean - null_value) / (std / np.sqrt(n))
        if alternative == "larger":
            p_value = float(1 - stats.norm.cdf(z_score))
        elif alternative == "smaller":
            p_value = float(stats.norm.cdf(z_score))
        else:
            p_value = float(2 * (1 - stats.norm.cdf(abs(z_score))))

    half_width = critical_value * std / np.sqrt(n)
    ci = (sample_mean - half_width, sample_mean + half_width)

    reject = _reject(p_value, alpha)
    return HypothesisResult(
        method="One-sample z-test"
        + (" (known population σ)" if population_std else " (sample σ)"),
        statistic=z_score,
        p_value=p_value,
        critical_value=critical_value,
        alpha=alpha,
        degrees_of_freedom=None,
        confidence_interval=ci,
        reject_null_hypothesis=reject,
        interpretation=_interpret(reject, alpha, alternative),
    )


# ---------------------------------------------------------------------------
# t – tests
# ---------------------------------------------------------------------------

def one_sample_ttest(
    data: Sequence[float] | np.ndarray,
    popmean: float,
    alternative: Alternative = "two-sided",
    alpha: float = 0.05,
) -> HypothesisResult:
    """One-sample t-test — mirrors notebook cell [c23e3692]."""
    x = _coerce_array(data)
    res = stats.ttest_1samp(x, popmean=popmean, alternative=alternative)
    n = x.size
    df = n - 1
    if alternative == "two-sided":
        q = 1 - alpha / 2
    else:
        q = 1 - alpha
    critical_value = float(stats.t.ppf(q, df))
    ci = tuple(
        float(v)
        for v in stats.t.interval(
            1 - alpha if alternative == "two-sided" else 1 - 2 * alpha,
            df,
            loc=np.mean(x),
            scale=stats.sem(x),
        )
    )
    reject = _reject(res.pvalue, alpha)
    return HypothesisResult(
        method="One-sample t-test",
        statistic=float(res.statistic),
        p_value=float(res.pvalue),
        critical_value=critical_value,
        alpha=alpha,
        degrees_of_freedom=float(df),
        confidence_interval=ci,
        reject_null_hypothesis=reject,
        interpretation=_interpret(reject, alpha, alternative),
    )


def two_sample_ttest_ind(
    sample_a: Sequence[float] | np.ndarray,
    sample_b: Sequence[float] | np.ndarray,
    equal_var: bool = True,
    alternative: Alternative = "two-sided",
    alpha: float = 0.05,
) -> HypothesisResult:
    """Two-sample (independent) t-test — mirrors notebook cell [7137d21a]."""
    a, b = _coerce_array(sample_a), _coerce_array(sample_b)
    res = stats.ttest_ind(a, b, equal_var=equal_var, alternative=alternative)
    if equal_var:
        df = a.size + b.size - 2
    else:
        # Welch–Satterthwaite
        var_a, var_b = np.var(a, ddof=1), np.var(b, ddof=1)
        num = (var_a / a.size + var_b / b.size) ** 2
        denom = (var_a / a.size) ** 2 / (a.size - 1) + (var_b / b.size) ** 2 / (b.size - 1)
        df = num / denom
    if alternative == "two-sided":
        q = 1 - alpha / 2
    else:
        q = 1 - alpha
    critical_value = float(stats.t.ppf(q, df))
    diff = float(np.mean(a) - np.mean(b))
    if equal_var:
        sp2 = (
            ((a.size - 1) * np.var(a, ddof=1) + (b.size - 1) * np.var(b, ddof=1))
            / df
        )
        se = float(np.sqrt(sp2 * (1 / a.size + 1 / b.size)))
    else:
        se = float(np.sqrt(np.var(a, ddof=1) / a.size + np.var(b, ddof=1) / b.size))
    hw = critical_value * se
    ci = (diff - hw, diff + hw)
    reject = _reject(res.pvalue, alpha)
    return HypothesisResult(
        method="Two-sample independent t-test ("
        + ("pooled variance" if equal_var else "Welch")
        + ")",
        statistic=float(res.statistic),
        p_value=float(res.pvalue),
        critical_value=critical_value,
        alpha=alpha,
        degrees_of_freedom=float(df),
        confidence_interval=ci,
        reject_null_hypothesis=reject,
        interpretation=_interpret(reject, alpha, alternative),
    )


def paired_ttest_rel(
    before: Sequence[float] | np.ndarray,
    after: Sequence[float] | np.ndarray,
    alternative: Alternative = "two-sided",
    alpha: float = 0.05,
) -> HypothesisResult:
    """Paired (dependent) t-test — mirrors notebook cell [26e30aa4]."""
    a, b = _coerce_array(before), _coerce_array(after)
    if a.size != b.size:
        raise ValueError("Paired t-test requires equal-length samples.")
    res = stats.ttest_rel(a, b, alternative=alternative)
    n = a.size
    df = n - 1
    if alternative == "two-sided":
        q = 1 - alpha / 2
    else:
        q = 1 - alpha
    critical_value = float(stats.t.ppf(q, df))
    diff = b - a
    ci = tuple(
        float(v)
        for v in stats.t.interval(
            1 - alpha if alternative == "two-sided" else 1 - 2 * alpha,
            df,
            loc=np.mean(diff),
            scale=stats.sem(diff),
        )
    )
    reject = _reject(res.pvalue, alpha)
    return HypothesisResult(
        method="Paired t-test (related samples)",
        statistic=float(res.statistic),
        p_value=float(res.pvalue),
        critical_value=critical_value,
        alpha=alpha,
        degrees_of_freedom=float(df),
        confidence_interval=ci,
        reject_null_hypothesis=reject,
        interpretation=_interpret(reject, alpha, alternative),
    )


# ---------------------------------------------------------------------------
# Chi – square
# ---------------------------------------------------------------------------

@dataclass
class ChiSquareResult(HypothesisResult):
    """Chi-square contingency result plus expected frequencies matrix."""

    dof: int = 0
    expected: list[list[float]] = field(default_factory=list)
    observed: list[list[float]] = field(default_factory=list)

    def to_dict(self) -> dict:
        base = super().to_dict()
        base["dof"] = int(self.dof)
        base["expected"] = [[float(v) for v in row] for row in self.expected]
        base["observed"] = [[float(v) for v in row] for row in self.observed]
        return base


def chi_square_contingency(
    observed: Sequence[Sequence[int | float]] | np.ndarray,
    alpha: float = 0.05,
) -> ChiSquareResult:
    """Chi-square test of independence for a contingency table.

    Mirrors notebook cell [93685d34] (`stats.chi2_contingency(dataset_array)`).

    Also computes the chi-square statistic manually (cell [48cff499]) and
    verifies it matches ``scipy`` — used as a regression guard.
    """
    table = np.asarray(observed, dtype=float)
    if table.ndim != 2 or table.shape[0] < 2 or table.shape[1] < 2:
        raise ValueError("observed must be a 2-D table with ≥2 rows and ≥2 cols.")
    if (table < 0).any() or np.isnan(table).any() or np.isinf(table).any():
        raise ValueError("observed frequencies must be non-negative finite numbers.")

    chi2_stat, p_value, dof, expected = stats.chi2_contingency(table, correction=False)

    critical_value = float(stats.chi2.ppf(1 - alpha, dof))
    reject = _reject(p_value, alpha)

    # Manual computation from notebook cell [48cff499] + [4b2ebc32] for reference
    manual_chi2 = float(np.sum((table - expected) ** 2 / expected))
    # Tiny tolerance — scipy may use Yates correction if requested but not here.
    assert np.isclose(chi2_stat, manual_chi2, atol=1e-8), (
        "scipy chi2 does not match manual formula — review contingency input."
    )

    return ChiSquareResult(
        method="Pearson chi-square test of independence",
        statistic=float(chi2_stat),
        p_value=float(p_value),
        critical_value=critical_value,
        alpha=alpha,
        degrees_of_freedom=float(dof),
        confidence_interval=(float("nan"), float("nan")),
        reject_null_hypothesis=reject,
        interpretation=(
            _interpret(reject, alpha, "two-sided").replace(
                "two-sided test",
                "independence test — rejection implies a relationship between the two categorical variables",
            )
        ),
        dof=int(dof),
        expected=[[float(v) for v in row] for row in expected.tolist()],
        observed=[[float(v) for v in row] for row in table.tolist()],
    )


__all__ = [
    "Alternative",
    "HypothesisResult",
    "ChiSquareResult",
    "z_test",
    "one_sample_ttest",
    "two_sample_ttest_ind",
    "paired_ttest_rel",
    "chi_square_contingency",
]
