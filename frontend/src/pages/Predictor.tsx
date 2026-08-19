import { useMemo, useState } from "react";
import {
  Activity,
  CalendarRange,
  ChevronRight,
  Gauge,
  HeartCrack,
  MapPin,
  Sparkles,
  Target,
} from "lucide-react";
import ChartCard from "@/components/charts/ChartCard";
import PlotlyChart from "@/components/charts/PlotlyChart";
import ErrorBox from "@/components/ui/ErrorBox";
import { useApi } from "@/hooks/useApi";
import Api from "@/lib/api";
import type { PredictionFeatures, PredictionResponse } from "@/lib/types";
import { formatNumber } from "@/lib/format";

const GENDERS = ["Male", "Female", "Transgender"] as const;

export default function Predictor() {
  const causesSummary = useApi(() => Api.causesSummary());
  const importance = useApi(() => Api.causesFeatureImportance());

  const [form, setForm] = useState<PredictionFeatures>({
    State: "Maharashtra",
    Year: 2016,
    Cause: "Bankruptcy Or Indebtedness",
    Gender: "Male",
  });

  const [result, setResult] = useState<PredictionResponse | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [predictError, setPredictError] = useState<string | null>(null);

  const stateOptions = causesSummary.data?.states ?? [];
  const causeOptions = causesSummary.data?.causes ?? [];

  const submit = async () => {
    setSubmitting(true);
    setPredictError(null);
    try {
      const res = await Api.predict(form);
      setResult(res.data);
    } catch (e) {
      setPredictError(e instanceof Error ? e.message : "Prediction failed");
    } finally {
      setSubmitting(false);
    }
  };

  const interval = result?.prediction_interval_low != null
    ? { low: result.prediction_interval_low, high: result.prediction_interval_high ?? result.prediction_interval_low }
    : null;

  const importanceData = importance.data;
  const pctDone = useMemo(() => {
    if (!interval) return 0;
    const span = interval.high - interval.low;
    if (span <= 0) return 0;
    return Math.min(
      100,
      Math.max(0, ((result!.predicted_suicide_counts - interval.low) / span) * 100)
    );
  }, [result, interval]);

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-[420px_1fr]">
        {/* ---------------- Form ---------------- */}
        <section className="card animate-fade-up h-fit p-6">
          <div className="mb-5 flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-brand-500 to-rose-500 text-white shadow-glow">
              <Target size={18} />
            </span>
            <div>
              <h3 className="font-display text-base font-bold text-slate-800 dark:text-white">
                Prediction inputs
              </h3>
              <p className="text-xs text-slate-400">
                Based on state, year, cause and gender
              </p>
            </div>
          </div>

          <div className="space-y-4">
            <div>
              <label className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-400">
                <MapPin size={12} /> State
              </label>
              <select
                value={form.State}
                onChange={(e) => setForm({ ...form, State: e.target.value })}
                className="input-base"
              >
                {stateOptions.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-400">
                <CalendarRange size={12} /> Year
              </label>
              <input
                type="range"
                min={2001}
                max={2030}
                value={form.Year}
                onChange={(e) => setForm({ ...form, Year: Number(e.target.value) })}
                className="w-full accent-brand-500"
              />
              <div className="flex justify-between text-[11px] text-slate-400">
                <span>2001</span>
                <span className="font-semibold text-brand-500">{form.Year}</span>
                <span>2030</span>
              </div>
              <p className="mt-1 text-[11px] text-slate-400">
                2001–2012 + 2018–2022 observed · 2013–2017 and 2023+ are model estimates
              </p>
            </div>

            <div>
              <label className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-400">
                <HeartCrack size={12} /> Cause
              </label>
              <select
                value={form.Cause}
                onChange={(e) => setForm({ ...form, Cause: e.target.value })}
                className="input-base"
              >
                {causeOptions.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-400">
                Gender
              </label>
              <div className="grid grid-cols-3 gap-2">
                {GENDERS.map((g) => (
                  <button
                    key={g}
                    type="button"
                    onClick={() => setForm({ ...form, Gender: g })}
                    className={`rounded-lg border px-3 py-2 text-sm font-medium transition-colors ${
                      form.Gender === g
                        ? "border-brand-500 bg-brand-500/10 text-brand-500"
                        : "border-black/10 text-slate-500 hover:border-black/25 dark:border-white/10 dark:text-slate-400"
                    }`}
                  >
                    {g}
                  </button>
                ))}
              </div>
            </div>

            {predictError && <ErrorBox message={predictError} />}

            <button
              onClick={submit}
              disabled={submitting}
              className="btn-primary w-full"
            >
              {submitting ? (
                <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white" />
              ) : (
                <>
                  <Sparkles size={16} /> Predict suicide count
                </>
              )}
            </button>
          </div>
        </section>

        {/* ---------------- Result ---------------- */}
        <section className="space-y-6">
          <div className="card animate-fade-up p-6">
            <div className="mb-5 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-rose-500 to-pink-500 text-white shadow-glow">
                  <Activity size={18} />
                </span>
                <div>
                  <h3 className="font-display text-base font-bold text-slate-800 dark:text-white">
                    Prediction result
                  </h3>
                  <p className="text-xs text-slate-400">
                    {result
                      ? `${result.features.State} · ${result.features.Year} · ${result.features.Cause} · ${result.features.Gender}`
                      : "Awaiting input"}
                  </p>
                </div>
              </div>
            </div>

            {result ? (
              <div className="space-y-5">
                <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-brand-500 via-orange-500 to-rose-500 p-6 text-white">
                  <div className="pointer-events-none absolute -right-10 -top-10 h-40 w-40 rounded-full bg-white/15 blur-2xl" />
                  <p className="text-xs font-semibold uppercase tracking-widest text-white/80">
                    Predicted suicide count
                  </p>
                  <p className="mt-1 font-display text-5xl font-extrabold tracking-tight">
                    {formatNumber(result.predicted_suicide_counts, 1)}
                  </p>
                  <p className="mt-2 text-xs text-white/75">
                    {result.prediction_interval_low != null
                      ? `≈ ${formatNumber(result.prediction_interval_low, 1)} – ${formatNumber(result.prediction_interval_high, 1)}`
                      : "Single-value estimate"}
                  </p>
                </div>

                {interval && (
                  <div>
                    <div className="mb-1 flex justify-between text-xs text-slate-400">
                      <span>{formatNumber(interval.low, 1)}</span>
                      <span>Prediction interval</span>
                      <span>{formatNumber(interval.high, 1)}</span>
                    </div>
                    <div className="relative h-2.5 overflow-hidden rounded-full bg-black/10 dark:bg-white/10">
                      <div
                        className="absolute inset-y-0 left-0 rounded-full bg-gradient-to-r from-brand-500 to-rose-500"
                        style={{ width: `${pctDone}%` }}
                      />
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="flex flex-col items-center justify-center gap-3 rounded-xl border border-dashed border-black/10 py-16 text-center dark:border-white/10">
                <Gauge size={28} className="text-slate-300 dark:text-slate-600" />
                <p className="max-w-[280px] text-sm text-slate-400">
                  Choose a state, year, cause and gender, then press{" "}
                  <span className="font-semibold">Predict</span> to see the model
                  output here.
                </p>
              </div>
            )}
          </div>
        </section>
      </div>

      <p className="flex items-center justify-center gap-1.5 text-xs text-slate-400">
        <ChevronRight size={13} className="text-brand-500" />
        Estimates are based on NCRB records for 2001–2012 and 2018–2022. See the
        Causes &amp; Forecast page for the full extended timeline.
      </p>

      {/* Feature importance */}
      <ChartCard
        title="Key factors"
        subtitle="Which factors most influence reported counts"
        loading={importance.loading}
        delay={100}
      >
        {importance.error ? (
          <ErrorBox message={importance.error} onRetry={importance.refetch} />
        ) : (
          <PlotlyChart figure={importanceData ?? undefined} height={260} />
        )}
      </ChartCard>
    </div>
  );
}
