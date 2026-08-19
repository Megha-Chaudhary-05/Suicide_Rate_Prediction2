"""Plotly figure builders for the extended causes dataset + forecast.

These complement :mod:`backend.src.visualization.plotly_charts` (which only
knows the legacy 2001-2012 dataset) and feed the new causes endpoints.
"""

from __future__ import annotations

import json

import pandas as pd
import plotly.graph_objects as go

from .plotly_charts import PALETTE, _base_layout

ORANGE = "#f97316"
ROSE = "#f43f5e"


def _fig(fig: go.Figure) -> dict:
    return json.loads(fig.to_json())


def fig_causes_trend(
    yearly: pd.DataFrame,
    gap_years: list[int],
    title: str = "Suicides by Cause Dataset - Yearly Trend (2001-2022)",
) -> dict:
    """Line chart of annual total suicides across the extended dataset.

    ``yearly`` has columns ``year`` and ``total``; gap years are shown as a
    dashed connect so the missing 2013-2017 block stays visible.
    """
    years = sorted(yearly["year"].unique())
    totals = dict(zip(yearly["year"], yearly["total"]))

    # Build contiguous display series, marking missing years as None
    full = []
    if years:
        for y in range(min(years), max(years) + 1):
            full.append(totals.get(y))

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=yearly["year"],
            y=yearly["total"],
            mode="lines+markers",
            name="Observed",
            line={"color": ORANGE, "width": 3},
            marker={"size": 8, "color": ROSE},
            fill="tozeroy",
            fillcolor="rgba(249,115,22,0.12)",
            hovertemplate="Year %{x}<br>%{y:,}<extra></extra>",
        )
    )
    if years and gap_years:
        fig.add_trace(
            go.Scatter(
                x=list(range(min(years), max(years) + 1)),
                y=full,
                mode="lines",
                name="No data (gap)",
                line={"color": "rgba(120,120,120,0.55)", "width": 2, "dash": "dot"},
                connectgaps=True,
                hoverinfo="skip",
            )
        )
    fig.update_layout(**_base_layout(title, "Year", "Total suicides"))
    return _fig(fig)


def fig_causes_breakdown(
    shares: list[dict],
    top_n: int = 10,
    year: str = "",
    title: str = "Cause-wise share of reported suicides",
) -> dict:
    """Horizontal bar of the top-N cause shares (percent of the year total)."""
    rows = sorted(shares, key=lambda s: s["share_pct"])
    if top_n:
        rows = rows[-int(top_n):]
    fig = go.Figure(
        go.Bar(
            x=[r["share_pct"] for r in rows],
            y=[r["cause"] for r in rows],
            orientation="h",
            marker=dict(
                color=[r["share_pct"] for r in rows],
                colorscale="Oranges",
                line_width=0,
            ),
            text=[f"{r['share_pct']:.1f}%" for r in rows],
            textposition="outside",
            hovertemplate="%{y}<br>%{x:.2f}% of suicides<extra></extra>",
        )
    )
    suffix = f" - {year}" if year else ""
    base = _base_layout(f"{title}{suffix}", "Share of suicides (%)", "Cause")
    base["xaxis"] = {
        **base.get("xaxis", {}),
        "range": [0, max([r["share_pct"] for r in rows], default=100) * 1.15],
    }
    fig.update_layout(base)
    fig.update_yaxes(type="category")
    return _fig(fig)


def fig_causes_forecast(
    forecast,
    title: str = "Suicides Forecast - Historical Trend + Projection",
) -> dict:
    """Historical annual totals + a single projected point for the target year."""
    hist = forecast.historical
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=[h["year"] for h in hist],
            y=[h["total"] for h in hist],
            mode="lines+markers",
            name="Observed",
            line={"color": ORANGE, "width": 3},
            marker={"size": 8, "color": ROSE},
            hovertemplate="Year %{x}<br>%{y:,}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[forecast.year],
            y=[forecast.predicted_total],
            mode="markers",
            name=f"Forecast {forecast.year}",
            marker={"size": 16, "color": "#7c3aed", "symbol": "diamond",
                    "line": {"color": "white", "width": 2}},
            hovertemplate=(
                f"Year {forecast.year}<br>Predicted: {forecast.predicted_total:,.0f}"
                "<extra></extra>"
            ),
        )
    )
    fig.update_layout(**_base_layout(title, "Year", "Total suicides"))
    return _fig(fig)


__all__ = [
    "fig_causes_breakdown",
    "fig_causes_forecast",
    "fig_causes_trend",
]
