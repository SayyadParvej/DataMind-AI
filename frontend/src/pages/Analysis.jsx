import useDatasetResource from "../hooks/useDatasetResource";

import {
  Activity,
  AlertCircle,
  CalendarDays,
  CheckCircle2,
  Database,
  RefreshCw,
  Table2,
} from "lucide-react";

import { getDatasetAnalysis } from "../services/api/analysis";
import VisualizationSection from "../components/visualizations/VisualizationSection";
import StateMessage from "../components/StateMessage";

function SummaryCard({ label, value, icon: Icon }) {
  return (
    <div className="rounded-lg border border-[var(--dm-border)] bg-white p-5 shadow-[var(--dm-shadow-sm)]">
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium text-[var(--dm-text-secondary)]">
          {label}
        </p>
        <Icon size={18} className="text-[var(--dm-brand)]" />
      </div>
      <p className="mt-4 text-2xl font-semibold text-[var(--dm-text-primary)]">
        {value ?? "—"}
      </p>
    </div>
  );
}

function Section({ title, description, children }) {
  return (
    <section className="rounded-lg border border-[var(--dm-border)] bg-white shadow-[var(--dm-shadow-sm)]">
      <div className="border-b border-[var(--dm-border)] px-5 py-4">
        <h2 className="text-sm font-semibold text-[var(--dm-text-primary)]">
          {title}
        </h2>
        {description && (
          <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
            {description}
          </p>
        )}
      </div>
      <div className="p-5">{children}</div>
    </section>
  );
}

function EmptyState({ message }) {
  return (
    <p className="py-6 text-center text-sm text-[var(--dm-text-muted)]">
      {message}
    </p>
  );
}

function formatNumber(value) {
  if (value === null || value === undefined) return "—";
  if (typeof value !== "number") return value;
  return value.toLocaleString("en-IN", {
    maximumFractionDigits: 2,
  });
}

async function readAnalysis(
  id,
  options
) {
  const response = await getDatasetAnalysis(
    id,
    options
  );

  if (
    !response?.success ||
    !response.analysis
  ) {
    throw new Error(
      "Analysis could not be completed."
    );
  }

  return response.analysis;
}


export default function AnalysisPage() {
  const datasetId = localStorage.getItem("datamind_dataset_id");
  const filename = localStorage.getItem("datamind_filename");

  const {
    data: analysis,
    loading,
    failure,
    refresh: loadAnalysis,
  } = useDatasetResource(
    datasetId,
    readAnalysis
  );

  const detail =
    failure?.response?.data?.detail;

  const error = failure
    ? failure.userMessage ||
      (typeof detail === "string" && detail) ||
      failure.message ||
      "Analysis could not be completed."
    : "";

  if (loading) {
    return (
      <StateMessage
        type="loading"
        title="Analyzing your dataset"
        message="Preparing statistical insights. This may take a moment."
      />
    );
  }

  if (error) {
    return (
      <StateMessage
        type="error"
        title="Unable to load analysis"
        message={error}
        onRetry={() => loadAnalysis()}
        actionLabel="Retry analysis"
      />
    );
  }

  if (!analysis) {
    return (
      <StateMessage
        type="empty"
        title="No analysis available"
        message="Select a dataset or upload one to get started."
      />
    );
  }

  const summary = analysis.dataset_summary || {};
  const columnTypes = analysis.column_types || {};
  const statistics = analysis.statistics || {};
  const outliers = analysis.outliers || {};
  const correlations = analysis.correlations || {};
  const findings = analysis.findings || [];
  const datetimeAnalysis = analysis.datetime_analysis || {};

  const numericalColumns = columnTypes.numerical || [];
  const categoricalColumns = columnTypes.categorical || [];
  const datetimeColumns = columnTypes.datetime || [];

  return (
    <div className="mx-auto max-w-7xl space-y-7">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2 text-xs text-[var(--dm-text-muted)]">
            <span>Workspace</span>
            <span>/</span>
            <span>Analytics</span>
            <span>/</span>
            <span className="text-[var(--dm-text-secondary)]">
              Analysis
            </span>
          </div>

          <h1 className="mt-2 text-2xl font-semibold tracking-tight text-[var(--dm-text-primary)]">
            Dataset Analysis
          </h1>

          <p className="mt-1 text-sm text-[var(--dm-text-secondary)]">
            Statistical overview and automated data findings.
          </p>

          {filename && (
            <p className="mt-2 text-xs text-[var(--dm-text-muted)]">
              Dataset: {filename}
            </p>
          )}
        </div>

        <button
          onClick={() => loadAnalysis()}
          disabled={loading}
          className="inline-flex items-center justify-center gap-2 rounded-md border border-[var(--dm-border-strong)] bg-white px-4 py-2 text-sm font-medium text-[var(--dm-text-primary)] hover:bg-[var(--dm-surface-muted)] disabled:opacity-50"
        >
          <RefreshCw size={15} />
          Refresh analysis
        </button>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <SummaryCard
          label="Total Rows"
          value={formatNumber(summary.total_rows)}
          icon={Database}
        />
        <SummaryCard
          label="Total Columns"
          value={formatNumber(summary.total_columns)}
          icon={Table2}
        />
        <SummaryCard
          label="Duplicate Rows"
          value={formatNumber(summary.duplicate_rows)}
          icon={Activity}
        />
        <SummaryCard
          label="Missing Values"
          value={formatNumber(summary.missing_values)}
          icon={AlertCircle}
        />
      </div>

      <Section
        title="Column Classification"
        description="Automatically detected data types in your dataset."
      >
        <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
          {[
            ["Numerical", numericalColumns],
            ["Categorical", categoricalColumns],
            ["Datetime", datetimeColumns],
          ].map(([label, columns]) => (
            <div key={label}>
              <div className="mb-3 flex items-center justify-between">
                <h3 className="text-sm font-medium text-[var(--dm-text-primary)]">
                  {label}
                </h3>
                <span className="rounded-md bg-[var(--dm-surface-muted)] px-2 py-1 text-xs text-[var(--dm-text-secondary)]">
                  {columns.length}
                </span>
              </div>

              {columns.length ? (
                <div className="flex flex-wrap gap-2">
                  {columns.map((column) => (
                    <span
                      key={column}
                      className="rounded-md border border-[var(--dm-border)] px-2.5 py-1.5 text-xs text-[var(--dm-text-secondary)]"
                    >
                      {column}
                    </span>
                  ))}
                </div>
              ) : (
                <EmptyState message="No columns detected." />
              )}
            </div>
          ))}
        </div>
      </Section>

      <Section
        title="Descriptive Statistics"
        description="Statistical measures for numerical columns."
      >
        {numericalColumns.length ? (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[850px] text-left text-sm">
              <thead>
                <tr className="border-b border-[var(--dm-border)] text-xs text-[var(--dm-text-muted)]">
                  {[
                    "Column",
                    "Count",
                    "Mean",
                    "Median",
                    "Std. Dev.",
                    "Minimum",
                    "Maximum",
                    "Q1",
                    "Q3",
                  ].map((heading) => (
                    <th key={heading} className="px-3 py-3 font-medium">
                      {heading}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {numericalColumns.map((column) => {
                  const item = statistics[column] || {};
                  return (
                    <tr
                      key={column}
                      className="border-b border-[var(--dm-border)] last:border-0"
                    >
                      <td className="px-3 py-3 font-medium text-[var(--dm-text-primary)]">
                        {column}
                      </td>
                      {[
                        item.count,
                        item.mean,
                        item.median,
                        item.std_dev,
                        item.minimum,
                        item.maximum,
                        item.q1,
                        item.q3,
                      ].map((value, index) => (
                        <td
                          key={index}
                          className="px-3 py-3 text-[var(--dm-text-secondary)]"
                        >
                          {formatNumber(value)}
                        </td>
                      ))}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState message="No numerical columns available." />
        )}
      </Section>

      <Section
        title="Outlier Analysis"
        description="Potential outliers identified using the IQR method."
      >
        {numericalColumns.length ? (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[600px] text-left text-sm">
              <thead>
                <tr className="border-b border-[var(--dm-border)] text-xs text-[var(--dm-text-muted)]">
                  <th className="px-3 py-3 font-medium">Column</th>
                  <th className="px-3 py-3 font-medium">Outlier Count</th>
                  <th className="px-3 py-3 font-medium">Percentage</th>
                  <th className="px-3 py-3 font-medium">Lower Bound</th>
                  <th className="px-3 py-3 font-medium">Upper Bound</th>
                </tr>
              </thead>
              <tbody>
                {numericalColumns.map((column) => {
                  const item = outliers[column] || {};
                  return (
                    <tr
                      key={column}
                      className="border-b border-[var(--dm-border)] last:border-0"
                    >
                      <td className="px-3 py-3 font-medium text-[var(--dm-text-primary)]">
                        {column}
                      </td>
                      <td className="px-3 py-3 text-[var(--dm-text-secondary)]">
                        {formatNumber(item.outlier_count)}
                      </td>
                      <td className="px-3 py-3 text-[var(--dm-text-secondary)]">
                        {formatNumber(item.outlier_percentage)}%
                      </td>
                      <td className="px-3 py-3 text-[var(--dm-text-secondary)]">
                        {formatNumber(item.lower_bound)}
                      </td>
                      <td className="px-3 py-3 text-[var(--dm-text-secondary)]">
                        {formatNumber(item.upper_bound)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState message="No numerical columns available." />
        )}
      </Section>

      <Section
        title="Strong Relationships"
        description="Relationships detected between numerical variables."
      >
        {correlations.strong_relationships?.length ? (
          <div className="space-y-3">
            {correlations.strong_relationships.map((item, index) => (
              <div
                key={`${item.column_1}-${item.column_2}-${index}`}
                className="flex flex-col justify-between gap-2 rounded-md border border-[var(--dm-border)] p-4 sm:flex-row sm:items-center"
              >
                <div>
                  <p className="text-sm font-medium text-[var(--dm-text-primary)]">
                    {item.column_1} and {item.column_2}
                  </p>
                  <p className="mt-1 text-xs capitalize text-[var(--dm-text-muted)]">
                    {item.relationship} relationship
                  </p>
                </div>
                <div className="text-sm font-semibold text-[var(--dm-brand)]">
                  Pearson: {formatNumber(item.pearson)}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <EmptyState message="No strong relationships detected." />
        )}
      </Section>

      <Section
        title="Automatic Findings"
        description="Observations generated from the analysis engine."
      >
        {findings.length ? (
          <div className="space-y-3">
            {findings.map((finding, index) => (
              <div
                key={index}
                className="flex items-start gap-3 rounded-md border border-[var(--dm-border)] p-4"
              >
                <CheckCircle2
                  size={18}
                  className="mt-0.5 shrink-0 text-[var(--dm-success)]"
                />
                <div>
                  <p className="text-sm text-[var(--dm-text-primary)]">
                    {finding.message}
                  </p>
                  <p className="mt-1 text-xs capitalize text-[var(--dm-text-muted)]">
                    {finding.type} · {finding.severity}
                  </p>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <EmptyState message="No automatic findings available." />
        )}
      </Section>

      <Section
        title="Datetime Analysis"
        description="Date coverage detected in datetime columns."
      >
        {Object.keys(datetimeAnalysis).length ? (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {Object.entries(datetimeAnalysis).map(([column, item]) => (
              <div
                key={column}
                className="rounded-md border border-[var(--dm-border)] p-4"
              >
                <div className="mb-3 flex items-center gap-2">
                  <CalendarDays
                    size={17}
                    className="text-[var(--dm-brand)]"
                  />
                  <p className="text-sm font-medium text-[var(--dm-text-primary)]">
                    {column}
                  </p>
                </div>
                <div className="space-y-2 text-xs text-[var(--dm-text-secondary)]">
                  <p>Earliest: {item.earliest || "—"}</p>
                  <p>Latest: {item.latest || "—"}</p>
                  <p>Valid dates: {formatNumber(item.valid_dates)}</p>
                  <p>Unique dates: {formatNumber(item.unique_dates)}</p>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <EmptyState message="No datetime columns detected." />
        )}
      </Section>

      <VisualizationSection />
    </div>
  );
}
