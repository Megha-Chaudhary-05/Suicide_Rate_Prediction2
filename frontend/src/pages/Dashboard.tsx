import {
  ArrowRight,
  Boxes,
  Building2,
  Database,
  Layers,
  MapPin,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { Link } from "react-router-dom";
import ChartCard from "@/components/charts/ChartCard";
import PlotlyChart from "@/components/charts/PlotlyChart";
import StatCard from "@/components/ui/StatCard";
import ErrorBox from "@/components/ui/ErrorBox";
import Badge from "@/components/ui/Badge";
import { useApi } from "@/hooks/useApi";
import Api from "@/lib/api";
import { formatNumber } from "@/lib/format";

const ORANGE = "from-orange-500 to-amber-500";
const ROSE = "from-rose-500 to-pink-500";
const PURPLE = "from-violet-500 to-fuchsia-500";
const TEAL = "from-sky-500 to-teal-500";

export default function Dashboard() {
  const summary = useApi(() => Api.summary());

  const charts = {
    yearLine: useApi(() => Api.chart("year-line")),
    yearBar: useApi(() => Api.chart("year-bar")),
    ageGender: useApi(() => Api.chart("age-gender")),
    genderAge: useApi(() => Api.chart("gender-age")),
    stateTotals: useApi(() => Api.chart("state-totals", { top_n: 15 })),
    ageGroup: useApi(() => Api.chart("age-group")),
    typeCode: useApi(() => Api.chart("type-code")),
    type: useApi(() => Api.chart("type", { top_n: 15 })),
    correlation: useApi(() => Api.chart("correlation")),
    featureImportance: useApi(() => Api.chart("feature-importance")),
    causesTrend: useApi(() => Api.causesChart("trend")),
    causesForecast: useApi(() => Api.causesChart("forecast", { year: 2026 })),
  };

  const s = summary.data;

  return (
    <div className="space-y-8">
      {/* ---------------- Hero ---------------- */}
      <section className="relative animate-fade-up overflow-hidden rounded-3xl border border-black/5 bg-hero-gradient dark:border-white/10">
        <div className="pointer-events-none absolute -left-16 -top-16 h-64 w-64 animate-blob rounded-full bg-brand-500/20 blur-3xl" />
        <div className="pointer-events-none absolute -right-10 bottom-0 h-56 w-56 animate-blob rounded-full bg-rose-500/20 blur-3xl [animation-delay:2s]" />
        <div className="relative grid gap-8 p-8 sm:p-10 lg:grid-cols-[1.15fr_0.85fr] lg:items-center">
          <div>
            <div className="flex items-center gap-2">
              <Badge tone="brand">
                <TrendingUp size={12} /> 2001 – 2022
              </Badge>
              <Badge tone="neutral">States only</Badge>
            </div>
            <h2 className="mt-4 font-display text-3xl font-extrabold leading-tight tracking-tight text-slate-900 dark:text-white sm:text-4xl lg:text-[42px]">
              Suicides in <span className="text-gradient">India</span>
            </h2>
            <p className="mt-4 max-w-xl text-sm leading-relaxed text-slate-600 dark:text-slate-400 sm:text-base">
              An interactive overview of reported suicides across Indian
              states. Explore year-by-year trends, the breakdown by cause, and
              forward-looking estimates — based on data from the National Crime
              Records Bureau.
            </p>
            <div className="mt-6 flex flex-wrap gap-3">
              <Link to="/predict" className="btn-primary">
                <Sparkles size={16} /> Make a prediction
              </Link>
              <Link to="/causes" className="btn-secondary">
                <TrendingUp size={16} /> Causes &amp; forecast
              </Link>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            {[
              {
                label: "Total suicides",
                value: s ? formatNumber(s.total_suicides) : "—",
                icon: TrendingUp,
              },
              {
                label: "Rows analysed",
                value: s ? formatNumber(s.rows_after_iqr) : "—",
                icon: Database,
              },
              {
                label: "States analysed",
                value: s ? formatNumber(s.n_states) : "—",
                icon: MapPin,
              },
              {
                label: "Cause categories",
                value: s ? formatNumber(s.n_types) : "—",
                icon: Layers,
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
            hint={`${s.year_min} – ${s.year_max} · NCRB data`}
            icon={TrendingUp}
            gradient={ORANGE}
            delay={0}
          />
          <StatCard
            label="Rows cleaned"
            value={s.rows_cleaned}
            hint={`${s.columns} columns · states only`}
            icon={Database}
            gradient={ROSE}
            delay={75}
          />
          <StatCard
            label="Avg. per record"
            value={s.mean_suicides_per_row}
            suffix=""
            countUp={false}
            hint="Mean reported count"
            icon={Boxes}
            gradient={PURPLE}
            delay={150}
          />
          <StatCard
            label="Unique states"
            value={s.n_states}
            hint={`${s.n_types} cause types · ${s.n_age_groups} age buckets`}
            icon={Building2}
            gradient={TEAL}
            delay={225}
          />
        </section>
      )}

      {/* ---------------- Charts grid ---------------- */}
      <section className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <ChartCard
          title="Suicide trend by year"
          subtitle="Total reported suicides per year"
          className="lg:col-span-2"
          loading={charts.yearLine.loading}
        >
          {charts.yearLine.error ? (
            <ErrorBox message={charts.yearLine.error} onRetry={charts.yearLine.refetch} />
          ) : (
            <PlotlyChart figure={charts.yearLine.data ?? undefined} height={340} />
          )}
        </ChartCard>

        <ChartCard
          title="Suicides by age group & gender"
          subtitle="Reported counts by age group and gender"
          loading={charts.ageGender.loading}
        >
          {charts.ageGender.error ? (
            <ErrorBox message={charts.ageGender.error} onRetry={charts.ageGender.refetch} />
          ) : (
            <PlotlyChart figure={charts.ageGender.data ?? undefined} height={340} />
          )}
        </ChartCard>

        <ChartCard
          title="Gender split across age groups"
          subtitle="Reported counts by gender and age group"
          loading={charts.genderAge.loading}
        >
          {charts.genderAge.error ? (
            <ErrorBox message={charts.genderAge.error} onRetry={charts.genderAge.refetch} />
          ) : (
            <PlotlyChart figure={charts.genderAge.data ?? undefined} height={340} />
          )}
        </ChartCard>

        <ChartCard
          title="Top 15 states by suicides"
          subtitle="States with the most reported suicides"
          loading={charts.stateTotals.loading}
          className="lg:col-span-2"
        >
          {charts.stateTotals.error ? (
            <ErrorBox message={charts.stateTotals.error} onRetry={charts.stateTotals.refetch} />
          ) : (
            <PlotlyChart figure={charts.stateTotals.data ?? undefined} height={430} />
          )}
        </ChartCard>

        <ChartCard
          title="Year totals"
          subtitle="Annual totals as bars"
          loading={charts.yearBar.loading}
        >
          {charts.yearBar.error ? (
            <ErrorBox message={charts.yearBar.error} onRetry={charts.yearBar.refetch} />
          ) : (
            <PlotlyChart figure={charts.yearBar.data ?? undefined} height={300} />
          )}
        </ChartCard>

        <ChartCard
          title="Suicides by age group"
          subtitle="Distribution across age groups"
          loading={charts.ageGroup.loading}
        >
          {charts.ageGroup.error ? (
            <ErrorBox message={charts.ageGroup.error} onRetry={charts.ageGroup.refetch} />
          ) : (
            <PlotlyChart figure={charts.ageGroup.data ?? undefined} height={300} />
          )}
        </ChartCard>

        <ChartCard
          title="Correlation heatmap"
          subtitle="Correlation between numeric fields"
          loading={charts.correlation.loading}
        >
          {charts.correlation.error ? (
            <ErrorBox message={charts.correlation.error} onRetry={charts.correlation.refetch} />
          ) : (
            <PlotlyChart figure={charts.correlation.data ?? undefined} height={300} />
          )}
        </ChartCard>

        <ChartCard
          title="Key factors"
          subtitle="Which factors most influence reported counts"
          loading={charts.featureImportance.loading}
          className="lg:col-span-2"
        >
          {charts.featureImportance.error ? (
            <ErrorBox
              message={charts.featureImportance.error}
              onRetry={charts.featureImportance.refetch}
            />
          ) : (
            <PlotlyChart figure={charts.featureImportance.data ?? undefined} height={280} />
          )}
        </ChartCard>

        <ChartCard
          title="Category (Type_code) totals"
          subtitle="Reported counts by category"
          loading={charts.typeCode.loading}
        >
          {charts.typeCode.error ? (
            <ErrorBox message={charts.typeCode.error} onRetry={charts.typeCode.refetch} />
          ) : (
            <PlotlyChart figure={charts.typeCode.data ?? undefined} height={280} />
          )}
        </ChartCard>

        <ChartCard
          title="Top 15 suicide causes"
          subtitle="Most common causes of reported suicides"
          loading={charts.type.loading}
        >
          {charts.type.error ? (
            <ErrorBox message={charts.type.error} onRetry={charts.type.refetch} />
          ) : (
            <PlotlyChart figure={charts.type.data ?? undefined} height={420} />
          )}
        </ChartCard>
      </section>

      {/* ---------------- Extended timeline (causes) ---------------- */}
      <section className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <ChartCard
          title="Extended cause timeline · 2001–2022"
          subtitle="Legacy + NCRB causes data, states only — dashed section is the 2013–2017 gap"
          className="lg:col-span-2"
          loading={charts.causesTrend.loading}
        >
          {charts.causesTrend.error ? (
            <ErrorBox
              message={charts.causesTrend.error}
              onRetry={charts.causesTrend.refetch}
            />
          ) : (
            <PlotlyChart figure={charts.causesTrend.data ?? undefined} height={330} />
          )}
        </ChartCard>

        <ChartCard
          title="Forecast to 2026"
          subtitle="Projected annual total for the chosen year"
          loading={charts.causesForecast.loading}
        >
          {charts.causesForecast.error ? (
            <ErrorBox
              message={charts.causesForecast.error}
              onRetry={charts.causesForecast.refetch}
            />
          ) : (
            <PlotlyChart figure={charts.causesForecast.data ?? undefined} height={300} />
          )}
        </ChartCard>

        <section className="card animate-fade-up flex flex-col justify-between p-6">
          <div>
            <h3 className="font-display text-lg font-bold text-slate-800 dark:text-white">
              Dataset extended to 2016+
            </h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-500 dark:text-slate-400">
              The cause-level series now runs 2001–2012 and 2018–2022 using NCRB
              "Suicides by Causes" data matched to the same categories. A &amp; N
              Islands and other Union Territories are excluded — the analysis
              works on Indian states only.
            </p>
          </div>
          <Link to="/causes" className="btn-primary mt-5 self-start">
            Open Causes &amp; Forecast <ArrowRight size={16} />
          </Link>
        </section>
      </section>

      {/* ---------------- CTA ---------------- */}
      <section className="relative animate-fade-up overflow-hidden rounded-3xl border border-black/5 bg-gradient-to-r from-brand-500 to-rose-500 p-8 text-white sm:p-10">
        <div className="pointer-events-none absolute -right-10 -top-16 h-48 w-48 rounded-full bg-white/15 blur-3xl" />
        <div className="relative flex flex-col items-start justify-between gap-6 sm:flex-row sm:items-center">
          <div>
            <h3 className="font-display text-2xl font-bold tracking-tight">
              Predict suicide counts with the model
            </h3>
            <p className="mt-1.5 text-sm text-orange-100">
              Select a state, year, cause and gender — including years beyond
              2012 — to get an instant estimate with a prediction interval.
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
