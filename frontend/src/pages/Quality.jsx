import useDatasetResource from "../hooks/useDatasetResource";

import {
  AlertCircle,
  CheckCircle2,
  ClipboardCheck,
  Database,
  FileWarning,
  RefreshCw,
  ShieldCheck,
  Table2,
  TriangleAlert,
} from "lucide-react";

import { getDatasetQuality } from "../services/api/quality";
import StateMessage from "../components/StateMessage";

function formatNumber(value) {
  if (value === null || value === undefined) return "—";

  return Number(value).toLocaleString("en-IN", {
    maximumFractionDigits: 2,
  });
}

function MetricCard({ label, value, description, icon: Icon }) {
  return (
    <div className="rounded-lg border border-[var(--dm-border)] bg-white p-5 shadow-[var(--dm-shadow-sm)]">
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium text-[var(--dm-text-secondary)]">
          {label}
        </p>
        <Icon size={18} className="text-[var(--dm-brand)]" />
      </div>

      <p className="mt-4 text-2xl font-semibold text-[var(--dm-text-primary)]">
        {value}
      </p>

      {description && (
        <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
          {description}
        </p>
      )}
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

function StatusBadge({ active, activeLabel = "Yes", inactiveLabel = "No" }) {
  return (
    <span
      className={`inline-flex rounded-md px-2 py-1 text-xs font-medium ${
        active
          ? "bg-amber-50 text-amber-700"
          : "bg-slate-100 text-slate-600"
      }`}
    >
      {active ? activeLabel : inactiveLabel}
    </span>
  );
}

async function readQuality(
  id,
  options
) {
  const response = await getDatasetQuality(
    id,
    options
  );

  if (
    !response?.success ||
    !response.quality
  ) {
    throw new Error(
      "Data quality analysis could not be completed."
    );
  }

  return response.quality;
}


export default function QualityPage() {
  const datasetId = localStorage.getItem("datamind_dataset_id");
  const filename = localStorage.getItem("datamind_filename");

  const {
    data: report,
    loading,
    failure,
    refresh: loadQuality,
  } = useDatasetResource(
    datasetId,
    readQuality
  );

  const detail =
    failure?.response?.data?.detail;

  const error = failure
    ? failure.userMessage ||
      (typeof detail === "string" && detail) ||
      failure.message ||
      "Data quality analysis could not be completed."
    : "";

  if (loading) {
  return (
    <StateMessage
      type="loading"
      title="Analyzing data quality"
      message="Checking missing values, duplicates and data consistency."
    />
  );
}
  if (error) {
  return (
    <StateMessage
      type="error"
      title="Unable to load data quality report"
      message={error}
      onRetry={() => loadQuality()}
      actionLabel="Retry quality analysis"
    />
  );
}
  if (!report) {
  return (
    <StateMessage
      type="empty"
      title="No quality report available"
      message="Select a dataset or upload one to assess its data quality."
    />
  );
}

  const overview = report.overview || {};
  const columns = report.columns || [];
  const outliers = report.outliers || {};
  const constantColumns = report.constant_columns || [];

  const totalMissing = overview.total_missing_values ?? 0;
  const duplicateRows = overview.duplicate_rows ?? 0;
  const outlierColumns = overview.columns_with_outliers ?? 0;

  return (
    <div className="mx-auto max-w-7xl space-y-7">
      {/* Page Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2 text-xs text-[var(--dm-text-muted)]">
            <span>Workspace</span>
            <span>/</span>
            <span>Analytics</span>
            <span>/</span>
            <span className="text-[var(--dm-text-secondary)]">
              Data Quality
            </span>
          </div>

          <h1 className="mt-2 text-2xl font-semibold tracking-tight text-[var(--dm-text-primary)]">
            Data Quality
          </h1>

          <p className="mt-1 text-sm text-[var(--dm-text-secondary)]">
            Identify missing values, duplicates, inconsistencies and potential data issues.
          </p>

          {filename && (
            <p className="mt-2 text-xs text-[var(--dm-text-muted)]">
              Dataset: {filename}
            </p>
          )}
        </div>

        <button
          onClick={() => loadQuality()}
          className="inline-flex items-center justify-center gap-2 rounded-md border border-[var(--dm-border-strong)] bg-white px-4 py-2 text-sm font-medium text-[var(--dm-text-primary)] hover:bg-[var(--dm-surface-muted)]"
        >
          <RefreshCw size={15} />
          Refresh report
        </button>
      </div>

      {/* Overview Metrics */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          label="Total Rows"
          value={formatNumber(overview.total_rows)}
          description="Records in the dataset"
          icon={Database}
        />

        <MetricCard
          label="Missing Values"
          value={formatNumber(totalMissing)}
          description={`Empty: ${formatNumber(overview.total_empty_strings)} · NaN: ${formatNumber(overview.total_nan_values)}`}
          icon={FileWarning}
        />

        <MetricCard
          label="Duplicate Rows"
          value={formatNumber(duplicateRows)}
          description="Exact duplicate records"
          icon={CopyIcon}
        />

        <MetricCard
          label="Data Completeness"
          value={`${formatNumber(overview.data_completeness_percentage)}%`}
          description="Percentage of non-missing cells"
          icon={ShieldCheck}
        />
      </div>

      {/* Completeness */}
      <Section
        title="Dataset Completeness"
        description="Percentage of cells containing valid, non-missing values."
      >
        <div className="flex items-center justify-between gap-4">
          <div>
            <p className="text-3xl font-semibold text-[var(--dm-text-primary)]">
              {formatNumber(overview.data_completeness_percentage)}%
            </p>
            <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
              Overall completeness
            </p>
          </div>

          <div className="text-right">
            <p className="text-sm font-medium text-[var(--dm-text-primary)]">
              {formatNumber(
                (overview.total_cells ?? 0) - totalMissing
              )}
            </p>
            <p className="text-xs text-[var(--dm-text-muted)]">
              Valid cells
            </p>
          </div>
        </div>

        <div className="mt-5 h-3 overflow-hidden rounded-full bg-slate-100">
          <div
            className="h-full rounded-full bg-[var(--dm-brand)] transition-all"
            style={{
              width: `${Math.min(
                100,
                Math.max(
                  0,
                  overview.data_completeness_percentage ?? 0
                )
              )}%`,
            }}
          />
        </div>

        <div className="mt-3 flex justify-between text-xs text-[var(--dm-text-muted)]">
          <span>0% complete</span>
          <span>100% complete</span>
        </div>
      </Section>

      {/* Quality Summary */}
      <Section
        title="Quality Issues Summary"
        description="Potential issues identified across your dataset."
      >
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="rounded-md border border-[var(--dm-border)] p-4">
            <div className="flex items-center gap-2">
              <AlertCircle size={17} className="text-amber-600" />
              <p className="text-sm font-medium text-[var(--dm-text-primary)]">
                Missing Values
              </p>
            </div>
            <p className="mt-3 text-xl font-semibold text-[var(--dm-text-primary)]">
              {formatNumber(totalMissing)}
            </p>
          </div>

          <div className="rounded-md border border-[var(--dm-border)] p-4">
            <div className="flex items-center gap-2">
              <TriangleAlert size={17} className="text-amber-600" />
              <p className="text-sm font-medium text-[var(--dm-text-primary)]">
                Outlier Columns
              </p>
            </div>
            <p className="mt-3 text-xl font-semibold text-[var(--dm-text-primary)]">
              {formatNumber(outlierColumns)}
            </p>
          </div>

          <div className="rounded-md border border-[var(--dm-border)] p-4">
            <div className="flex items-center gap-2">
              <Table2 size={17} className="text-[var(--dm-brand)]" />
              <p className="text-sm font-medium text-[var(--dm-text-primary)]">
                Constant Columns
              </p>
            </div>
            <p className="mt-3 text-xl font-semibold text-[var(--dm-text-primary)]">
              {formatNumber(constantColumns.length)}
            </p>
          </div>
        </div>
      </Section>

      {/* Column Quality */}
      <Section
        title="Column Quality Report"
        description="Missing values, uniqueness, classification and constant-column detection."
      >
        {columns.length ? (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[950px] text-left text-sm">
              <thead>
                <tr className="border-b border-[var(--dm-border)] text-xs text-[var(--dm-text-muted)]">
                  {[
                    "Column",
                    "Classification",
                    "Missing",
                    "Missing %",
                    "Unique Values",
                    "Empty Strings",
                    "NaN",
                    "Constant",
                  ].map((heading) => (
                    <th
                      key={heading}
                      className="px-3 py-3 font-medium"
                    >
                      {heading}
                    </th>
                  ))}
                </tr>
              </thead>

              <tbody>
                {columns.map((column) => (
                  <tr
                    key={column.column_name}
                    className="border-b border-[var(--dm-border)] last:border-0"
                  >
                    <td className="px-3 py-3 font-medium text-[var(--dm-text-primary)]">
                      {column.column_name}
                    </td>

                    <td className="px-3 py-3 capitalize text-[var(--dm-text-secondary)]">
                      {(column.classification || "unknown").replaceAll(
                        "_",
                        " "
                      )}
                    </td>

                    <td className="px-3 py-3 text-[var(--dm-text-secondary)]">
                      {formatNumber(column.missing_count)}
                    </td>

                    <td className="px-3 py-3 text-[var(--dm-text-secondary)]">
                      {formatNumber(column.missing_percentage)}%
                    </td>

                    <td className="px-3 py-3 text-[var(--dm-text-secondary)]">
                      {formatNumber(column.unique_values)}
                    </td>

                    <td className="px-3 py-3 text-[var(--dm-text-secondary)]">
                      {formatNumber(column.empty_string_count)}
                    </td>

                    <td className="px-3 py-3 text-[var(--dm-text-secondary)]">
                      {formatNumber(column.nan_count)}
                    </td>

                    <td className="px-3 py-3">
                      <StatusBadge active={column.is_constant} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState message="No column quality information available." />
        )}
      </Section>

      {/* Outlier Details */}
      <Section
        title="Outlier Detection"
        description="Potential numerical outliers detected using the Interquartile Range (IQR) method."
      >
        {Object.keys(outliers).length ? (
          <div className="space-y-4">
            {Object.entries(outliers).map(([column, item]) => (
              <div
                key={column}
                className="rounded-md border border-[var(--dm-border)] p-4"
              >
                <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
                  <div>
                    <h3 className="text-sm font-semibold text-[var(--dm-text-primary)]">
                      {column}
                    </h3>

                    <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
                      {formatNumber(item.outlier_count)} potential outliers
                    </p>
                  </div>

                  <span className="text-sm font-medium text-[var(--dm-text-secondary)]">
                    {formatNumber(item.outlier_percentage)}%
                  </span>
                </div>

                <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div className="rounded-md bg-[var(--dm-surface-muted)] p-3">
                    <p className="text-xs text-[var(--dm-text-muted)]">
                      Lower Bound
                    </p>
                    <p className="mt-1 text-sm font-medium text-[var(--dm-text-primary)]">
                      {formatNumber(item.lower_bound)}
                    </p>
                  </div>

                  <div className="rounded-md bg-[var(--dm-surface-muted)] p-3">
                    <p className="text-xs text-[var(--dm-text-muted)]">
                      Upper Bound
                    </p>
                    <p className="mt-1 text-sm font-medium text-[var(--dm-text-primary)]">
                      {formatNumber(item.upper_bound)}
                    </p>
                  </div>
                </div>

                {item.outlier_values?.length > 0 && (
                  <div className="mt-4">
                    <p className="mb-2 text-xs font-medium text-[var(--dm-text-secondary)]">
                      Sample outlier values
                    </p>

                    <div className="flex flex-wrap gap-2">
                      {item.outlier_values.map((value, index) => (
                        <span
                          key={`${column}-${index}`}
                          className="rounded-md border border-[var(--dm-border)] px-2.5 py-1 text-xs text-[var(--dm-text-secondary)]"
                        >
                          {formatNumber(value)}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        ) : (
          <EmptyState message="No numerical outlier information available." />
        )}
      </Section>

      {/* Constant Columns */}
      <Section
        title="Constant Columns"
        description="Columns containing only one distinct non-missing value."
      >
        {constantColumns.length ? (
          <div className="flex flex-wrap gap-2">
            {constantColumns.map((column) => (
              <span
                key={column}
                className="rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-xs font-medium text-amber-800"
              >
                {column}
              </span>
            ))}
          </div>
        ) : (
          <div className="flex items-center gap-2 py-3">
            <CheckCircle2
              size={17}
              className="text-[var(--dm-success)]"
            />
            <p className="text-sm text-[var(--dm-text-secondary)]">
              No constant columns detected.
            </p>
          </div>
        )}
      </Section>

      {/* Next Phase */}
      <div className="rounded-lg border border-[var(--dm-border)] bg-white p-5 shadow-[var(--dm-shadow-sm)]">
        <div className="flex items-start gap-3">
          <ClipboardCheck
            size={20}
            className="mt-0.5 shrink-0 text-[var(--dm-brand)]"
          />

          <div>
            <h2 className="text-sm font-semibold text-[var(--dm-text-primary)]">
              Data quality assessment complete
            </h2>

            <p className="mt-1 text-sm text-[var(--dm-text-secondary)]">
              Review the detected issues before applying any cleaning operations.
              Your original dataset remains unchanged.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

function CopyIcon(props) {
  return <ClipboardCheck {...props} />;
}
