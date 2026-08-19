"""Chart helpers used by the Statistics Lab UI.

These are deliberately simple: they return JSON-structured data suitable for
Recharts histograms / Q-Q plots so the React frontend never needs to ship
scipy or pandas.
"""

from __future__ import annotations

from typing import Iterable, Sequence

import numpy as np
import scipy.stats as stats

from .dashboard_charts import _bins_counts, _round_list


def chart_distribution(data: Sequence[float], bins: int = 20) -> dict:
    """Return histogram + KDE knots for a sample.

    Replacement for ``sns.distplot(mydata)`` from notebook 1 cell [aeb0bef1].
    """
    arr = np.asarray(list(data), dtype=float)
    if arr.ndim != 1 or arr.size < 2:
        raise ValueError("Need a 1-D array of at least 2 points.")
    centres, counts = _bins_counts(arr, bins=bins)
    # KDE eval on the same centres
    kde = stats.gaussian_kde(arr)
    pdf = _round_list(kde.evaluate(centres))
    return {
        "chart": "histogram_with_kde",
        "bins": _round_list(centres),
        "counts": counts,
        "kde_pdf": pdf,
        "mean": round(float(np.mean(arr)), 6),
        "std": round(float(np.std(arr, ddof=1)), 6),
        "n": int(arr.size),
    }


def chart_qqplot(data: Sequence[float]) -> dict:
    """Return Q-Q plot points for a normal reference line.

    Mirrors ``stats.probplot`` from notebook cell [42].
    """
    arr = np.asarray(list(data), dtype=float)
    arr = arr[~np.isnan(arr)]
    n = arr.size
    if n < 5:
        raise ValueError("QQ plot requires at least 5 non-NaN points.")
    theoretical = stats.norm.ppf((np.arange(1, n + 1) - 0.5) / n)
    sample_sorted = np.sort(arr)
    slope, intercept, *_ = stats.linregress(theoretical, sample_sorted)
    return {
        "chart": "qq_plot",
        "theoretical_quantiles": _round_list(theoretical),
        "sample_quantiles": _round_list(sample_sorted),
        "reference_line": {
            "slope": round(float(slope), 6),
            "intercept": round(float(intercept), 6),
        },
    }


def normality_test(data: Sequence[float]) -> dict:
    """D'Agostino & Pearson normality test — matches notebook cell [e273d0e4]."""
    arr = np.asarray(list(data), dtype=float)
    if arr.size < 8:
        raise ValueError("normaltest requires at least 8 observations.")
    statistic, p_value = stats.normaltest(arr)
    return {
        "method": "D'Agostino & Pearson omnibus normality test",
        "statistic": round(float(statistic), 6),
        "p_value": round(float(p_value), 6),
        "interpretation": (
            "Reject normality" if p_value < 0.05 else "Fail to reject normality"
        ) + " at α=0.05",
    }


__all__ = ["chart_distribution", "chart_qqplot", "normality_test"]
