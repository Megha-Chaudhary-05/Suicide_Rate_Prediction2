import { useEffect, useMemo, useState } from "react";
import {
  ArrowRight,
  CalendarRange,
  Database,
  HeartCrack,
  MapPin,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { Link } from "react-router-dom";
import ChartCard from "@/components/charts/ChartCard";
import PlotlyChart from "@/components/charts/PlotlyChart";
import Badge from "@/components/ui/Badge";
import ErrorBox from "@/components/ui/ErrorBox";
import StatCard from "@/components/ui/StatCard";
import { useApi } from "@/hooks/useApi";
import Api from "@/lib/api";
import type { ForecastResult } from "@/lib/types";
import { formatNumber } from "@/lib/format";

const ORANGE = "from-orange-500 to-amber-500";
const ROSE = "from-rose-500 to-pink-500";
const PURPLE = "from-violet-500 to-fuchsia-500";
const TEAL = "from-sky-500 to-teal-500";

function observedYears(summary: {
  legacy_years: [number, number];
  ncrb_years: [number, number];
}): number[] {
  const [l0, l1] = summary.legacy_years;
  const [n0, n1] = summary.ncrb_years;
  return [
    ...Array.from({ length: l1 - l0 + 1 }, (_, i) => l0 + i),
    ...Array.from({ length: n1 - n0 + 1 }, (_, i) => n0 + i),
  ];
}

export default function Causes() {
  const summary = useApi(() => Api.causesSummary());
  const trend = useApi(() => Api.causesChart("trend"));

  const [breakdownYear, setBreakdownYear] = useState<number | undefined>(undefined);
  const [forecastYear, setForecastYear] = useState(2026);

  const breakdown = useApi(
    () => Api.causesChart("breakdown", { year: breakdownYear, top_n: 15 }),
    [breakdownYear]
  );
  const forecastChart = useApi(() => Api.causesChart("forecast", { year: forecastYear }), [
    forecastYear,
  ]);
  const forecast = useApi<ForecastResult>(
    () => Api.causesForecast(forecastYear),
    [forecastYear]
  );

  const s = summary.data;
  const years = useMemo(() => (s ? observedYears(s) : []), [s]);
  const shareYear = breakdownYear ?? s?.year_max;

  useEffect(() => {
    if (s && shareYear !== undefined && !years.includes(shareYear)) {
      setBreakdownYear(s.year_max);
    }
  }, [s, shareYear, years]);

  const fc = forecast.data;

  return (
    <div className="space-y-8">
      {/* ---------------- Hero ---------------- */}
      <section className="relative animate-fade-up overflow-hidden rounded-3xl border border-black/5 bg-hero-gradient dark:border-white/10">
        <div className="pointer-events-none absolute -left-16 -top-16 h-64 w-64 animate-blob rounded-full bg-brand-500/20 blur-3xl" />
        <div className="pointer-events-none absolute -right-10 bottom-0 h-56 w-56 animate-blob rounded-full bg-rose-500/20 blur-3xl [animation-delay:2s]" />
        <div className="relative grid gap-8 p-8 sm:p-10 lg:grid-cols-[1.15fr_0.85fr] lg:items-center">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone="brand">
                <TrendingUp size={12} /> Dataset extended to 2016+
              </Badge>
              <Badge tone="amber">2001–2012 + 2018–2022</Badge>
              <Badge tone="neutral">States only</Badge>
            </div>
            <h2 className="mt-4 font-display text-3xl font-extrabold leading-tight tracking-tight text-slate-900 dark:text-white sm:text-4xl lg:text-[42px]">
              Suicides by <span className="text-gradient">cause</span>
              <br />
              A longer, states-only timeline
            </h2>
            <p className="mt-4 max-w-xl text-sm leading-relaxed text-slate-600 dark:text-slate-400 sm:text-base">
              The cause-level series is built from the 2001–2012 records plus
              NCRB "Suicides by Causes" data for 2018–2022 — combined using the
              same categories. A &amp; N Islands and other Union Territories are
              removed; the focus is on the Indian states. No cause data exists
              for 2013–2017, shown as a gap on the trend.
            </p>
            <div className="mt-6 flex flex-wrap gap-3">
              <Link to="/predict" className="btn-primary">
                <Sparkles size={16} /> Predict with the extended model
              </Link>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            {[
              {
                label: "Total suicides (extended)",
                value: s ? formatNumber(s.total_suicides) : "—",
                icon: TrendingUp,
              },
              {
                label: "Cause-level rows",
                value: s ? formatNumber(s.total_rows) : "—",
                icon: Database,
              },
              {
                label: "States analysed",
                value: s ? formatNumber(s.n_states) : "—",
                icon: MapPin,
              },
              {
                label: "Cause categories",
                value: s ? formatNumber(s.n_causes) : "—",
                icon: HeartCrack,
              },
            ].map((item, i) => (
              <div
                key={item.label}
                className="card flex flex-col items-start gap-1 p-4"
                style={{ animationDelay: `${i * 60}ms` }}
              >
                <item.icon size={16} className="text-brand-500" />
                <p className="font-display text-xl font-bold text-slate-800 dark:text-white">
                  {item.value}
                </p>
                <p className="text-[11px] text-slate-400">{item.label}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ---------------- Stat cards ---------------- */}
      {s && (
        <section className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          <StatCard
            label="Total suicides"
            value={s.total_suicides}
            hint={`${s.year_min} – ${s.year_max} · merged causes dataset`}
            icon={TrendingUp}
            gradient={ORANGE}
            delay={0}
          />
          <StatCard
            label="Cause-level rows"
            value={s.total_rows}
            hint={`${s.n_states} states · states only`}
            icon={Database}
            gradient={ROSE}
            delay={75}
          />
          <StatCard
            label="Cause categories"
            value={s.n_causes}
            countUp={false}
            hint="Normalised NCRB cause taxonomy"
            icon={HeartCrack}
            gradient={PURPLE}
            delay={150}
          />
          <StatCard
            label="Observed years"
            value={years.length}
            countUp={false}
            hint="2013–2017 has no data (shown as a gap)"
            icon={CalendarRange}
            gradient={TEAL}
            delay={225}
          />
        </section>
      )}

      {/* ---------------- Trend chart ---------------- */}
      <ChartCard
        title="Extended yearly trend"
        subtitle="2001–2012 + 2018–2022 · dashed section marks the missing-data gap"
        className="animate-fade-up"
        loading={trend.loading}
      >
        {trend.error ? (
          <ErrorBox message={trend.error} onRetry={trend.refetch} />
        ) : (
          <PlotlyChart figure={trend.data ?? undefined} height={380} />
        )}
      </ChartCard>

      {/* ---------------- Breakdown + forecast ---------------- */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
        <ChartCard
          title="Cause share by year"
          subtitle="% of that year's reported suicides, top 15"
          loading={breakdown.loading}
        >
          <div className="mb-4 flex items-center gap-3">
            <select
              value={shareYear ?? ""}
              onChange={(e) => setBreakdownYear(Number(e.target.value))}
              className="input-base !w-auto"
            >
              {years.map((y) => (
                <option key={y} value={y}>
                  {y}
                </option>
              ))}
            </select>
            <span className="text-xs text-slate-400">
              {s?.gap_years.includes(shareYear ?? -1) ? "gap year (no data)" : "observed year"}
            </span>
          </div>
          {breakdown.error ? (
            <ErrorBox message={breakdown.error} onRetry={breakdown.refetch} />
          ) : (
            <PlotlyChart figure={breakdown.data ?? undefined} height={440} />
          )}
        </ChartCard>

        <div className="space-y-5">
          <ChartCard
            title="Historical + forecast"
            subtitle="Projected annual total for the chosen year"
            loading={forecastChart.loading}
          >
            <div className="mb-4 flex items-center gap-3">
              <select
                value={forecastYear}
                onChange={(e) => setForecastYear(Number(e.target.value))}
                className="input-base !w-auto"
              >
                {Array.from({ length: 11 }, (_, i) => 2023 + i).map((y) => (
                  <option key={y} value={y}>
                    {y}
                  </option>
                ))}
              </select>
              <span className="text-xs text-slate-400">target year</span>
            </div>
            {forecastChart.error ? (
              <ErrorBox message={forecastChart.error} onRetry={forecastChart.refetch} />
            ) : (
              <PlotlyChart figure={forecastChart.data ?? undefined} height={300} />
            )}
          </ChartCard>

          {fc && (
            <div className="card animate-fade-up p-5">
              <div className="flex items-center justify-between">
                <h3 className="font-display text-base font-bold text-slate-800 dark:text-white">
                  Forecast {fc.year}
                </h3>
                <Badge tone={fc.growth_pct != null && fc.growth_pct > 0 ? "red" : "green"}>
                  {fc.growth_pct != null ? `${fc.growth_pct >= 0 ? "+" : ""}${fc.growth_pct.toFixed(1)}% vs ${fc.last_observed_year}` : "no growth signal"}
                </Badge>
              </div>
              <p className="mt-3 font-display text-4xl font-extrabold tracking-tight text-slate-800 dark:text-white">
                {formatNumber(fc.predicted_total, 0)}
              </p>
              <p className="mt-1 text-xs text-slate-400">
                predicted total suicides
              </p>
              <div className="mt-4">
                <p className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-slate-400">
                  Top causes
                </p>
                <div className="space-y-1.5">
                  {fc.top_causes.map((c) => (
                    <div
                      key={c.cause}
                      className="flex items-center justify-between gap-3 rounded-lg border border-black/5 px-3 py-2 text-sm dark:border-white/10"
                    >
                      <span className="truncate text-slate-600 dark:text-slate-300">
                        {c.cause}
                      </span>
                      <span className="shrink-0 font-semibold text-brand-500">
                        {c.share_pct.toFixed(1)}%
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* ---------------- Notes ---------------- */}
      {s && s.notes.length > 0 && (
        <section className="card animate-fade-up p-6">
          <h3 className="mb-3 font-display text-sm font-bold uppercase tracking-wide text-slate-500 dark:text-slate-300">
            Data notes
          </h3>
          <ul className="space-y-2 text-sm text-slate-500 dark:text-slate-400">
            {s.notes.map((n) => (
              <li key={n} className="flex items-start gap-2">
                <ArrowRight size={14} className="mt-1 shrink-0 text-brand-500" />
                {n}
              </li>
            ))}
          </ul>
        </section>
      )}

      {/* ---------------- CTA ---------------- */}
      <section className="relative animate-fade-up overflow-hidden rounded-3xl border border-black/5 bg-gradient-to-r from-brand-500 to-rose-500 p-8 text-white sm:p-10">
        <div className="pointer-events-none absolute -right-10 -top-16 h-48 w-48 rounded-full bg-white/15 blur-3xl" />
        <div className="relative flex flex-col items-start justify-between gap-6 sm:flex-row sm:items-center">
          <div>
            <h3 className="font-display text-2xl font-bold tracking-tight">
              Try the extended prediction model
            </h3>
            <p className="mt-1.5 text-sm text-orange-100">
              State, year, cause and gender — including years after 2012, like 2016.
            </p>
          </div>
          <Link
            to="/predict"
            className="inline-flex shrink-0 items-center gap-2 rounded-xl bg-white px-6 py-3 text-sm font-bold text-rose-600 shadow-lg transition-transform hover:scale-[1.03]"
          >
            Go to Predictor <ArrowRight size={16} />
          </Link>
        </div>
      </section>
    </div>
  );
}
