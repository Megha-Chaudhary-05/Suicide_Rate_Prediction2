"""Extended suicide-by-cause dataset builder.

Two sources are merged into one consistent "causes" dataset:

* **Legacy** (``suicides_india.csv``, 2001-2012) — rows with
  ``Type_code == "Causes"`` are collapsed across ``Age_group`` to
  ``(State, Year, Cause, Gender) -> Count``.
* **NCRB** (``suicides_by_causes_2018_2022.csv``) — state x year x cause x
  gender x ``number_of_deaths`` for 2018-2022.

Both sources share the same semantic granularity, so they can be stacked.
Geography is restricted to Indian **states** only (Union Territories and the
raw aggregate ``Total (...)`` rows are dropped — A & N Islands explicitly
removed per project requirement).  Cause labels are normalised onto the NCRB
taxonomy so a cause means the same thing across both periods.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import pandas as pd

from ..config import Settings, get_settings

# Canonical cause taxonomy = NCRB causes (minus the roll-up "Total" rows).
# Old-dataset cause spellings are mapped onto these so trends stay comparable.
CANONICAL_CAUSES = [
    "Bankruptcy Or Indebtedness",
    "Causes Not Known",
    "Death Of Dear Person",
    "Drug Abuse/Alcoholic Addiction",
    "Failure In Examination",
    "Fall In Social Reputation",
    "Family Problems",
    "Ideological Causes/Hero Worshipping",
    "Illegitimate Pregnancy (Other Than Extra Marital Affairs)",
    "Illness (Aids/Std)",
    "Illness (Cancer)",
    "Illness (Insanity/Mental Illness)",
    "Illness (Other Prolonged Illness)",
    "Illness (Paralysis)",
    "Impotency/Infertility",
    "Love Affairs",
    "Marriage Related Issues (Divorce)",
    "Marriage Related Issues (Dowry Related Issues)",
    "Marriage Related Issues (Extra Marital Affairs)",
    "Marriage Related Issues (Non-Settlement Of Marriage)",
    "Marriage Related Issues (Others)",
    "Other Causes",
    "Physical Abuse (Rape, Etc.)",
    "Poverty",
    "Professional/Career Problem",
    "Property Dispute",
    "Suspected/ Illicit Relation (Other Than Extra Marital Affairs)",
    "Unemployment",
]

OLD_CAUSE_MAP = {
    "Bankruptcy or Sudden change in Economic": "Bankruptcy Or Indebtedness",
    "Bankruptcy or Sudden change in Economic Status": "Bankruptcy Or Indebtedness",
    "Cancellation/Non-Settlement of Marriage": "Marriage Related Issues (Non-Settlement Of Marriage)",
    "Cancer": "Illness (Cancer)",
    "Causes Not known": "Causes Not Known",
    "Death of Dear Person": "Death Of Dear Person",
    "Divorce": "Marriage Related Issues (Divorce)",
    "Dowry Dispute": "Marriage Related Issues (Dowry Related Issues)",
    "Drug Abuse/Addiction": "Drug Abuse/Alcoholic Addiction",
    "Failure in Examination": "Failure In Examination",
    "Fall in Social Reputation": "Fall In Social Reputation",
    "Family Problems": "Family Problems",
    "Ideological Causes/Hero Worshipping": "Ideological Causes/Hero Worshipping",
    "Illegitimate Pregnancy": "Illegitimate Pregnancy (Other Than Extra Marital Affairs)",
    "Illness (Aids/STD)": "Illness (Aids/Std)",
    "Insanity/Mental Illness": "Illness (Insanity/Mental Illness)",
    "Love Affairs": "Love Affairs",
    "Not having Children (Barrenness/Impotency": "Impotency/Infertility",
    "Not having Children(Barrenness/Impotency": "Impotency/Infertility",
    "Other Causes (Please Specity)": "Other Causes",
    "Other Prolonged Illness": "Illness (Other Prolonged Illness)",
    "Paralysis": "Illness (Paralysis)",
    "Physical Abuse (Rape/Incest Etc.)": "Physical Abuse (Rape, Etc.)",
    "Poverty": "Poverty",
    "Professional/Career Problem": "Professional/Career Problem",
    "Property Dispute": "Property Dispute",
    "Suspected/Illicit Relation": "Suspected/ Illicit Relation (Other Than Extra Marital Affairs)",
    "Unemployment": "Unemployment",
}

DEFAULT_TARGET = "Count"


@dataclass
class CausesBuildResult:
    """Metadata about a causes-dataset build."""

    dataframe: pd.DataFrame
    source_paths: list[Path]
    legacy_rows: int
    ncrb_rows: int
    legacy_years: tuple[int, int]
    ncrb_years: tuple[int, int]
    states: list[str]
    causes: list[str]


def load_causes_raw(
    settings: Optional[Settings] = None,
) -> pd.DataFrame:
    """Load the NCRB causes CSV and normalise column names to the shared schema."""
    settings = settings or get_settings()
    path = settings.causes_raw_csv_path
    if not path.exists():
        raise FileNotFoundError(
            f"NCRB causes CSV not found at {path}.  Drop the file at "
            f"`{settings.causes_raw_csv_path}` or override `causes_csv_name`."
        )
    df = pd.read_csv(path)
    df = df.rename(
        columns={
            "year": "Year",
            "state_name": "State",
            "cause": "Cause",
            "gender": "Gender",
            "number_of_deaths": DEFAULT_TARGET,
        }
    )
    df = df[["State", "Year", "Cause", "Gender", DEFAULT_TARGET]].copy()
    df = df[~df["Cause"].isin(settings.causes_rollup_types)]
    return df.reset_index(drop=True)


def _legacy_causes_block(
    settings: Settings,
) -> pd.DataFrame:
    """Extract + collapse the legacy (2001-2012) causes rows to shared schema."""
    path = settings.suicides_raw_csv_path
    if not path.exists():
        raise FileNotFoundError(f"Legacy suicides CSV not found at {path}.")
    df = pd.read_csv(path)

    df = df[df["Type_code"] == "Causes"].copy()
    df["State"] = df["State"].replace(settings.legacy_state_renames)
    df["Cause"] = df["Type"].map(OLD_CAUSE_MAP).fillna("Other Causes")
    out = (
        df.groupby(["State", "Year", "Cause", "Gender"], as_index=False)["Total"]
        .sum()
        .rename(columns={"Total": DEFAULT_TARGET})
    )
    return out[["State", "Year", "Cause", "Gender", DEFAULT_TARGET]].copy()


def _ncrb_causes_block(
    settings: Settings,
) -> pd.DataFrame:
    return load_causes_raw(settings=settings)


def _filter_states(
    df: pd.DataFrame,
    settings: Settings,
) -> pd.DataFrame:
    """Keep only Indian states (drops UTs incl. A & N Islands + Total rows)."""
    return df[df["State"].isin(settings.india_states)].reset_index(drop=True)


def _age_collapse_notes() -> list[str]:
    """Transparency notes about the merge (schema differences)."""
    return [
        "Post-2012 NCRB rows have no Age_group - legacy age buckets are "
        "collapsed when merging, so the extended dataset is cause-level only.",
        "NCRB reports a Transgender gender category (mostly 0) absent from "
        "the legacy dataset.",
        "Causes data is unavailable for 2013-2017 (NCRB did not publish that "
        "breakdown in the CSV sources used); that gap is preserved, not imputed.",
    ]


def build_causes_dataset(
    settings: Optional[Settings] = None,
    persist: bool = True,
) -> CausesBuildResult:
    """Build the merged causes dataset and (optionally) write it to disk."""
    settings = settings or get_settings()

    legacy = _filter_states(_legacy_causes_block(settings), settings)
    ncrb = _filter_states(_ncrb_causes_block(settings), settings)

    combined = pd.concat([legacy, ncrb], ignore_index=True)
    combined["Year"] = combined["Year"].astype(int)
    combined[DEFAULT_TARGET] = pd.to_numeric(combined[DEFAULT_TARGET], errors="coerce").fillna(0)
    combined = (
        combined.groupby(["State", "Year", "Cause", "Gender"], as_index=False)[DEFAULT_TARGET]
        .sum()
    )
    combined = combined.sort_values(["Year", "State", "Cause", "Gender"]).reset_index(drop=True)

    legacy_years = (int(legacy["Year"].min()), int(legacy["Year"].max()))
    ncrb_years = (int(ncrb["Year"].min()), int(ncrb["Year"].max()))

    result = CausesBuildResult(
        dataframe=combined,
        source_paths=[settings.suicides_raw_csv_path, settings.causes_raw_csv_path],
        legacy_rows=int(legacy.shape[0]),
        ncrb_rows=int(ncrb.shape[0]),
        legacy_years=legacy_years,
        ncrb_years=ncrb_years,
        states=sorted(combined["State"].unique().tolist()),
        causes=sorted(combined["Cause"].unique().tolist()),
    )

    if persist:
        settings.processed_data_dir.mkdir(parents=True, exist_ok=True)
        combined.to_csv(settings.causes_extended_csv_path, index=False)

    return result


def load_causes_dataset(
    settings: Optional[Settings] = None,
) -> pd.DataFrame:
    """Load the persisted merged causes dataset (builds it if missing)."""
    settings = settings or get_settings()
    if settings.causes_extended_csv_path.exists():
        return pd.read_csv(settings.causes_extended_csv_path)
    return build_causes_dataset(settings=settings, persist=True).dataframe


__all__ = [
    "CausesBuildResult",
    "DEFAULT_TARGET",
    "build_causes_dataset",
    "load_causes_dataset",
    "load_causes_raw",
]
