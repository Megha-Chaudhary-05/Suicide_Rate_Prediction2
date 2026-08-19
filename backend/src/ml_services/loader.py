"""Dataset loaders.

The original notebook loads ``pd.read_csv("D:\\suicide in india.csv")`` which
is a hardcoded absolute path — this module centralises data discovery via
:class:`Settings` and performs basic schema validation.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import pandas as pd

from ..config import Settings, get_settings


REQUIRED_RAW_COLUMNS = (
    "State",
    "Year",
    "Type_code",
    "Type",
    "Gender",
    "Age_group",
    "Total",
)


@dataclass
class LoadResult:
    dataframe: pd.DataFrame
    source_path: Path
    rows: int
    columns: int


def load_raw_csv(
    csv_path: Optional[Path] = None,
    settings: Optional[Settings] = None,
) -> LoadResult:
    """Load the raw suicides CSV and run a schema check.

    Precedence for the input path:
      1. explicit ``csv_path`` argument
      2. ``settings.suicides_raw_csv_path``

    Raises :class:`FileNotFoundError` if no CSV is present, or
    :class:`ValueError` if required columns are missing.
    """
    settings = settings or get_settings()
    path = Path(csv_path) if csv_path else settings.suicides_raw_csv_path

    if not path.exists():
        raise FileNotFoundError(
            f"Suicides CSV not found at {path}.  Place the raw file at "
            f"`{settings.suicides_raw_csv_path}` or override `suicides_csv_name` "
            "in Settings / .env"
        )

    df = pd.read_csv(path)
    missing = [c for c in REQUIRED_RAW_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(
            f"CSV schema invalid — missing required columns: {missing}. "
            f"Found: {list(df.columns)}"
        )

    return LoadResult(
        dataframe=df,
        source_path=path,
        rows=int(df.shape[0]),
        columns=int(df.shape[1]),
    )


__all__ = ["LoadResult", "load_raw_csv", "REQUIRED_RAW_COLUMNS"]
