import { useCallback, useMemo, useState } from "react";
import {
  BarChart3,
  ChevronLeft,
  ChevronRight,
  Download,
  Filter,
  RefreshCcw,
  Search,
} from "lucide-react";
import ChartCard from "@/components/charts/ChartCard";
import PlotlyChart from "@/components/charts/PlotlyChart";
import ErrorBox from "@/components/ui/ErrorBox";
import MultiSelect from "@/components/ui/MultiSelect";
import { useApi } from "@/hooks/useApi";
import Api from "@/lib/api";
import type { PagedData, PlotlyFigure } from "@/lib/types";
import { formatNumber } from "@/lib/format";

const CHART_TABS = [
  { id: "year-line", label: "Year trend" },
  { id: "year-bar", label: "Year bar" },
  { id: "state-totals", label: "State totals" },
  { id: "age-gender", label: "Age × Gender" },
  { id: "gender-age", label: "Gender × Age" },
  { id: "age-group", label: "Age group" },
  { id: "type-code", label: "Type_code" },
  { id: "type", label: "Causes (top 20)" },
  { id: "correlation", label: "Correlation" },
  { id: "correlation-encoded", label: "Corr. (encoded)" },
  { id: "histogram", label: "Histogram" },
  { id: "diagnostic", label: "Diagnostic" },
] as const;

const GENDERS = ["Male", "Female"];

interface ExplorerFilters {
  state: string[];
  year_min?: number;
  year_max?: number;
  gender: string[];
  age_group: string[];
}

export default function DataExplorer() {
  const [tab, setTab] = useState<string>("year-line");
  const [filters, setFilters] = useState<ExplorerFilters>({
    state: [],
    gender: [],
    age_group: [],
  });
  const [searchType, setSearchType] = useState("");
  const [diagColumn, setDiagColumn] = useState("Suicide_counts");
  const [histColumn, setHistColumn] = useState("Suicide_counts");

  // dropdown option pools
  const states = useApi(() => Api.states());
  const ageGroups = useApi(() => Api.ageGroups());

  const chartParams = useMemo(() => {
    const p: Record<string, string | number | undefined> = {};
    if (filters.state.length) p.state = filters.state.join(",");
    if (filters.year_min) p.year_min = filters.year_min;
    if (filters.year_max) p.year_max = filters.year_max;
    if (filters.gender.length) p.gender = filters.gender.join(",");
    if (filters.age_group.length) p.age_group = filters.age_group.join(",");
    return p;
  }, [filters]);

  const chartPath =
    tab === "diagnostic"
      ? `diagnostic/${diagColumn}`
      : tab === "histogram"
        ? "histogram"
        : tab;

  const chart = useApi<PlotlyFigure>(() => Api.chart(chartPath, {
    ...chartParams,
    ...(tab === "histogram" ? { column: histColumn, bins: 50 } : {}),
    ...(tab === "type" ? { top_n: 20 } : {}),
  }), [chartPath, JSON.stringify(chartParams), histColumn]);

  // ---------------- raw data table ----------------
  const [page, setPage] = useState(1);
  const pageSize = 25;

  const raw = useApi<PagedData>(
    () =>
      Api.rawRows({
        page,
        page_size: pageSize,
        state: filters.state.length ? filters.state.join(",") : undefined,
        year_min: filters.year_min,
        year_max: filters.year_max,
        gender: filters.gender.length ? filters.gender.join(",") : undefined,
        age_group: filters.age_group.length ? filters.age_group.join(",") : undefined,
        search_type: searchType || undefined,
      }),
    [page, JSON.stringify(filters), searchType]
  );

  const totalPages = raw.data?.total_pages ?? 1;

  const exportCsv = useCallback(() => {
    const data = raw.data;
    if (!data) return;
    const header = data.columns.join(",");
    const body = data.rows
      .map((r) =>
        data.columns.map((c) => `"${String(r[c] ?? "")}"`).join(",")
      )
      .join("\n");
    const blob = new Blob([`${header}\n${body}`], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "suicides_data.csv";
    a.click();
    URL.revokeObjectURL(url);
  }, [raw.data]);

  const resetFilters = () => {
    setFilters({ state: [], gender: [], age_group: [] });
    setSearchType("");
    setPage(1);
  };

  const set = <K extends keyof ExplorerFilters>(key: K, value: ExplorerFilters[K]) =>
    setFilters((f) => ({ ...f, [key]: value }));

  return (
    <div className="space-y-6">
      {/* ---------------- Filter panel ---------------- */}
      <section className="card animate-fade-up p-5">
        <div className="mb-4 flex items-center justify-between">
          <h3 className="flex items-center gap-2 font-display text-sm font-bold uppercase tracking-wide text-slate-500 dark:text-slate-300">
            <Filter size={15} className="text-brand-500" /> Filters
          </h3>
          <button
            onClick={resetFilters}
            className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-400 transition-colors hover:text-rose-500"
          >
            <RefreshCcw size={13} /> Reset
          </button>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <MultiSelect
            label="State"
            options={states.data ?? []}
            selected={filters.state}
            onChange={(v) => set("state", v)}
          />

          <MultiSelect
            label="Age group"
            options={ageGroups.data ?? []}
            selected={filters.age_group}
            onChange={(v) => set("age_group", v)}
          />

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-400">
              Gender
            </label>
            <div className="flex gap-2">
              {GENDERS.map((g) => {
                const active = filters.gender.includes(g);
                return (
                  <button
                    key={g}
                    type="button"
                    onClick={() =>
                      set(
                        "gender",
                        active
                          ? filters.gender.filter((x) => x !== g)
                          : [...filters.gender, g]
                      )
                    }
                    className={`flex-1 rounded-lg border px-3 py-2 text-sm font-medium transition-colors ${
                      active
                        ? "border-brand-500 bg-brand-500/10 text-brand-500"
                        : "border-black/10 text-slate-500 hover:border-black/25 dark:border-white/10 dark:text-slate-400"
                    }`}
                  >
                    {g}
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-400">
              Year range
            </label>
            <div className="flex items-center gap-2">
              <input
                type="number"
                min={2001}
                max={2012}
                value={filters.year_min ?? ""}
                onChange={(e) =>
                  set("year_min", e.target.value ? Number(e.target.value) : undefined)
                }
                placeholder="2001"
                className="input-base"
              />
              <span className="text-slate-400">–</span>
              <input
                type="number"
                min={2001}
                max={2012}
                value={filters.year_max ?? ""}
                onChange={(e) =>
                  set("year_max", e.target.value ? Number(e.target.value) : undefined)
                }
                placeholder="2012"
                className="input-base"
              />
            </div>
          </div>
        </div>
      </section>

      {/* ---------------- Chart ---------------- */}
      <section className="card animate-fade-up p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-1.5">
            {CHART_TABS.map((c) => (
              <button
                key={c.id}
                onClick={() => setTab(c.id)}
                className={`rounded-full px-3 py-1.5 text-xs font-semibold transition-colors ${
                  tab === c.id
                    ? "bg-gradient-to-r from-brand-500 to-rose-500 text-white shadow-glow"
                    : "border border-black/10 text-slate-500 hover:border-brand-500/40 dark:border-white/10 dark:text-slate-400"
                }`}
              >
                {c.label}
              </button>
            ))}
          </div>

          {(tab === "diagnostic" || tab === "histogram") && (
            <select
              value={tab === "diagnostic" ? diagColumn : histColumn}
              onChange={(e) =>
                tab === "diagnostic"
                  ? setDiagColumn(e.target.value)
                  : setHistColumn(e.target.value)
              }
              className="input-base !w-auto"
            >
              {["Suicide_counts", "Year"].map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          )}
        </div>

        <div className="mb-3 flex flex-wrap items-center gap-2 text-[11px] text-slate-400">
          {filters.state.length === 0 &&
          filters.gender.length === 0 &&
          filters.age_group.length === 0 &&
          !filters.year_min &&
          !filters.year_max ? (
            <span>Showing the full dataset</span>
          ) : (
            <>
              <span className="font-semibold text-brand-500">
                {formatNumber(raw.data?.total_rows ?? 0)} rows match
              </span>
              <span>· chart + table are filtered</span>
            </>
          )}
        </div>

        <ChartCard
          title={`${CHART_TABS.find((c) => c.id === tab)?.label ?? "Chart"}`}
          subtitle="Filter the dataset and chart together"
          loading={chart.loading}
        >
          {chart.error ? (
            <ErrorBox message={chart.error} onRetry={chart.refetch} />
          ) : (
            <PlotlyChart figure={chart.data ?? undefined} height={440} />
          )}
        </ChartCard>
      </section>

      {/* ---------------- Raw data table ---------------- */}
      <section className="card animate-fade-up p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Search size={15} className="text-slate-400" />
            <input
              value={searchType}
              onChange={(e) => {
                setSearchType(e.target.value);
                setPage(1);
              }}
              placeholder="Search cause (Type)…"
              className="input-base !w-64"
            />
          </div>
          <div className="flex items-center gap-3">
            {raw.data && (
              <p className="text-xs text-slate-400">
                {formatNumber(raw.data.total_rows)} rows · page {raw.data.page}/
                {raw.data.total_pages}
              </p>
            )}
            <button onClick={exportCsv} className="btn-secondary !px-3 !py-1.5 text-xs">
              <Download size={13} /> CSV
            </button>
          </div>
        </div>

        {raw.error ? (
          <ErrorBox message={raw.error} onRetry={raw.refetch} />
        ) : (
          <div className="overflow-x-auto rounded-xl border border-black/5 dark:border-white/10">
            <table className="w-full min-w-[760px] text-left text-sm">
              <thead className="bg-black/[0.02] dark:bg-white/[0.03]">
                <tr className="text-[11px] uppercase tracking-wide text-slate-400">
                  {["State", "Year", "Gender", "Age_group", "Type_code", "Type", "Suicide_counts"].map(
                    (h) => (
                      <th key={h} className="px-4 py-3 font-semibold">
                        {h.replace(/_/g, " ")}
                      </th>
                    )
                  )}
                </tr>
              </thead>
              <tbody>
                {raw.loading ? (
                  <tr>
                    <td colSpan={7} className="px-4 py-10 text-center text-xs text-slate-400">
                      Loading…
                    </td>
                  </tr>
                ) : (
                  raw.data?.rows.map((r, i) => (
                    <tr
                      key={i}
                      className="border-t border-black/5 transition-colors hover:bg-orange-50/60 dark:border-white/5 dark:hover:bg-white/5"
                    >
                      <td className="px-4 py-2.5 font-medium text-slate-700 dark:text-slate-200">
                        {String(r.State)}
                      </td>
                      <td className="px-4 py-2.5 text-slate-500">{String(r.Year)}</td>
                      <td className="px-4 py-2.5 text-slate-500">{String(r.Gender)}</td>
                      <td className="px-4 py-2.5 text-slate-500">{String(r.Age_group)}</td>
                      <td className="px-4 py-2.5 text-slate-500">{String(r.Type_code)}</td>
                      <td className="max-w-[220px] truncate px-4 py-2.5 text-slate-500">
                        {String(r.Type)}
                      </td>
                      <td className="px-4 py-2.5 font-semibold text-brand-500">
                        {formatNumber(Number(r.Suicide_counts ?? 0))}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}

        <div className="mt-4 flex items-center justify-between">
          <p className="text-xs text-slate-400">
            States-only slice of the 87,360 cleaned rows (A &amp; N Islands &amp;
            other UTs removed)
          </p>
          <div className="flex items-center gap-1.5">
            <button
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page <= 1 || raw.loading}
              className="rounded-lg border border-black/10 p-1.5 text-slate-500 transition-colors hover:bg-black/5 disabled:opacity-40 dark:border-white/10 dark:text-slate-300 dark:hover:bg-white/5"
            >
              <ChevronLeft size={15} />
            </button>
            <button
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={page >= totalPages || raw.loading}
              className="rounded-lg border border-black/10 p-1.5 text-slate-500 transition-colors hover:bg-black/5 disabled:opacity-40 dark:border-white/10 dark:text-slate-300 dark:hover:bg-white/5"
            >
              <ChevronRight size={15} />
            </button>
          </div>
        </div>
      </section>

      <p className="flex items-center justify-center gap-2 text-center text-xs text-slate-400">
        <BarChart3 size={13} /> All charts are interactive — hover for details.
      </p>
    </div>
  );
}
