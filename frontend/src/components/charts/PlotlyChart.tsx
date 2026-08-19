import { useMemo } from "react";
import createPlotlyComponent from "react-plotly.js/factory";
import PlotlyLib from "plotly.js-basic-dist-min";
import type { PlotlyFigure } from "@/lib/types";
import { useDarkMode } from "@/hooks/useDarkMode";

const Plot = createPlotlyComponent(PlotlyLib);

interface PlotlyChartProps {
  figure?: PlotlyFigure;
  className?: string;
  height?: number | string;
  loading?: boolean;
}

function themedLayout(fig: PlotlyFigure, dark: boolean): Plotly.Layout {
  const base = fig.layout ?? {};
  const grid = dark ? "rgba(255,255,255,0.09)" : "rgba(15,23,42,0.10)";
  const line = dark ? "rgba(255,255,255,0.18)" : "rgba(15,23,42,0.16)";
  const text = dark ? "#cbd5e1" : "#334155";
  const tick = dark ? "#94a3b8" : "#64748b";

  const axisStyle = {
    gridcolor: grid,
    zerolinecolor: line,
    tickfont: { color: tick },
    title: { ...(base.xaxis as any)?.title, font: { color: text } },
  };

  return {
    ...base,
    font: { ...(base.font as object), color: text },
    xaxis: { ...(base.xaxis as object), ...axisStyle },
    yaxis: { ...(base.yaxis as object), ...axisStyle },
    title: {
      ...(base.title as object),
      font: { ...(base.title as any)?.font, color: dark ? "#f1f5f9" : "#0f172a" },
    },
  } as Plotly.Layout;
}

export default function PlotlyChart({
  figure,
  className = "",
  height = 380,
  loading = false,
}: PlotlyChartProps) {
  const { dark } = useDarkMode();

  const layout = useMemo(
    () => (figure ? themedLayout(figure, dark) : undefined),
    [figure, dark]
  );

  if (loading) {
    return (
      <div className={`shimmer rounded-xl ${className}`} style={{ height }} />
    );
  }

  if (!figure) {
    return (
      <div
        className="flex items-center justify-center rounded-xl text-sm text-slate-400"
        style={{ height }}
      >
        No chart data available.
      </div>
    );
  }

  return (
    <div className={`w-full ${className}`} style={{ height }}>
      <Plot
        data={figure.data}
        layout={layout}
        style={{ width: "100%", height: "100%" }}
        config={{
          responsive: true,
          displaylogo: false,
          modeBarButtonsToRemove: ["lasso2d", "select2d"],
          toImageButtonOptions: {
            format: "png",
            filename: "suicides-india-chart",
            scale: 2,
          },
        }}
        useResizeHandler
      />
    </div>
  );
}
