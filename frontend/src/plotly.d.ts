declare module "plotly.js-basic-dist-min" {
  import * as Plotly from "plotly.js";
  export default Plotly;
}

declare module "react-plotly.js/factory" {
  import * as React from "react";
  import Plotly from "plotly.js-basic-dist-min";

  export interface Figure {
    data: Plotly.Data[];
    layout: Partial<Plotly.Layout>;
    frames?: unknown[];
  }

  interface PlotParams {
    data: Plotly.Data[];
    layout?: Partial<Plotly.Layout>;
    frames?: unknown[];
    config?: Partial<Plotly.Config>;
    style?: React.CSSProperties;
    className?: string;
    useResizeHandler?: boolean;
    onInitialized?: (figure: Figure, graphDiv: HTMLElement) => void;
    onError?: (err: Error) => void;
  }

  export default function createPlotlyComponent(
    plotly: typeof Plotly
  ): React.ComponentType<PlotParams>;
}
