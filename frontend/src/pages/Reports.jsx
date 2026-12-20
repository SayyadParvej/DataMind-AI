import useDatasetResource from "../hooks/useDatasetResource";
import { useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  FileText,
  LoaderCircle,
  RefreshCw,
  Trash2,
} from "lucide-react";

import {
  generateDatasetReport,
  getDatasetReportHistory,
  downloadDatasetReport,
  deleteDatasetReport,
} from "../services/api/reports";

import StateMessage from "../components/StateMessage";

const reportFormats = [
  {
    value: "pdf",
    label: "PDF Report",
    description:
      "Executive summary and formatted analytical report.",
    icon: FileText,
  },
  {
    value: "xlsx",
    label: "Excel Report",
    description:
      "Structured worksheets for further analysis.",
    icon: FileSpreadsheet,
  },
];

const reportOptions = [
  {
    key: "include_ai_insights",
    label: "AI Executive Insights",
    description:
      "AI-generated executive summary and key observations.",
  },
  {
    key: "include_recommendations",
    label: "Recommendations",
    description:
      "Prioritized business recommendations and actions.",
  },
  {
    key: "include_data_quality",
    label: "Data Quality",
    description:
      "Missing values, duplicates and quality findings.",
  },
  {
    key: "include_statistics",
    label: "Statistical Analysis",
    description:
      "Numerical statistics and distribution analysis.",
  },
  {
    key: "include_business_metrics",
    label: "Business Metrics",
    description:
      "Calculated business performance metrics.",
  },
];

const secondaryButtonClass =
  "inline-flex items-center justify-center gap-2 rounded-md border border-[var(--dm-border-strong)] bg-white px-4 py-2 text-sm font-medium text-[var(--dm-text-primary)] transition hover:bg-[var(--dm-surface-muted)] disabled:cursor-not-allowed disabled:opacity-50";

const primaryButtonClass =
  "inline-flex items-center justify-center gap-2 rounded-md bg-[var(--dm-brand)] px-5 py-2.5 text-sm font-medium text-white transition hover:bg-[var(--dm-brand-hover)] disabled:cursor-not-allowed disabled:opacity-50";

function formatDate(value) {
  if (!value) return "—";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return date.toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function formatFileSize(bytes) {
  if (
    bytes === null ||
    bytes === undefined ||
    !Number.isFinite(Number(bytes)) ||
    Number(bytes) < 0
  ) {
    return "—";
  }

  const size = Number(bytes);

  if (size < 1024) {
    return `${size} B`;
  }

  if (size < 1024 * 1024) {
    return `${(size / 1024).toFixed(1)} KB`;
  }

  if (size < 1024 * 1024 * 1024) {
    return `${(size / (1024 * 1024)).toFixed(2)} MB`;
  }

  return `${(size / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}

function getErrorMessage(error, fallback) {
  return (
    error?.userMessage ||
    error?.message ||
    fallback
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

      <div className="p-5">
        {children}
      </div>
    </section>
  );
}

function OptionToggle({
  label,
  description,
  checked,
  onChange,
  disabled,
}) {
  return (
    <label
      className={`flex items-start gap-3 rounded-md border border-[var(--dm-border)] p-4 transition ${
        disabled
          ? "cursor-not-allowed opacity-60"
          : "cursor-pointer hover:bg-[var(--dm-surface-muted)]"
      }`}
    >
      <input
        type="checkbox"
        checked={checked}
        disabled={disabled}
        onChange={(event) =>
          onChange(event.target.checked)
        }
        className="mt-0.5 h-4 w-4 rounded border-slate-300 accent-[var(--dm-brand)]"
      />

      <span>
        <span className="block text-sm font-medium text-[var(--dm-text-primary)]">
          {label}
        </span>

        <span className="mt-1 block text-xs leading-5 text-[var(--dm-text-muted)]">
          {description}
        </span>
      </span>
    </label>
  );
}

function FormatCard({
  format,
  selected,
  disabled,
  onSelect,
}) {
  const Icon = format.icon;

  return (
    <button
      type="button"
      disabled={disabled}
      aria-pressed={selected}
      onClick={() => onSelect(format.value)}
      className={`flex items-start gap-3 rounded-lg border p-4 text-left transition disabled:cursor-not-allowed disabled:opacity-60 ${
        selected
          ? "border-[var(--dm-brand)] bg-[var(--dm-surface-muted)] ring-1 ring-[var(--dm-brand)]"
          : "border-[var(--dm-border)] hover:bg-[var(--dm-surface-muted)]"
      }`}
    >
      <Icon
        size={22}
        className="mt-0.5 shrink-0 text-[var(--dm-brand)]"
      />

      <span className="flex-1">
        <span className="block text-sm font-semibold text-[var(--dm-text-primary)]">
          {format.label}
        </span>

        <span className="mt-1 block text-xs leading-5 text-[var(--dm-text-muted)]">
          {format.description}
        </span>
      </span>

      {selected && (
        <CheckCircle2
          size={17}
          className="shrink-0 text-[var(--dm-brand)]"
        />
      )}
    </button>
  );
}

function Notification({ type, message }) {
  if (!message) return null;

  const isError = type === "error";

  const Icon = isError
    ? AlertCircle
    : CheckCircle2;

  return (
    <div
      role={isError ? "alert" : "status"}
      className={`flex items-start gap-3 rounded-lg border p-4 ${
        isError
          ? "border-red-200 bg-red-50"
          : "border-emerald-200 bg-emerald-50"
      }`}
    >
      <Icon
        size={18}
        className={`mt-0.5 shrink-0 ${
          isError
            ? "text-red-600"
            : "text-emerald-600"
        }`}
      />

      <p
        className={`text-sm ${
          isError
            ? "text-red-700"
            : "text-emerald-700"
        }`}
      >
        {message}
      </p>
    </div>
  );
}

async function readHistory(
  id,
  options
) {
  const response =
    await getDatasetReportHistory(
      id,
      options
    );

  if (
    response?.success === false ||
    !Array.isArray(response?.reports)
  ) {
    throw new Error(
      "Unable to load report history."
    );
  }

  return response.reports;
}


export default function ReportsPage() {
  const datasetId = localStorage.getItem(
    "datamind_dataset_id"
  );

  const filename = localStorage.getItem(
    "datamind_filename"
  );

  const [format, setFormat] = useState("pdf");

  const [options, setOptions] = useState({
    include_ai_insights: true,
    include_recommendations: true,
    include_data_quality: true,
    include_statistics: true,
    include_business_metrics: true,
  });

  const [generating, setGenerating] =
    useState(false);

  const [activeDownload, setActiveDownload] =
    useState("");

  const [activeDelete, setActiveDelete] =
    useState("");

  const [error, setError] = useState("");

  const [successMessage, setSuccessMessage] =
    useState("");

  const operationInProgress =
    generating ||
    Boolean(activeDownload) ||
    Boolean(activeDelete);

  const {
    data: history = [],
    loading: loadingHistory,
    failure,
    refresh: loadHistory,
    updateData: setHistory,
  } = useDatasetResource(
    datasetId,
    readHistory
  );

  const historyError = failure
    ? getErrorMessage(
        failure,
        "Unable to load report history."
      )
    : "";

  // Update report configuration.
  function updateOption(key, value) {
    setOptions((current) => ({
      ...current,
      [key]: value,
    }));
  }

  // Generate a PDF or Excel report.
  async function handleGenerate() {
    if (operationInProgress || loadingHistory) {
      return;
    }

    if (!datasetId) {
      setError(
        "Please upload or select a dataset before generating a report."
      );
      return;
    }

    try {
      setGenerating(true);
      setError("");
      setSuccessMessage("");

      const response =
        await generateDatasetReport(datasetId, {
          format,
          ...options,
        });

      if (!response?.success) {
        throw new Error(
          "Report generation was unsuccessful."
        );
      }

      const generatedFormat =
        response.format || format;

      const formatLabel =
        generatedFormat === "xlsx"
          ? "Excel"
          : generatedFormat.toUpperCase();

      setSuccessMessage(
        `${formatLabel} report generated successfully.`
      );

      await loadHistory();
    } catch (err) {
      setError(
        getErrorMessage(
          err,
          "Unable to generate the report."
        )
      );
    } finally {
      setGenerating(false);
    }
  }

  // Download a previously generated report.
  async function handleDownload(report) {
    if (
      !datasetId ||
      operationInProgress ||
      loadingHistory
    ) {
      return;
    }

    let objectUrl = null;
    let downloadLink = null;

    try {
      setActiveDownload(report.report_id);
      setError("");
      setSuccessMessage("");

      const response =
        await downloadDatasetReport(
          datasetId,
          report.report_id
        );

      const mimeType =
        report.format === "pdf"
          ? "application/pdf"
          : "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";

      if (
        response?.data === null ||
        response?.data === undefined
      ) {
        throw new Error(
          "The server returned an empty report."
        );
      }

      const blob =
        response.data instanceof Blob
          ? response.data
          : new Blob([response.data], {
              type: mimeType,
            });

      if (blob.size === 0) {
        throw new Error(
          "The downloaded report is empty."
        );
      }

      objectUrl =
        window.URL.createObjectURL(blob);

      downloadLink =
        document.createElement("a");

      downloadLink.href = objectUrl;

      downloadLink.download =
        report.filename ||
        `datamind-report.${report.format}`;

      document.body.appendChild(downloadLink);

      downloadLink.click();

      setSuccessMessage(
        "Report download started."
      );
    } catch (err) {
      setError(
        getErrorMessage(
          err,
          "Unable to download this report."
        )
      );
    } finally {
      if (downloadLink) {
        downloadLink.remove();
      }

      if (objectUrl) {
        const urlToRevoke = objectUrl;

        window.setTimeout(() => {
          window.URL.revokeObjectURL(
            urlToRevoke
          );
        }, 1000);
      }

      setActiveDownload("");
    }
  }

  // Delete a report from history.
  async function handleDelete(report) {
    if (
      !datasetId ||
      operationInProgress ||
      loadingHistory
    ) {
      return;
    }

    const confirmed = window.confirm(
      `Delete "${report.filename}"? This action cannot be undone.`
    );

    if (!confirmed) return;

    try {
      setActiveDelete(report.report_id);
      setError("");
      setSuccessMessage("");

      await deleteDatasetReport(
        datasetId,
        report.report_id
      );

      setHistory((current) =>
        current.filter(
          (item) =>
            item.report_id !== report.report_id
        )
      );

      setSuccessMessage(
        "Report deleted successfully."
      );
    } catch (err) {
      setError(
        getErrorMessage(
          err,
          "Unable to delete the report."
        )
      );
    } finally {
      setActiveDelete("");
    }
  }

  // No active dataset.
  if (!datasetId) {
    return (
      <StateMessage
        type="empty"
        title="No dataset selected"
        message="Upload or select a dataset before generating PDF or Excel reports."
      />
    );
  }

  return (
    <div className="mx-auto max-w-7xl space-y-7 pb-10">

      {/* Page Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2 text-xs text-[var(--dm-text-muted)]">
            <span>Workspace</span>
            <span>/</span>
            <span>Analytics</span>
            <span>/</span>

            <span className="text-[var(--dm-text-secondary)]">
              Reports
            </span>
          </div>

          <h1 className="mt-2 text-2xl font-semibold tracking-tight text-[var(--dm-text-primary)]">
            Reports
          </h1>

          <p className="mt-1 text-sm text-[var(--dm-text-secondary)]">
            Generate downloadable PDF and Excel
            reports with dataset analysis and
            business insights.
          </p>

          {filename && (
            <p className="mt-2 break-all text-xs text-[var(--dm-text-muted)]">
              Active dataset:{" "}
              <span className="font-medium">
                {filename}
              </span>
            </p>
          )}
        </div>

        <button
          type="button"
          onClick={() => loadHistory()}
          disabled={
            loadingHistory ||
            operationInProgress
          }
          className={secondaryButtonClass}
        >
          <RefreshCw
            size={15}
            className={
              loadingHistory
                ? "animate-spin"
                : ""
            }
          />

          Refresh history
        </button>
      </div>

      {/* Notifications */}
      <Notification
        type="error"
        message={error}
      />

      <Notification
        type="success"
        message={successMessage}
      />

      {/* Report Configuration */}
      <Section
        title="Generate a New Report"
        description="Choose your report format and the analytical sections to include."
      >
        <div className="space-y-6">

          {/* Report Format */}
          <div>
            <p className="mb-3 text-sm font-medium text-[var(--dm-text-primary)]">
              Report format
            </p>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              {reportFormats.map((item) => (
                <FormatCard
                  key={item.value}
                  format={item}
                  selected={
                    format === item.value
                  }
                  disabled={
                    operationInProgress
                  }
                  onSelect={setFormat}
                />
              ))}
            </div>
          </div>

          {/* Report Contents */}
          <div>
            <p className="mb-3 text-sm font-medium text-[var(--dm-text-primary)]">
              Report contents
            </p>

            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {reportOptions.map((option) => (
                <OptionToggle
                  key={option.key}
                  label={option.label}
                  description={
                    option.description
                  }
                  checked={
                    options[option.key]
                  }
                  disabled={
                    operationInProgress
                  }
                  onChange={(value) =>
                    updateOption(
                      option.key,
                      value
                    )
                  }
                />
              ))}
            </div>
          </div>

          {/* Report Generation Progress */}
          {generating && (
            <div
              role="status"
              className="flex items-start gap-3 rounded-lg border border-[var(--dm-border)] bg-[var(--dm-surface-muted)] p-4"
            >
              <LoaderCircle
                size={19}
                className="mt-0.5 shrink-0 animate-spin text-[var(--dm-brand)]"
              />

              <div>
                <p className="text-sm font-medium text-[var(--dm-text-primary)]">
                  Generating your report
                </p>

                <p className="mt-1 text-xs leading-5 text-[var(--dm-text-muted)]">
                  {options.include_ai_insights ||
                  options.include_recommendations
                    ? "Preparing dataset analysis, AI insights and report contents. This may take some time."
                    : "Preparing dataset analysis and formatting your report."}
                </p>
              </div>
            </div>
          )}

          {/* Generate Button */}
          <div className="flex flex-col gap-3 border-t border-[var(--dm-border)] pt-5 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-xs leading-5 text-[var(--dm-text-muted)]">
              Reports are generated from your
              selected dataset. Original data
              remains unchanged.
            </p>

            <button
              type="button"
              onClick={handleGenerate}
              disabled={
                operationInProgress ||
                loadingHistory
              }
              className={primaryButtonClass}
            >
              {generating ? (
                <>
                  <LoaderCircle
                    size={16}
                    className="animate-spin"
                  />

                  Generating report...
                </>
              ) : (
                <>
                  {format === "pdf" ? (
                    <FileText size={16} />
                  ) : (
                    <FileSpreadsheet size={16} />
                  )}

                  Generate{" "}
                  {format === "pdf"
                    ? "PDF"
                    : "Excel"}{" "}
                  Report
                </>
              )}
            </button>
          </div>
        </div>
      </Section>

      {/* Report History */}
      <Section
        title="Report History"
        description="Previously generated reports for the selected dataset."
      >
        {loadingHistory ? (
          <StateMessage
            type="loading"
            title="Loading report history"
            message="Retrieving previously generated reports for the selected dataset."
          />
        ) : historyError ? (
          <StateMessage
            type="error"
            title="Unable to load report history"
            message={historyError}
            onRetry={() => loadHistory()}
            actionLabel="Retry"
          />
        ) : !history.length ? (
          <StateMessage
            type="empty"
            title="No reports generated yet"
            message="Generate your first PDF or Excel report using the configuration above."
          />
        ) : (
          <div className="space-y-4">

            {/* History Summary */}
            <div className="flex items-center justify-between">
              <p className="text-xs text-[var(--dm-text-muted)]">
                {history.length.toLocaleString(
                  "en-IN"
                )}{" "}
                {history.length === 1
                  ? "report"
                  : "reports"}{" "}
                available
              </p>
            </div>

            {/* History Table */}
            <div className="overflow-x-auto">
              <table className="w-full min-w-[750px] text-left text-sm">
                <thead>
                  <tr className="border-b border-[var(--dm-border)] text-xs text-[var(--dm-text-muted)]">
                    <th className="px-3 py-3 font-medium">
                      Report
                    </th>

                    <th className="px-3 py-3 font-medium">
                      Format
                    </th>

                    <th className="px-3 py-3 font-medium">
                      File Size
                    </th>

                    <th className="px-3 py-3 font-medium">
                      Generated
                    </th>

                    <th className="px-3 py-3 text-right font-medium">
                      Actions
                    </th>
                  </tr>
                </thead>

                <tbody>
                  {history.map((report) => {
                    const ReportIcon =
                      report.format === "pdf"
                        ? FileText
                        : FileSpreadsheet;

                    const isDownloading =
                      activeDownload ===
                      report.report_id;

                    const isDeleting =
                      activeDelete ===
                      report.report_id;

                    return (
                      <tr
                        key={report.report_id}
                        className="border-b border-[var(--dm-border)] transition last:border-0 hover:bg-[var(--dm-surface-muted)]"
                      >
                        {/* Report Name */}
                        <td className="px-3 py-4">
                          <div className="flex items-center gap-3">
                            <ReportIcon
                              size={19}
                              className="shrink-0 text-[var(--dm-brand)]"
                            />

                            <span className="max-w-[300px] break-all font-medium text-[var(--dm-text-primary)]">
                              {report.filename}
                            </span>
                          </div>
                        </td>

                        {/* Format */}
                        <td className="px-3 py-4">
                          <span className="rounded-md bg-slate-100 px-2 py-1 text-xs font-medium uppercase text-slate-700">
                            {report.format}
                          </span>
                        </td>

                        {/* File Size */}
                        <td className="whitespace-nowrap px-3 py-4 text-[var(--dm-text-secondary)]">
                          {formatFileSize(
                            report.file_size
                          )}
                        </td>

                        {/* Generated Date */}
                        <td className="whitespace-nowrap px-3 py-4 text-xs text-[var(--dm-text-secondary)]">
                          {formatDate(
                            report.created_at
                          )}
                        </td>

                        {/* Report Actions */}
                        <td className="px-3 py-4">
                          <div className="flex items-center justify-end gap-2">

                            {/* Download */}
                            <button
                              type="button"
                              onClick={() =>
                                handleDownload(
                                  report
                                )
                              }
                              disabled={
                                operationInProgress ||
                                loadingHistory
                              }
                              title="Download report"
                              aria-label={`Download ${report.filename}`}
                              className="inline-flex items-center gap-1.5 rounded-md border border-[var(--dm-border)] px-3 py-2 text-xs font-medium text-[var(--dm-text-primary)] transition hover:bg-white disabled:cursor-not-allowed disabled:opacity-50"
                            >
                              {isDownloading ? (
                                <LoaderCircle
                                  size={14}
                                  className="animate-spin"
                                />
                              ) : (
                                <Download
                                  size={14}
                                />
                              )}

                              {isDownloading
                                ? "Downloading..."
                                : "Download"}
                            </button>

                            {/* Delete */}
                            <button
                              type="button"
                              onClick={() =>
                                handleDelete(
                                  report
                                )
                              }
                              disabled={
                                operationInProgress ||
                                loadingHistory
                              }
                              title="Delete report"
                              aria-label={`Delete ${report.filename}`}
                              className="inline-flex items-center justify-center rounded-md border border-[var(--dm-border)] p-2 text-[var(--dm-text-secondary)] transition hover:border-red-200 hover:bg-red-50 hover:text-red-600 disabled:cursor-not-allowed disabled:opacity-50"
                            >
                              {isDeleting ? (
                                <LoaderCircle
                                  size={14}
                                  className="animate-spin"
                                />
                              ) : (
                                <Trash2
                                  size={14}
                                />
                              )}
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </Section>
    </div>
  );
}