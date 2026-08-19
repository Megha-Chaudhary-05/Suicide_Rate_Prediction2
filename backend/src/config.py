from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Global application settings.

    Sources (highest priority first):
      1. Keyword args / env vars at runtime
      2. backend/.env file
      3. Field defaults below
    """

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ---- Paths ----
    base_dir: Path = BASE_DIR
    data_dir: Path = BASE_DIR / "data"
    raw_data_dir: Path = BASE_DIR / "data" / "raw"
    processed_data_dir: Path = BASE_DIR / "data" / "processed"
    artifacts_dir: Path = BASE_DIR / "artifacts"

    # Expected raw CSV filename.  Drop file here or override via env.
    suicides_csv_name: str = "suicides_india.csv"

    # ---- Extended causes dataset (NCRB "Suicides by Causes" 2018-2022) ----
    # The original Kaggle set stops in 2012; NCRB stopped publishing that exact
    # 7-column format afterwards, so post-2012 causes data is appended through
    # this separate CSV (state x year x cause x gender x deaths).
    causes_csv_name: str = "suicides_by_causes_2018_2022.csv"
    causes_target_column: str = "Count"
    causes_categorical_columns: tuple[str, ...] = ("State", "Cause", "Gender")
    causes_input_feature_columns: tuple[str, ...] = ("State", "Year", "Cause", "Gender")
    # Roll-up rows in the NCRB CSV that would double-count sub-causes
    causes_rollup_types: tuple[str, ...] = ("Illness (Total)", "Marriage Related Issues (Total)")
    # Trend order for the year-level forecast (1 = linear, 2 = quadratic)
    causes_forecast_order: int = 2

    # ---- Geography scope ----
    # "Work only on India states": keep actual states, drop UTs + aggregate rows.
    # A & N Islands is explicitly removed per project requirement.
    india_states: tuple[str, ...] = (
        "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
        "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jammu And Kashmir",
        "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra",
        "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab",
        "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
        "Uttar Pradesh", "Uttarakhand", "West Bengal",
    )
    # Legacy (2001-2012) dataset uses these spellings for non-state entities
    legacy_territory_names: tuple[str, ...] = (
        "A & N Islands", "Chandigarh", "D & N Haveli", "Daman & Diu",
        "Delhi (Ut)", "Lakshadweep", "Puducherry",
        "Total (All India)", "Total (States)", "Total (Uts)",
    )
    # NCRB (2018-2022) dataset spellings for the same non-state entities
    ncrb_territory_names: tuple[str, ...] = (
        "Andaman And Nicobar Islands", "Chandigarh", "Delhi", "Ladakh",
        "Lakshadweep", "Puducherry",
        "The Dadra And Nagar Haveli And Daman And Diu",
    )
    # State spelling normalisation between the two sources
    legacy_state_renames: dict[str, str] = {"Jammu & Kashmir": "Jammu And Kashmir"}

    # ---- Model hyperparameters (mirror notebook cell [64]) ----
    rf_n_estimators: int = Field(500, ge=10)
    rf_max_depth: int = Field(50, ge=2)
    rf_min_samples_split: int = Field(50, ge=2)
    rf_min_samples_leaf: int = Field(10, ge=1)
    rf_random_state: int = 0

    # ---- Train / test split (mirror notebook cell [58]) ----
    test_size: float = Field(0.2, ge=0.05, le=0.5)
    split_random_state: int = 0

    # ---- Preprocessing (mirror notebook cell [51]) ----
    iqr_lower_quantile: float = 0.10
    iqr_upper_quantile: float = 0.90
    iqr_k: float = 1.5
    dropped_type_codes: tuple[str, ...] = ("Professional_Profile", "Means_adopted")
    dropped_age_groups: tuple[str, ...] = ("0-100+",)
    target_column: str = "Suicide_counts"
    # Drop this feature per notebook cell [56]
    features_to_drop: tuple[str, ...] = ("Type",)

    # ---- Categorical columns expected in raw CSV ----
    categorical_columns: tuple[str, ...] = (
        "State",
        "Year",
        "Type_code",
        "Type",
        "Gender",
        "Age_group",
    )
    input_feature_columns: tuple[str, ...] = (
        "State",
        "Year",
        "Type_code",
        "Gender",
        "Age_group",
    )

    # ---- Server ----
    app_name: str = "Suicide Stats & Prediction API"
    app_version: str = "0.1.0"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "info"

    @property
    def suicides_raw_csv_path(self) -> Path:
        return self.raw_data_dir / self.suicides_csv_name

    @property
    def causes_raw_csv_path(self) -> Path:
        return self.raw_data_dir / self.causes_csv_name

    @property
    def causes_extended_csv_path(self) -> Path:
        return self.processed_data_dir / "causes_extended.csv"

    @property
    def preprocessor_artifact_path(self) -> Path:
        return self.artifacts_dir / "preprocessor.joblib"

    @property
    def model_artifact_path(self) -> Path:
        return self.artifacts_dir / "rf_suicide_model.joblib"

    @property
    def causes_preprocessor_artifact_path(self) -> Path:
        return self.artifacts_dir / "causes_preprocessor.joblib"

    @property
    def causes_model_artifact_path(self) -> Path:
        return self.artifacts_dir / "rf_causes_model.joblib"

    @property
    def processed_parquet_path(self) -> Path:
        return self.processed_data_dir / "suicides_processed.parquet"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached singleton settings — import this, NOT Settings(), in hot paths."""
    return Settings()
