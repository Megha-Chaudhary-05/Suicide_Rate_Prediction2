"""Machine learning services for the suicides prediction use-case."""

from .causes_data import (
    CausesBuildResult,
    build_causes_dataset,
    load_causes_dataset,
    load_causes_raw,
)
from .causes_forecast import CauseForecast, forecast_year
from .causes_model import (
    CausesPreprocessor,
    CausesTrainingResult,
    fit_causes_preprocessor,
    train_causes_model,
    transform_causes,
)
from .features import decode_series, encode_single_row, feature_matrix
from .loader import LoadResult, REQUIRED_RAW_COLUMNS, load_raw_csv
from .models import (
    ModelMetrics,
    build_random_forest,
    evaluate_model,
    feature_importance,
    predict_single,
    train_random_forest,
)
from .pipeline import (
    PipelineResult,
    run_notebook_parity_pipeline,
    run_notebook_pipeline_and_save,
    run_production_pipeline,
)
from .preprocessing import (
    PreprocessorArtifacts,
    clean_dataframe,
    filter_india_states,
    fit_preprocessor,
    fit_preprocessor_global,
    transform,
)

__all__ = [
    "CauseForecast",
    "CausesBuildResult",
    "CausesPreprocessor",
    "CausesTrainingResult",
    "LoadResult",
    "ModelMetrics",
    "PipelineResult",
    "PreprocessorArtifacts",
    "REQUIRED_RAW_COLUMNS",
    "build_causes_dataset",
    "build_random_forest",
    "clean_dataframe",
    "decode_series",
    "encode_single_row",
    "evaluate_model",
    "feature_importance",
    "feature_matrix",
    "fit_causes_preprocessor",
    "fit_preprocessor",
    "fit_preprocessor_global",
    "filter_india_states",
    "forecast_year",
    "load_causes_dataset",
    "load_causes_raw",
    "load_raw_csv",
    "predict_single",
    "run_notebook_parity_pipeline",
    "run_notebook_pipeline_and_save",
    "run_production_pipeline",
    "train_causes_model",
    "train_random_forest",
    "transform",
    "transform_causes",
]
