import {
  lazy,
  Suspense,
} from "react";

import useDatasetResource from "../../hooks/useDatasetResource";

import {
  BarChart3,
  RefreshCw,
} from "lucide-react";

import { getDatasetCharts } from "../../services/api/visualization";

import StateMessage from "../StateMessage";

// Load the Plotly rendering component
// only when charts are available.
const ChartCard = lazy(
  () => import("./ChartCard")
);

function ChartSkeleton() {
  return (
    <div
      aria-hidden="true"
      className="min-w-0 overflow-hidden rounded-lg border border-[var(--dm-border)] bg-white"
    >
      <div className="border-b border-[var(--dm-border)] px-5 py-4">
        <div className="h-4 w-40 max-w-full animate-pulse rounded bg-[var(--dm-surface-muted)]" />

        <div className="mt-3 h-3 w-56 max-w-full animate-pulse rounded bg-[var(--dm-surface-muted)]" />
      </div>

      <div className="flex h-[340px] items-end justify-around gap-4 p-8">
        {[45, 75, 55, 90, 65, 80].map(
          (height, index) => (
            <div
              key={index}
              className="w-full animate-pulse rounded-t bg-[var(--dm-surface-muted)]"
              style={{
                height: `${height}%`,
              }}
            />
          )
        )}
      </div>
    </div>
  );
}

function ChartsLoading({ count }) {
  const skeletonCount = Math.min(
    Math.max(count, 1),
    4
  );

  return (
    <div
      role="status"
      aria-label="Loading interactive chart renderer"
      className="space-y-4"
    >
      <p className="text-xs text-[var(--dm-text-muted)]">
        Preparing interactive chart renderer...
      </p>

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
        {Array.from(
          { length: skeletonCount },
          (_, index) => (
            <ChartSkeleton key={index} />
          )
        )}
      </div>
    </div>
  );
}

async function readCharts(
  datasetId,
  options
) {
  const response = await getDatasetCharts(
    datasetId,
    options
  );

  if (
    !response?.success ||
    !Array.isArray(response.charts)
  ) {
    throw new Error(
      "Unable to generate visualizations."
    );
  }

  return response.charts;
}


export default function VisualizationSection() {
  const datasetId =
    localStorage.getItem(
      "datamind_dataset_id"
    );

  const {
    data: charts = [],
    loading,
    failure,
    refresh: handleRefresh,
  } = useDatasetResource(
    datasetId,
    readCharts
  );

  const error = failure
    ? failure.userMessage ||
      failure.message ||
      "Unable to load visualizations."
    : "";

  return (
    <section
      aria-labelledby="visualizations-heading"
      className="space-y-5"
    >

      {/* Section header */}
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2">
            <BarChart3
              size={19}
              aria-hidden="true"
              className="text-[var(--dm-brand)]"
            />

            <h2
              id="visualizations-heading"
              className="text-lg font-semibold text-[var(--dm-text-primary)]"
            >
              Data Visualizations
            </h2>
          </div>

          <p className="mt-1 text-sm text-[var(--dm-text-secondary)]">
            Interactive charts automatically
            generated from your dataset.
          </p>
        </div>

        {datasetId && !error && (
          <button
            type="button"
            disabled={loading}
            onClick={handleRefresh}
            className="inline-flex items-center justify-center gap-2 rounded-md border border-[var(--dm-border)] bg-white px-3 py-2 text-sm font-medium text-[var(--dm-text-primary)] transition-colors hover:bg-[var(--dm-surface-muted)] disabled:cursor-not-allowed disabled:opacity-50"
          >
            <RefreshCw
              size={14}
              aria-hidden="true"
              className={
                loading
                  ? "animate-spin"
                  : ""
              }
            />

            {loading
              ? "Generating charts..."
              : "Refresh charts"}
          </button>
        )}
      </div>

      {/* No dataset selected */}
      {!datasetId && (
        <StateMessage
          type="empty"
          title="No dataset selected"
          message="Upload or select a dataset to generate interactive visualizations."
        />
      )}

      {/* Chart generation loading state */}
      {datasetId && loading && (
        <StateMessage
          type="loading"
          title="Generating visualizations"
          message="Analyzing your dataset and preparing suitable interactive charts."
        />
      )}

      {/* Error state */}
      {datasetId &&
        !loading &&
        error && (
          <StateMessage
            type="error"
            title="Unable to load visualizations"
            message={error}
            onRetry={handleRefresh}
          />
        )}

      {/* Empty visualization result */}
      {datasetId &&
        !loading &&
        !error &&
        charts.length === 0 && (
          <StateMessage
            type="empty"
            title="No visualizations available"
            message="The selected dataset does not currently contain suitable data for automatic chart generation."
          />
        )}

      {/* Interactive visualizations */}
      {datasetId &&
        !loading &&
        !error &&
        charts.length > 0 && (
          <>
            <p className="text-xs text-[var(--dm-text-muted)]">
              {charts.length}{" "}
              {charts.length === 1
                ? "visualization"
                : "visualizations"}{" "}
              generated successfully
            </p>

            <Suspense
              fallback={
                <ChartsLoading
                  count={charts.length}
                />
              }
            >
              <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
                {charts.map(
                  (chart, index) => (
                    <ChartCard
                      key={
                        chart.chart_id ||
                        index
                      }
                      chart={chart}
                    />
                  )
                )}
              </div>
            </Suspense>
          </>
        )}
    </section>
  );
}