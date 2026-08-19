import {
  CalendarRange,
  Database,
  HeartCrack,
  Info,
  MapPin,
  ShieldAlert,
  TrendingUp,
} from "lucide-react";
import { Link } from "react-router-dom";
import Badge from "@/components/ui/Badge";
import { useApi } from "@/hooks/useApi";
import Api from "@/lib/api";
import { formatNumber } from "@/lib/format";

export default function About() {
  const summary = useApi(() => Api.causesSummary());
  const s = summary.data;

  return (
    <div className="space-y-8">
      {/* ---------------- Hero ---------------- */}
      <section className="relative animate-fade-up overflow-hidden rounded-3xl border border-black/5 bg-hero-gradient dark:border-white/10">
        <div className="pointer-events-none absolute -left-16 -top-16 h-56 w-56 animate-blob rounded-full bg-brand-500/20 blur-3xl" />
        <div className="relative p-8 sm:p-10">
          <Badge tone="brand">
            <Info size={12} /> About this project
          </Badge>
          <h2 className="mt-4 max-w-2xl font-display text-3xl font-extrabold leading-tight tracking-tight text-slate-900 dark:text-white sm:text-4xl">
            Suicides in <span className="text-gradient">India</span> — an
            interactive data dashboard
          </h2>
          <p className="mt-4 max-w-2xl text-sm leading-relaxed text-slate-600 dark:text-slate-400 sm:text-base">
            This dashboard presents reported suicides across Indian states using
            National Crime Records Bureau (NCRB) data. It brings together a
            2001–2012 dataset with newer 2018–2022 cause-level records, and
            offers trend charts, cause breakdowns and forward-looking estimates
            for individual states, causes and years.
          </p>
        </div>
      </section>

      {/* ---------------- Key facts ---------------- */}
      {s && (
        <section className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {[
            { label: "States covered", value: formatNumber(s.n_states), hint: "union territories excluded" },
            { label: "Cause categories", value: formatNumber(s.n_causes), hint: "NCRB cause types" },
            { label: "Records", value: formatNumber(s.total_rows), hint: "cause-level rows" },
            { label: "Year range", value: `${s.year_min}–${s.year_max}`, hint: "gap in 2013–2017", countUp: false },
          ].map((k, i) => (
            <div
              key={k.label}
              className="card animate-fade-up p-5 text-center"
              style={{ animationDelay: `${i * 60}ms` }}
            >
              <p className="font-display text-2xl font-bold text-slate-800 dark:text-white">
                {k.value}
              </p>
              <p className="mt-1 text-sm font-medium text-slate-500 dark:text-slate-400">{k.label}</p>
              <p className="text-xs text-slate-400">{k.hint}</p>
            </div>
          ))}
        </section>
      )}

      {/* ---------------- Coverage ---------------- */}
      <section>
        <h3 className="mb-4 font-display text-lg font-bold text-slate-800 dark:text-white">
          Data coverage
        </h3>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            {
              icon: Database,
              title: "2001–2012 records",
              desc: "Detailed records for each state, year, gender, age group and cause.",
            },
            {
              icon: TrendingUp,
              title: "2018–2022 extension",
              desc: "Cause-level NCRB 'Suicides by Causes' data appended and matched to the same categories.",
            },
            {
              icon: MapPin,
              title: "States only",
              desc: "A & N Islands and other Union Territories are removed; the focus is on Indian states.",
            },
            {
              icon: CalendarRange,
              title: "The 2013–2017 gap",
              desc: "No cause-level data is available for these years — shown as a gap on the timeline.",
            },
          ].map((step, i) => (
            <div key={step.title} className="card animate-fade-up p-5" style={{ animationDelay: `${i * 50}ms` }}>
              <div className="flex items-center gap-3">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-brand-500 to-rose-500 text-white shadow-glow">
                  <step.icon size={18} />
                </span>
                <h4 className="font-display text-sm font-bold text-slate-800 dark:text-white">
                  {step.title}
                </h4>
              </div>
              <p className="mt-3 text-[13px] leading-relaxed text-slate-500 dark:text-slate-400">
                {step.desc}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* ---------------- How estimates work ---------------- */}
      <section className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="card animate-fade-up p-6">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-violet-500 to-fuchsia-500 text-white shadow-glow">
              <HeartCrack size={18} />
            </span>
            <h3 className="font-display text-base font-bold text-slate-800 dark:text-white">
              How the estimates work
            </h3>
          </div>
          <ul className="mt-4 space-y-2.5 text-sm leading-relaxed text-slate-500 dark:text-slate-400">
            <li className="flex items-start gap-2">
              <TrendingUp size={15} className="mt-0.5 shrink-0 text-brand-500" />
              The Predictor estimates reported counts for a chosen state, year,
              cause and gender, based on the pattern in the NCRB records.
            </li>
            <li className="flex items-start gap-2">
              <CalendarRange size={15} className="mt-0.5 shrink-0 text-brand-500" />
              Years after 2012 are extrapolations from that pattern and are less
              reliable the further they are from observed data.
            </li>
            <li className="flex items-start gap-2">
              <TrendingUp size={15} className="mt-0.5 shrink-0 text-brand-500" />
              The forecast on the Causes &amp; Forecast page projects the overall
              annual total based on the extended 2001–2022 timeline.
            </li>
          </ul>
        </div>

        <div className="card animate-fade-up border-amber-500/20 bg-amber-500/[0.04] p-6">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-amber-500 to-orange-500 text-white shadow-glow">
              <ShieldAlert size={18} />
            </span>
            <h3 className="font-display text-base font-bold text-slate-800 dark:text-white">
              Please read
            </h3>
          </div>
          <ul className="mt-4 space-y-2.5 text-sm leading-relaxed text-slate-500 dark:text-slate-400">
            <li>
              Figures come from NCRB reported records and may not reflect
              unregistered cases.
            </li>
            <li>
              Forecasts and predictions are statistical estimates for
              illustration, not official figures.
            </li>
            <li>
              This topic is sensitive. If you or someone you know is struggling,
              please reach out to a local mental-health helpline.
            </li>
          </ul>
        </div>
      </section>

      {/* ---------------- CTA ---------------- */}
      <section className="card animate-fade-up flex flex-col items-start justify-between gap-4 border-brand-500/20 bg-brand-500/[0.04] p-6 sm:flex-row sm:items-center">
        <div>
          <h3 className="font-display text-base font-bold text-slate-800 dark:text-white">
            Explore the data yourself
          </h3>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Browse the interactive charts, or make your own estimate.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <Link to="/explorer" className="btn-primary shrink-0">
            Data Explorer
          </Link>
          <Link to="/causes" className="btn-secondary shrink-0">
            Causes &amp; Forecast
          </Link>
        </div>
      </section>
    </div>
  );
}
