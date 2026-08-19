"""Plotly-native figure builders.

Every notebook visualization in [suicides in India (1).ipynb] cells [22]-[58]
is reproduced here as an interactive Plotly figure.  Each function returns a
JSON-serialisable Plotly figure dict (``json.loads(fig.to_json())``) that the
React frontend renders directly with ``react-plotly.js`` — no static images.

Notebook cell mapping
=====================
cell [22]  numeric histograms          -> fig_histogram
cell [23]  correlation heatmap         -> fig_correlation_heatmap
cell [24]  Age_group x Gender bar      -> fig_age_gender_bar
cell [27]  state totals barh           -> fig_state_totals
cell [28]  Gender x Age_group bar      -> fig_gender_age_bar
cell [29]  Year x counts bar           -> fig_year_bar
cell [30]  Age_group x counts bar      -> fig_age_group_bar
cell [31]  Year line                   -> fig_year_line
cell [33]  Type_code barh              -> fig_type_code_bar
cell [36]  Type barh                   -> fig_type_bar
cell [39]  diagnostic (hist/QQ/box)    -> fig_diagnostic
(extra)    feature importance          -> fig_feature_importance
"""

from __future__ import annotations

import json
from typing import Iterable, Optional

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import scipy.stats as stats
from plotly.subplots import make_subplots

from ..ml_services.preprocessing import PreprocessorArtifacts

# Warm "Oranges" cmap inspired palette — consistent with the notebook theme
PALETTE = ["#f97316", "#fb923c", "#fbbf24", "#f43f5e", "#fb7185", "#f59e0b",
           "#fdba74", "#fed7aa", "#ea580c", "#fda4af"]
GENDER_COLORS = {"Male": "#f97316", "Female": "#f43f5e"}


def _fig(go_fig: go.Figure) -> dict:
    """Serialise a plotly figure to plain JSON (safe for FastAPI)."""
    return json.loads(go_fig.to_json())


def _base_layout(title: str, x_title: Optional[str] = None,
                 y_title: Optional[str] = None) -> dict:
    layout: dict = {
        "title": {"text": title, "x": 0.01, "xanchor": "left"},
        "font": {"family": "Inter, system-ui, sans-serif", "size": 13},
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "margin": {"l": 64, "r": 24, "t": 56, "b": 48},
        "showlegend": True,
        "legend": {"orientation": "h", "yanchor": "bottom", "y": 1.02,
                   "xanchor": "right", "x": 1},
        "colorway": PALETTE,
        "hovermode": "x unified",
    }
    if x_title:
        layout["xaxis"] = {"title": {"text": x_title}, "gridcolor": "rgba(128,128,128,0.15)"}
    if y_title:
        layout["yaxis"] = {"title": {"text": y_title}, "gridcolor": "rgba(128,128,128,0.15)"}
    return layout


def fig_histogram(df: pd.DataFrame, column: str, bins: int = 40) -> dict:
    """Notebook cell [22] — distribution of a numeric column."""
    if column not in df.columns:
        raise KeyError(f"Unknown column '{column}' — available: {list(df.columns)}")
    fig = px.histogram(
        df, x=column, nbins=bins, color_discrete_sequence=["#f97316"],
        labels={column: column},
    )
    fig.update_layout(**_base_layout(f"Distribution of {column}", column, "Frequency"))
    fig.update_traces(marker_line_width=0.4, marker_line_color="rgba(0,0,0,0.15)",
                      opacity=0.92)
    return _fig(fig)


def fig_correlation_heatmap(df: pd.DataFrame) -> dict:
    """Notebook cell [23] — correlation matrix (numeric columns)."""
    numeric = df.select_dtypes(include="number")
    corr = numeric.corr().round(4)
    fig = go.Figure(
        go.Heatmap(
            z=corr.values.tolist(),
            x=[str(c) for c in corr.columns],
            y=[str(c) for c in corr.columns],
            colorscale="Oranges",
            zmin=-1, zmax=1,
            hovertemplate="%{x} x %{y}<br>ρ = %{z:.3f}<extra></extra>",
            colorbar={"title": "ρ"},
        )
    )
    fig.update_layout(**_base_layout("Correlation Heatmap (numeric columns)"))
    fig.update_xaxes(side="bottom")
    return _fig(fig)


def fig_correlation_heatmap_encoded(
    encoded: pd.DataFrame,
    artifacts: PreprocessorArtifacts,
) -> dict:
    """Notebook cell [40] — correlation over the fully label-encoded dataset."""
    corr = encoded.select_dtypes(include="number").corr().round(4)
    fig = go.Figure(
        go.Heatmap(
            z=corr.values.tolist(),
            x=[str(c) for c in corr.columns],
            y=[str(c) for c in corr.columns],
            colorscale="Oranges",
            zmin=-1, zmax=1,
            hovertemplate="%{x} x %{y}<br>ρ = %{z:.3f}<extra></extra>",
            colorbar={"title": "ρ"},
        )
    )
    fig.update_layout(**_base_layout("Correlation Heatmap (label-encoded features)"))
    return _fig(fig)


def fig_age_gender_bar(df: pd.DataFrame, target: str = "Suicide_counts") -> dict:
    """Notebook cell [24] — suicide count per Age_group split by Gender."""
    grouped = (
        df.groupby(["Age_group", "Gender"], as_index=False)[target].sum()
    )
    ages = sorted(grouped["Age_group"].unique().tolist())
    fig = go.Figure()
    for gender in ["Male", "Female"]:
        sub = grouped[grouped["Gender"] == gender]
        fig.add_trace(go.Bar(
            name=gender,
            x=sub["Age_group"],
            y=sub[target],
            marker_color=GENDER_COLORS[gender],
            hovertemplate=f"{gender} · %{{x}}<br>count: %{{y:,}}<extra></extra>",
        ))
    fig.update_layout(**_base_layout("Suicides by Age Group & Gender",
                                    "Age group", "Total suicides"),
                     barmode="group")
    return _fig(fig)


def fig_state_totals(df: pd.DataFrame, top_n: Optional[int] = None,
                     target: str = "Suicide_counts") -> dict:
    """Notebook cell [27] — total suicides per State (horizontal bars)."""
    totals = df.groupby("State", as_index=False)[target].sum()
    totals = totals.sort_values(target, ascending=True)
    if top_n:
        totals = totals.tail(int(top_n))
    fig = go.Figure(go.Bar(
        x=totals[target],
        y=totals["State"],
        orientation="h",
        marker_color="#f97316",
        marker_line_width=0,
        hovertemplate="%{y}<br>%{x:,}<extra></extra>",
    ))
    fig.update_layout(**_base_layout("Suicides by State (2001–2012)", target.title(),
                                    "State"))
    fig.update_yaxes(type="category")
    return _fig(fig)


def fig_gender_age_bar(df: pd.DataFrame, target: str = "Suicide_counts") -> dict:
    """Notebook cell [28] — Gender on x axis grouped by Age_group."""
    grouped = df.groupby(["Gender", "Age_group"], as_index=False)[target].sum()
    ages = ["0-14", "15-29", "30-44", "45-59", "60+"]
    present = [a for a in ages if a in grouped["Age_group"].unique()]
    fig = go.Figure()
    for i, age in enumerate(present):
        sub = grouped[grouped["Age_group"] == age]
        fig.add_trace(go.Bar(
            name=age,
            x=sub["Gender"],
            y=sub[target],
            marker_color=PALETTE[i % len(PALETTE)],
            hovertemplate="%{x} · " + age + "<br>count: %{y:,}<extra></extra>",
        ))
    fig.update_layout(**_base_layout("Suicides by Gender grouped by Age Group",
                                    "Gender", "Total suicides"),
                     barmode="group")
    return _fig(fig)


def fig_year_bar(df: pd.DataFrame, target: str = "Suicide_counts") -> dict:
    """Notebook cell [29] — total suicides per year (bar)."""
    yearly = df.groupby("Year", as_index=False)[target].sum().sort_values("Year")
    fig = go.Figure(go.Bar(
        x=yearly["Year"].astype(str),
        y=yearly[target],
        marker_color="#fb923c",
        marker_line_width=0,
        hovertemplate="Year %{x}<br>%{y:,}<extra></extra>",
    ))
    fig.update_layout(**_base_layout("Suicides per Year", "Year", "Total suicides"))
    fig.update_traces(texttemplate="%{y:,.0f}", textposition="outside",
                      textfont_color="rgba(120,120,120,0.85)")
    return _fig(fig)


def fig_year_line(df: pd.DataFrame, target: str = "Suicide_counts") -> dict:
    """Notebook cell [31] — year-wise suicide trend (line)."""
    yearly = df.groupby("Year", as_index=False)[target].sum().sort_values("Year")
    fig = go.Figure(go.Scatter(
        x=yearly["Year"],
        y=yearly[target],
        mode="lines+markers",
        line={"color": "#f97316", "width": 3},
        marker={"size": 8, "color": "#f43f5e"},
        fill="tozeroy",
        fillcolor="rgba(249,115,22,0.12)",
        hovertemplate="Year %{x}<br>%{y:,}<extra></extra>",
    ))
    fig.update_layout(**_base_layout("Suicides Trend (2001–2012)", "Year",
                                    "Total suicides"))
    return _fig(fig)


def fig_age_group_bar(df: pd.DataFrame, target: str = "Suicide_counts") -> dict:
    """Notebook cell [30] — total suicides per Age_group."""
    totals = df.groupby("Age_group", as_index=False)[target].sum()
    fig = go.Figure(go.Bar(
        x=totals["Age_group"],
        y=totals[target],
        marker_color="#fbbf24",
        marker_line_width=0,
        hovertemplate="%{x}<br>%{y:,}<extra></extra>",
    ))
    fig.update_layout(**_base_layout("Suicides by Age Group", "Age group",
                                    "Total suicides"))
    return _fig(fig)


def fig_type_code_bar(df: pd.DataFrame, target: str = "Suicide_counts") -> dict:
    """Notebook cell [33] — suicides per Type_code (horizontal bar)."""
    totals = df.groupby("Type_code", as_index=False)[target].sum()
    totals = totals.sort_values(target)
    fig = go.Figure(go.Bar(
        x=totals[target],
        y=totals["Type_code"],
        orientation="h",
        marker_color="#f59e0b",
        marker_line_width=0,
        hovertemplate="%{y}<br>%{x:,}<extra></extra>",
    ))
    fig.update_layout(**_base_layout("Suicides by Category (Type_code)",
                                    target.title(), "Type_code"))
    return _fig(fig)


def fig_type_bar(df: pd.DataFrame, top_n: int = 20,
                 target: str = "Suicide_counts") -> dict:
    """Notebook cell [36] — top-N suicide causes (horizontal bar)."""
    totals = df.groupby("Type", as_index=False)[target].sum()
    totals = totals.sort_values(target).tail(int(top_n))
    fig = go.Figure(go.Bar(
        x=totals[target],
        y=totals["Type"],
        orientation="h",
        marker=dict(
            color=totals[target],
            colorscale="Oranges",
            line_width=0,
        ),
        hovertemplate="%{y}<br>%{x:,}<extra></extra>",
    ))
    fig.update_layout(**_base_layout(f"Top {top_n} Suicide Causes (Type)",
                                    target.title(), "Cause (Type)"))
    return _fig(fig)


def fig_diagnostic(df: pd.DataFrame, column: str, bins: int = 40) -> dict:
    """Notebook cell [39] — histogram, Q-Q plot and box plot side-by-side."""
    if column not in df.columns:
        raise KeyError(f"Unknown column '{column}'")
    raw = pd.to_numeric(df[column], errors="coerce").dropna()
    arr = raw.values.astype(float)

    fig = make_subplots(
        rows=1, cols=3,
        subplot_titles=(f"Histogram of {column}", "Q-Q Plot vs Normal",
                        f"Box Plot of {column}"),
        column_widths=[0.42, 0.34, 0.24],
    )
    # Histogram
    fig.add_trace(go.Histogram(
        x=arr, nbinsx=bins, name="Histogram", marker_color="#f97316",
        marker_line_width=0.3, marker_line_color="rgba(0,0,0,0.2)",
    ), row=1, col=1)
    # Q-Q plot
    n = arr.size
    theoretical = np.sort(stats.norm.ppf((np.arange(1, n + 1) - 0.5) / n))
    sample_sorted = np.sort(arr)
    slope, intercept = np.polyfit(theoretical, sample_sorted, 1)
    line_x = np.array([theoretical.min(), theoretical.max()])
    line_y = intercept + slope * line_x
    fig.add_trace(go.Scatter(
        x=theoretical, y=sample_sorted, mode="markers", name="Sample quantiles",
        marker={"color": "#f43f5e", "size": 3},
    ), row=1, col=2)
    fig.add_trace(go.Scatter(
        x=line_x, y=line_y, mode="lines", name="y = x reference",
        line={"color": "#f97316", "dash": "dash", "width": 2},
    ), row=1, col=2)
    # Box plot
    fig.add_trace(go.Box(y=arr, name=column, marker_color="#fb923c",
                         boxmean=True), row=1, col=3)

    fig.update_layout(**_base_layout(f"Diagnostic Plot — {column}"))
    fig.update_xaxes(title_text="Theoretical quantiles", row=1, col=2)
    fig.update_yaxes(title_text="Sample quantiles", row=1, col=2)
    fig.update_xaxes(showticklabels=False, row=1, col=1)
    fig.update_layout(showlegend=False)
    return _fig(fig)


def fig_feature_importance(importance: pd.Series | dict) -> dict:
    """Feature importance horizontal bar chart."""
    if isinstance(importance, pd.Series):
        items = list(importance.sort_values().items())
    else:
        items = sorted(importance.items(), key=lambda kv: kv[1])
    features = [str(f) for f, _ in items]
    values = [float(v) for _, v in items]
    fig = go.Figure(go.Bar(
        x=values, y=features, orientation="h",
        marker_color="#f97316", marker_line_width=0,
        hovertemplate="%{y}<br>importance: %{x:.4f}<extra></extra>",
    ))
    fig.update_layout(**_base_layout("Random Forest Feature Importance",
                                    "Importance", "Feature"))
    return _fig(fig)


__all__ = [
    "fig_age_gender_bar",
    "fig_age_group_bar",
    "fig_correlation_heatmap",
    "fig_correlation_heatmap_encoded",
    "fig_diagnostic",
    "fig_feature_importance",
    "fig_gender_age_bar",
    "fig_histogram",
    "fig_state_totals",
    "fig_type_bar",
    "fig_type_code_bar",
    "fig_year_bar",
    "fig_year_line",
]
