"""Dashboard / data-explorer chart builders.

All functions return plain JSON-serialisable dicts — NO matplotlib rendering.
The React frontend (Recharts) consumes these structures directly.

Each function mirrors the intent of the corresponding plot in
[suicides in India (1).ipynb](file:///C:/Users/megha/OneDrive/Documents/notebooks/suicides%20in%20India%20(1).ipynb)
cells [24]-[44]:

===================  =========================================================
Notebook cell(s)     Chart builder in this module
===================  =========================================================
[25] histograms      chart_histogram_numeric
[26],[44] heatmap    chart_correlation_matrix
[27] age/gender bar  chart_suicides_by_age_gender
[29],[30] state bar  chart_suicides_by_state
[31] gender×age      chart_suicides_by_gender_age_group
[32] year-trend-bar  chart_suicides_year_trend
[33] age-group bar   chart_suicides_by_age_group
[34] year line       chart_suicides_year_line
[37],[40] type bars  chart_suicides_by_type_code, chart_suicides_by_type
[42] diagnostic      chart_diagnostic
(n/a)                chart_feature_importance
===================  =========================================================
"""

from __future__ import annotations

from typing import Iterable, Optional

import numpy as np
import pandas as pd
import scipy.stats as stats


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def _bins_counts(values: Iterable[float], bins: int = 20) -> tuple[list[float], list[int]]:
    arr = np.asarray(list(values), dtype=float)
    counts, edges = np.histogram(arr[~np.isnan(arr)], bins=bins)
    centres = [float((edges[i] + edges[i + 1]) / 2) for i in range(len(counts))]
    return centres, [int(c) for c in counts.tolist()]


def _round_list(xs: Iterable[float], ndigits: int = 6) -> list[float]:
    return [round(float(x), ndigits) for x in xs]


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------

def chart_histogram_numeric(df: pd.DataFrame, column: str, bins: int = 20) -> dict:
    """Notebook cells [25] — numeric column histogram."""
    if column not in df.columns:
        raise KeyError(f"Unknown column '{column}' — available: {list(df.columns)}")
    centres, counts = _bins_counts(df[column].dropna(), bins=bins)
    return {
        "chart": "histogram",
        "column": column,
        "x_label": column,
        "y_label": "Frequency",
        "n": int(df[column].notna().sum()),
        "bins": _round_list(centres),
        "counts": counts,
    }


def chart_correlation_matrix(df: pd.DataFrame) -> dict:
    """Notebook cells [26] / [44] — correlation heatmap (numeric cols only)."""
    numeric = df.select_dtypes(include="number")
    corr = numeric.corr().round(4)
    return {
        "chart": "heatmap",
        "columns": list(corr.columns),
        "matrix": [[float(v) for v in row] for row in corr.values.tolist()],
    }


def chart_suicides_by_age_gender(
    df: pd.DataFrame,
    target_col: str = "Suicide_counts",
) -> dict:
    """Notebook cell [27] — Age_group × Gender stacked bar."""
    grouped = (
        df.groupby(["Age_group", "Gender"], observed=False)[target_col]
        .sum()
        .reset_index()
    )
    ages = sorted(grouped["Age_group"].unique().tolist())
    rows = []
    for a in ages:
        g = grouped[grouped["Age_group"] == a]
        males = int(g.loc[g["Gender"] == "Male", target_col].sum())
        females = int(g.loc[g["Gender"] == "Female", target_col].sum())
        rows.append({"age_group": a, "male": males, "female": females, "total": males + females})
    return {"chart": "stacked_bar", "x": "age_group", "series": ["male", "female"], "data": rows}


def chart_suicides_by_state(
    df: pd.DataFrame,
    target_col: str = "Suicide_counts",
    top_n: Optional[int] = None,
) -> dict:
    """Notebook cells [29],[30] — total suicides per state (horizontal bar data)."""
    totals = (
        df.groupby("State", observed=False)[target_col].sum().sort_values(ascending=False)
    )
    if top_n:
        totals = totals.head(int(top_n))
    data = [{"state": s, "total": int(v)} for s, v in totals.items()]
    return {"chart": "barh", "x": "total", "y": "state", "data": data}


def chart_suicides_by_gender_age_group(
    df: pd.DataFrame,
    target_col: str = "Suicide_counts",
) -> dict:
    """Notebook cell [31] — grouped bar: Gender × Age_group."""
    grouped = (
        df.groupby(["Gender", "Age_group"], observed=False)[target_col]
        .sum()
        .reset_index()
    )
    pivot = grouped.pivot(index="Age_group", columns="Gender", values=target_col).fillna(0)
    data = [
        {
            "age_group": idx,
            **{g: int(pivot.loc[idx, g]) for g in pivot.columns},
        }
        for idx in pivot.index
    ]
    return {
        "chart": "grouped_bar",
        "x": "age_group",
        "series": [str(c) for c in pivot.columns],
        "data": data,
    }


def chart_suicides_year_trend(
    df: pd.DataFrame,
    target_col: str = "Suicide_counts",
) -> dict:
    """Notebook cell [32] — year totals as bar chart data."""
    yearly = df.groupby("Year", observed=False)[target_col].sum().sort_index()
    data = [{"year": int(y), "total": int(v)} for y, v in yearly.items()]
    return {"chart": "bar", "x": "year", "y": "total", "data": data}


def chart_suicides_by_age_group(
    df: pd.DataFrame,
    target_col: str = "Suicide_counts",
) -> dict:
    """Notebook cell [33]."""
    totals = df.groupby("Age_group", observed=False)[target_col].sum()
    data = [{"age_group": str(a), "total": int(v)} for a, v in totals.items()]
    return {"chart": "bar", "x": "age_group", "y": "total", "data": data}


def chart_suicides_year_line(
    df: pd.DataFrame,
    target_col: str = "Suicide_counts",
) -> dict:
    """Notebook cell [34] — yearly line chart data."""
    yearly = df.groupby("Year", observed=False)[target_col].sum().sort_index()
    return {
        "chart": "line",
        "x": "year",
        "y": "total",
        "data": [{"year": int(y), "total": int(v)} for y, v in yearly.items()],
    }


def chart_suicides_by_type_code(
    df: pd.DataFrame,
    target_col: str = "Suicide_counts",
) -> dict:
    """Notebook cell [37]."""
    totals = df.groupby("Type_code", observed=False)[target_col].sum().sort_values(ascending=False)
    data = [{"type_code": str(k), "total": int(v)} for k, v in totals.items()]
    return {"chart": "barh", "x": "total", "y": "type_code", "data": data}


def chart_suicides_by_type(
    df: pd.DataFrame,
    target_col: str = "Suicide_counts",
    top_n: int = 40,
) -> dict:
    """Notebook cell [40] — long Type list, truncated at ``top_n``."""
    totals = df.groupby("Type", observed=False)[target_col].sum().sort_values(ascending=False).head(top_n)
    data = [{"type": str(k), "total": int(v)} for k, v in totals.items()]
    return {"chart": "barh", "x": "total", "y": "type", "data": data}


def chart_diagnostic(df: pd.DataFrame, column: str) -> dict:
    """Notebook cell [42] — returns histogram bins + Q-Q plot points + boxplot stats."""
    if column not in df.columns:
        raise KeyError(column)
    raw = pd.to_numeric(df[column], errors="coerce").dropna()
    arr = raw.values

    # Histogram
    centres, counts = _bins_counts(arr, bins=25)

    # Q-Q plot — sample quantiles vs theoretical (normal)
    n = arr.size
    theoretical = _round_list(
        stats.norm.ppf((np.arange(1, n + 1) - 0.5) / n)
    )
    sample_sorted = _round_list(np.sort(arr))

    # Box plot stats
    q1 = float(np.percentile(arr, 25))
    q2 = float(np.percentile(arr, 50))
    q3 = float(np.percentile(arr, 75))
    iqr = q3 - q1
    lo = float(np.min(arr[(arr >= q1 - 1.5 * iqr)]))
    hi = float(np.max(arr[(arr <= q3 + 1.5 * iqr)]))
    outliers = [
        float(x) for x in arr if x < q1 - 1.5 * iqr or x > q3 + 1.5 * iqr
    ]

    return {
        "chart": "diagnostic",
        "column": column,
        "histogram": {"bins": centres, "counts": counts},
        "qq_plot": {"theoretical_quantiles": theoretical, "sample_quantiles": sample_sorted},
        "box_plot": {
            "min": lo,
            "q1": q1,
            "median": q2,
            "q3": q3,
            "max": hi,
            "mean": float(np.mean(arr)),
            "outliers": _round_list(outliers),
        },
    }


def chart_feature_importance(importance_series: pd.Series | dict) -> dict:
    """Feature importance bar chart — complements model evaluation (not in original notebook)."""
    if isinstance(importance_series, pd.Series):
        items = list(importance_series.sort_values(ascending=False).items())
    else:
        items = sorted(importance_series.items(), key=lambda kv: kv[1], reverse=True)
    data = [{"feature": str(f), "importance": round(float(v), 6)} for f, v in items]
    return {"chart": "barh", "x": "importance", "y": "feature", "data": data}


__all__ = [
    "chart_correlation_matrix",
    "chart_diagnostic",
    "chart_feature_importance",
    "chart_histogram_numeric",
    "chart_suicides_by_age_gender",
    "chart_suicides_by_age_group",
    "chart_suicides_by_gender_age_group",
    "chart_suicides_by_state",
    "chart_suicides_by_type",
    "chart_suicides_by_type_code",
    "chart_suicides_year_line",
    "chart_suicides_year_trend",
]
