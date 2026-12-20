import { memo, useMemo } from "react";

import Plot from "../../lib/plotly";

const BRAND_COLOR = "#315E91";

const CHART_CONFIG = {
  responsive: true,

  displaylogo: false,

  displayModeBar: true,

  modeBarButtonsToRemove: [
    "lasso2d",
    "select2d",
  ],
};

const CHART_STYLE = {
  width: "100%",
  height: "100%",
};

function ChartCard({ chart }) {
  // Prepare chart traces only when
  // the chart data changes.
  const chartData = useMemo(() => {
    if (!Array.isArray(chart?.data)) {
      return [];
    }

    return chart.data.map((trace) => {
      const updatedTrace = {
        ...trace,
      };

      if (chart.chart_type === "line") {
        updatedTrace.line = {
          ...trace.line,
          color: BRAND_COLOR,
        };

        updatedTrace.marker = {
          ...trace.marker,
          color: BRAND_COLOR,
        };
      }

      if (
        chart.chart_type === "bar" ||
        chart.chart_type === "histogram"
      ) {
        updatedTrace.marker = {
          ...trace.marker,
          color: BRAND_COLOR,
        };
      }

      return updatedTrace;
    });
  }, [chart]);

  // Avoid rebuilding the Plotly layout
  // during unrelated React renders.
  const chartLayout = useMemo(() => {
    const sourceLayout =
      chart?.layout || {};

    return {
      autosize: true,

      height: 340,

      paper_bgcolor: "rgba(0,0,0,0)",

      plot_bgcolor: "rgba(0,0,0,0)",

      showlegend: false,

      ...sourceLayout,

      margin: {
        l: 55,
        r: 25,
        t: 25,
        b: 55,

        ...sourceLayout.margin,
      },

      font: {
        family: "Inter, sans-serif",

        size: 12,

        color: "#667085",

        ...sourceLayout.font,
      },

      xaxis: {
        automargin: true,

        gridcolor: "#EAECF0",

        zerolinecolor: "#EAECF0",

        ...sourceLayout.xaxis,
      },

      yaxis: {
        automargin: true,

        gridcolor: "#EAECF0",

        zerolinecolor: "#EAECF0",

        ...sourceLayout.yaxis,
      },
    };
  }, [chart]);

  if (
    !chart ||
    !Array.isArray(chart.data) ||
    chartData.length === 0
  ) {
    return null;
  }

  return (
    <article className="min-w-0 overflow-hidden rounded-lg border border-[var(--dm-border)] bg-white shadow-[var(--dm-shadow-sm)]">

      {/* Chart header */}
      <div className="border-b border-[var(--dm-border)] px-5 py-4">
        <h3 className="text-sm font-semibold text-[var(--dm-text-primary)]">
          {chart.title || "Data visualization"}
        </h3>

        {chart.description && (
          <p className="mt-1 text-xs leading-5 text-[var(--dm-text-muted)]">
            {chart.description}
          </p>
        )}
      </div>

      {/* Interactive Plotly chart */}
      <div className="min-w-0 w-full p-3 sm:p-4">
        <Plot
          data={chartData}
          layout={chartLayout}
          config={CHART_CONFIG}
          useResizeHandler
          style={CHART_STYLE}
        />
      </div>

      {/* Chart recommendation explanation */}
      {chart.reason && (
        <div className="border-t border-[var(--dm-border)] px-5 py-3">
          <p className="text-xs leading-5 text-[var(--dm-text-muted)]">
            <span className="font-medium text-[var(--dm-text-secondary)]">
              Why this chart:
            </span>{" "}
            {chart.reason}
          </p>
        </div>
      )}
    </article>
  );
}

export default memo(ChartCard);