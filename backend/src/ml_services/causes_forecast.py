"""Cause-level forecasting for the extended suicides dataset.

Answers the project question: *"how likely is suicide in a given year and from
which causes"*.

* The **yearly total** is extrapolated from the observed annual totals using a
  polynomial least-squares trend (order from ``Settings.causes_forecast_order``).
* Each **cause's expected count** is extrapolated with its own linear trend and
  then normalised to a percentage share of the predicted total — that share is
  the "how possible is suicide from cause X" figure.

Transparency: 2013-2017 has no causes data in either source, so the trend is
fit over 2001-2012 + 2018-2022 and the gap is reported, never imputed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

import numpy as np
import pandas as pd

from ..config import Settings, get_settings
from .causes_data import DEFAULT_TARGET, load_causes_dataset


@dataclass
class CauseForecast:
    """Full forecast payload for one target year."""

    year: int
    last_observed_year: int
    predicted_total: float
    growth_pct: Optional[float]
    historical: list[dict[str, Any]]
    cause_shares: list[dict[str, Any]]
    top_causes: list[dict[str, Any]]
    gap_years: list[int]
    method: str
    notes: list[str]


def annual_totals(
    df: Optional[pd.DataFrame] = None,
    settings: Optional[Settings] = None,
) -> pd.DataFrame:
    """Yearly total suicides across all states/causes/genders."""
    if df is None:
        df = load_causes_dataset(settings=settings)
    totals = (
        df.groupby("Year", as_index=False)[DEFAULT_TARGET]
        .sum()
        .sort_values("Year")
        .reset_index(drop=True)
    )
    totals = totals.rename(columns={DEFAULT_TARGET: "total"})
    totals["year"] = totals["Year"].astype(int)
    return totals[["year", "total"]]


def cause_by_year_totals(
    df: Optional[pd.DataFrame] = None,
    settings: Optional[Settings] = None,
) -> pd.DataFrame:
    """Per-cause yearly totals: rows = (Year, Cause, total)."""
    if df is None:
        df = load_causes_dataset(settings=settings)
    out = (
        df.groupby(["Year", "Cause"], as_index=False)[DEFAULT_TARGET]
        .sum()
        .rename(columns={"Year": "year", DEFAULT_TARGET: "total"})
    )
    out["year"] = out["year"].astype(int)
    return out.reset_index(drop=True)


def _gap_years(
    totals: pd.DataFrame,
    settings: Settings,
) -> list[int]:
    observed = set(int(y) for y in totals["year"].unique())
    if not observed:
        return []
    start, end = min(observed), max(observed)
    return [y for y in range(start, end + 1) if y not in observed]


def _poly_predict(
    xs: np.ndarray,
    ys: np.ndarray,
    x_target: float,
    deg: int,
) -> float:
    if len(xs) <= deg:
        deg = max(1, len(xs) - 1)
    coeffs = np.polyfit(xs, ys, deg)
    return float(np.polyval(coeffs, x_target))


def _trend_r2(xs: np.ndarray, ys: np.ndarray, deg: int) -> float:
    if len(xs) <= deg or np.all(ys == ys[0]):
        return 1.0
    fit = np.polyval(np.polyfit(xs, ys, deg), xs)
    ss_res = float(np.sum((ys - fit) ** 2))
    ss_tot = float(np.sum((ys - np.mean(ys)) ** 2))
    if ss_tot == 0:
        return 1.0
    return 1.0 - ss_res / ss_tot


def forecast_year(
    year: Optional[int] = None,
    settings: Optional[Settings] = None,
) -> CauseForecast:
    """Forecast total suicides + cause percentage shares for ``year``.

    ``year`` defaults to the first year after the most recent observation.
    """
    settings = settings or get_settings()
    df = load_causes_dataset(settings=settings)
    totals = annual_totals(df)
    cause_totals = cause_by_year_totals(df)

    last_year = int(totals["year"].max())
    target = int(year) if year is not None else last_year + 1
    if target <= last_year:
        notes = [f"'{target}' is already in the observed range."]
        obs = totals[totals["year"] == target]
        observed_total = float(obs["total"].iloc[0]) if not obs.empty else None
    else:
        notes = []

    xs = totals["year"].to_numpy(dtype=float)
    ys = totals["total"].to_numpy(dtype=float)
    predicted_total = _poly_predict(xs, ys, float(target), settings.causes_forecast_order)

    # Per-cause linear trends (degree 1 keeps small causes stable; clamped ≥ 0)
    cause_preds: list[dict[str, Any]] = []
    for cause, grp in cause_totals.groupby("Cause"):
        g = grp.sort_values("year")
        pred = _poly_predict(
            g["year"].to_numpy(dtype=float),
            g["total"].to_numpy(dtype=float),
            float(target),
            deg=1,
        )
        cause_preds.append(
            {
                "cause": str(cause),
                "count": max(0.0, float(pred)),
                "r2": round(
                    _trend_r2(
                        g["year"].to_numpy(dtype=float),
                        g["total"].to_numpy(dtype=float),
                        1,
                    ),
                    3,
                ),
            }
        )

    total_pred = sum(c["count"] for c in cause_preds) or 1.0
    for c in cause_preds:
        c["share_pct"] = round(100.0 * c["count"] / total_pred, 2)

    ranked = sorted(cause_preds, key=lambda c: (-c["share_pct"], c["cause"]))
    for i, c in enumerate(ranked, start=1):
        c["rank"] = i

    # Growth vs the most recent observed year
    growth_pct = None
    if predicted_total is not None and last_year in set(totals["year"]):
        last_total = float(totals.loc[totals["year"] == last_year, "total"].iloc[0])
        if last_total:
            growth_pct = round(100.0 * (predicted_total - last_total) / last_total, 2)

    gap_years = _gap_years(totals, settings)
    notes.extend(
        [
            f"Total predicted from a degree-{settings.causes_forecast_order} "
            "least-squares trend over the observed annual totals.",
            "Per-cause shares come from per-cause linear trends, normalised to "
            "100%; treat them as expected share of reported suicides.",
        ]
    )
    if gap_years:
        notes.append(
            f"No causes data for {gap_years[0]}-{gap_years[-1]} (NCRB did not "
            "publish this breakdown in the CSV sources) - the trend bridges "
            "the gap rather than imputing it."
        )

    method = (
        f"polynomial deg={settings.causes_forecast_order} on annual totals + "
        "per-cause linear trends"
    )

    return CauseForecast(
        year=target,
        last_observed_year=last_year,
        predicted_total=round(predicted_total, 2),
        growth_pct=growth_pct,
        historical=totals.to_dict(orient="records"),
        cause_shares=ranked,
        top_causes=ranked[:5],
        gap_years=gap_years,
        method=method,
        notes=notes,
    )


__all__ = [
    "CauseForecast",
    "annual_totals",
    "cause_by_year_totals",
    "forecast_year",
]
