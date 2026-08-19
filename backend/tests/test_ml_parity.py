"""Parity tests locking the pipeline to the original notebook's golden values.

Run from repo root:  .venv\\Scripts\\python -m pytest backend/tests -q
"""

import joblib
import pytest

from backend.src.config import get_settings
from backend.src.ml_services import (
    clean_dataframe,
    load_raw_csv,
    run_notebook_parity_pipeline,
)
from backend.src.ml_services.preprocessing import transform


# ---------------------------------------------------------------------------
# Golden numbers extracted from `suicides in India (1).ipynb`
# ---------------------------------------------------------------------------
GOLDEN_CLEANED_ROWS = 109200
GOLDEN_POST_IQR_ROWS = 103176
GOLDEN_TEST_RMSE = 6.613
GOLDEN_TRAIN_RMSE = 6.613
# R² is not printed in the notebook; it is pinned from the persisted artifact
# (RandomForest barely beats the mean for this near-constant target).
GOLDEN_TEST_R2 = 0.1787


def test_cleaning_matches_notebook():
    s = get_settings()
    loaded = load_raw_csv(settings=s)
    cleaned = clean_dataframe(loaded.dataframe, settings=s)
    assert cleaned.shape[0] == GOLDEN_CLEANED_ROWS
    # Notebook renamed Total -> Suicide_counts
    assert "Suicide_counts" in cleaned.columns
    assert "Total" not in cleaned.columns


def test_iqr_filtering_matches_notebook():
    s = get_settings()
    loaded = load_raw_csv(settings=s)
    cleaned = clean_dataframe(loaded.dataframe, settings=s)
    artifacts = _fit_global(cleaned, s)
    encoded = transform(cleaned, artifacts, apply_iqr=True, handle_unknown="error")
    assert encoded.shape[0] == GOLDEN_POST_IQR_ROWS


def test_notebook_parity_rmse():
    """Reproduce the exact notebook numbers (leaks preserved)."""
    s = get_settings()
    result = run_notebook_parity_pipeline(settings=s)
    assert result.cleaned_rows == GOLDEN_CLEANED_ROWS
    assert result.post_iqr_rows == GOLDEN_POST_IQR_ROWS
    assert result.test_metrics.rmse == pytest.approx(GOLDEN_TEST_RMSE, abs=0.01)
    assert result.test_metrics.r2 == pytest.approx(GOLDEN_TEST_R2, abs=0.01)


def test_persisted_model_metrics_match_notebook():
    """The shipped artifact must carry the same test RMSE as the notebook."""
    s = get_settings()
    artifacts = joblib.load(s.preprocessor_artifact_path)
    metrics = artifacts.settings_snapshot["test_metrics"]
    assert metrics["rmse"] == pytest.approx(GOLDEN_TEST_RMSE, abs=0.01)
    assert artifacts.settings_snapshot["cleaned_rows"] == GOLDEN_CLEANED_ROWS
    assert artifacts.settings_snapshot["post_iqr_rows"] == GOLDEN_POST_IQR_ROWS


def test_model_artifact_loads_and_predicts():
    s = get_settings()
    model = joblib.load(s.model_artifact_path)
    assert model.n_estimators == s.rf_n_estimators
    assert model.max_depth == s.rf_max_depth
    assert hasattr(model, "predict")


def _fit_global(df, s):
    from backend.src.ml_services import fit_preprocessor_global

    return fit_preprocessor_global(df, settings=s)
