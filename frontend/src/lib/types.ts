/** Shared API response types (mirror the FastAPI Pydantic schemas). */

export interface DataSummary {
  rows_cleaned: number;
  rows_after_iqr: number;
  columns: number;
  feature_columns: string[];
  target_column: string;
  n_states: number;
  n_type_codes: number;
  n_types: number;
  n_age_groups: number;
  year_min: number | null;
  year_max: number | null;
  total_suicides: number;
  mean_suicides_per_row: number;
}

export interface PlotlyFigure {
  data: Plotly.Data[];
  layout: Plotly.Layout;
  frames?: unknown[];
}

export interface PredictionFeatures {
  State: string;
  Year: number;
  Cause: string;
  Gender: "Male" | "Female" | "Transgender";
}

export interface PredictionResponse {
  predicted_suicide_counts: number;
  rmse_model_reference: number | null;
  prediction_interval_low: number | null;
  prediction_interval_high: number | null;
  features: PredictionFeatures;
}

export interface MetricSet {
  rmse: number;
  mae: number;
  mape: number;
  r2: number;
  explained_variance: number;
  n_samples: number;
}

export interface ModelMetadata {
  model_type: string;
  training_pipeline: string;
  hyperparameters: Record<string, number>;
  train_metrics: MetricSet;
  test_metrics: MetricSet;
  feature_importance: { feature: string; importance: number }[];
  training_timestamp_utc: string | null;
  row_counts?: {
    cleaned: number | null;
    post_iqr: number | null;
    train: number | null;
    test: number | null;
  };
  input_features: string[];
  known_categories: Record<string, string[]>;
}

export interface PagedDataRow {
  [key: string]: string | number | null;
}

export interface PagedData {
  page: number;
  page_size: number;
  total_pages: number;
  total_rows: number;
  columns: string[];
  rows: PagedDataRow[];
}

export interface BatchPredictionResponse {
  items: { features: Record<string, string | number>; predicted_suicide_counts: number }[];
  n: number;
  mean_predicted: number;
}

// ---------- Extended causes dataset + forecast (2001-2012 + 2018-2022) ----------

export interface CausesSummary {
  n_states: number;
  n_causes: number;
  total_rows: number;
  total_suicides: number;
  legacy_years: [number, number];
  ncrb_years: [number, number];
  year_min: number;
  year_max: number;
  gap_years: number[];
  states: string[];
  causes: string[];
  notes: string[];
}

export interface YearPoint {
  year: number;
  total: number;
}

export interface YearlyTrend {
  years: YearPoint[];
  gap_years: number[];
}

export interface CauseShare {
  cause: string;
  count: number;
  share_pct: number;
  r2?: number | null;
  rank?: number | null;
}

export interface ForecastResult {
  year: number;
  last_observed_year: number;
  predicted_total: number;
  growth_pct: number | null;
  historical: YearPoint[];
  cause_shares: CauseShare[];
  top_causes: CauseShare[];
  gap_years: number[];
  method: string;
  notes: string[];
}
