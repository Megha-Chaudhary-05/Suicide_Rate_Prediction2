import axios from "axios";
import type {
  BatchPredictionResponse,
  CausesSummary,
  DataSummary,
  ForecastResult,
  ModelMetadata,
  PagedData,
  PlotlyFigure,
  PredictionFeatures,
  PredictionResponse,
  YearlyTrend,
} from "./types";

const api = axios.create({
  baseURL: "/api/v1",
  timeout: 60000,
  headers: { "Content-Type": "application/json" },
});

/** Extract a human-readable message from any error. */
export function apiError(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const detail = err.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail
        .map((d: { msg?: string }) => d.msg ?? "Invalid input")
        .join("; ");
    }
    if (detail) return JSON.stringify(detail);
    return err.message;
  }
  return err instanceof Error ? err.message : "Unexpected error";
}

export const Api = {
  health: () => api.get<Record<string, unknown>>("/../health"),

  // ---------- data / summary ----------
  summary: () => api.get<DataSummary>("/data/summary"),
  states: () => api.get<string[]>("/data/states"),
  typeCodes: () => api.get<string[]>("/data/type-codes"),
  ageGroups: () => api.get<string[]>("/data/age-groups"),
  genders: () => api.get<string[]>("/data/genders"),

  // ---------- plotly charts ----------
  chart: (name: string, params: Record<string, string | number | undefined> = {}) =>
    api.get<PlotlyFigure>(`/data/plotly/${name}`, { params }),

  // ---------- raw rows ----------
  rawRows: (params: Record<string, string | number | undefined>) =>
    api.get<PagedData>("/data/raw", { params }),

  // ---------- predictions ----------
  predict: (features: PredictionFeatures) =>
    api.post<PredictionResponse>("/predict", features),
  predictBatchCsv: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return api.post<BatchPredictionResponse>("/predict/batch", form, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
  modelMetadata: () => api.get<ModelMetadata>("/predict/metadata"),

  // ---------- extended causes dataset (2001-2012 + 2018-2022, states only) ----------
  causesSummary: () => api.get<CausesSummary>("/causes/summary"),
  causesYearlyTrend: () => api.get<YearlyTrend>("/causes/yearly-trend"),
  causesShares: (year?: number) =>
    api.get<{ cause: string; count: number; share_pct: number; rank: number }[]>(
      "/causes/shares",
      { params: year ? { year } : {} }
    ),
  causesForecast: (year: number) =>
    api.post<ForecastResult>("/causes/predict-year", { year }),
  causesChart: (
    name: "trend" | "breakdown" | "forecast",
    params: Record<string, string | number | undefined> = {}
  ) => api.get<PlotlyFigure>(`/causes/charts/${name}`, { params }),
  causesFeatureImportance: () => api.get<PlotlyFigure>("/predict/feature-importances"),

  // ---------- stats toolkit (bonus from the second notebook) ----------
  zTest: (payload: Record<string, unknown>) =>
    api.post("/stats/z-test", payload),
  oneSampleT: (payload: Record<string, unknown>) =>
    api.post("/stats/t-test/one-sample", payload),
  twoSampleT: (payload: Record<string, unknown>) =>
    api.post("/stats/t-test/two-sample", payload),
  pairedT: (payload: Record<string, unknown>) =>
    api.post("/stats/t-test/paired", payload),
  chiSquare: (payload: Record<string, unknown>) =>
    api.post("/stats/chi-square", payload),
};

export default Api;
