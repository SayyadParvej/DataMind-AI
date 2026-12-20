
import { useEffect, useMemo, useState } from "react";
import {
  Database,
  FileSpreadsheet,
  Rows3,
  Columns3,
  ChartNoAxesCombined,
  Upload,
  ArrowRight,
  RefreshCw,
  Activity,
  ShieldCheck,
  FileText,
  AlertCircle,
  CheckCircle2,
  LoaderCircle,
  Sparkles,
  Clock3,
  BarChart3,
  WandSparkles,
  Workflow,
} from "lucide-react";

import BackendStatus from "../components/BackendStatus";
import StatCard from "../components/dashboard/StatCard";

import { getDatasets } from "../services/api/datasets";
import { getDatasetQuality } from "../services/api/quality";
import { getDatasetCharts } from "../services/api/visualization";
import { getDatasetAnalysis } from "../services/api/analysis";
import { getDatasetReportHistory } from "../services/api/reports";

function formatNumber(value) {
  return Number(value || 0).toLocaleString("en-IN");
}

function formatDate(value) {
  if (!value) return "—";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "—";

  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

function formatFileSize(bytes) {
  const size = Number(bytes || 0);

  if (size < 1024) return `${size} B`;
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`;

  return `${(size / (1024 * 1024)).toFixed(2)} MB`;
}

function getErrorMessage(error, fallback) {
  return (
    error.userMessage ||
    error.response?.data?.detail ||
    error.message ||
    fallback
  );
}

function SectionHeader({ title, description, action }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 className="text-sm font-semibold text-[var(--dm-text-primary)]">
          {title}
        </h2>
        <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
          {description}
        </p>
      </div>

      {action}
    </div>
  );
}

function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="flex flex-col items-center justify-center px-5 py-10 text-center">
      <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-[var(--dm-surface-muted)] text-[var(--dm-text-secondary)]">
        <Icon size={21} strokeWidth={1.7} />
      </div>

      <h3 className="mt-3 text-sm font-semibold text-[var(--dm-text-primary)]">
        {title}
      </h3>

      <p className="mt-1 max-w-sm text-xs leading-5 text-[var(--dm-text-secondary)]">
        {description}
      </p>

      {action}
    </div>
  );
}

function QuickAction({ icon: Icon, title, description, href }) {
  return (
    <a
      href={href}
      className="group flex items-start gap-3 rounded-lg border border-[var(--dm-border)] bg-white p-4 transition-colors hover:border-[var(--dm-brand)] hover:bg-[var(--dm-surface-muted)]"
    >
      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[var(--dm-brand-subtle)] text-[var(--dm-brand)]">
        <Icon size={18} strokeWidth={1.8} />
      </div>

      <div className="min-w-0 flex-1">
        <p className="text-sm font-semibold text-[var(--dm-text-primary)]">
          {title}
        </p>
        <p className="mt-1 text-xs leading-5 text-[var(--dm-text-secondary)]">
          {description}
        </p>
      </div>

      <ArrowRight
        size={15}
        className="mt-1 shrink-0 text-[var(--dm-text-muted)] transition-transform group-hover:translate-x-1"
      />
    </a>
  );
}

export default function Dashboard() {
  const [datasets, setDatasets] = useState([]);
  const [selectedDataset, setSelectedDataset] = useState(null);

  const [quality, setQuality] = useState(null);
  const [charts, setCharts] = useState([]);
  const [analysis, setAnalysis] = useState(null);
  const [reports, setReports] = useState([]);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");
  const [analyticsError, setAnalyticsError] = useState("");

  const [listRequest, setListRequest] =
    useState({ refresh: false });


  // Handle explicit user refresh and retry actions.
  function loadDashboard(refresh = false) {
    if (refresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }

    setError("");
    setAnalyticsError("");

    setListRequest({ refresh });
  }


  // Retrieve data and ignore outdated responses.
  useEffect(() => {
    let active = true;

    const isRefresh = listRequest.refresh;

    async function fetchList() {
      try {
        const response = await getDatasets({ forceRefresh: isRefresh });
        if (!active) return;
        const datasetList = response.datasets || [];

        setDatasets(datasetList);

        if (datasetList.length === 0) {
          setSelectedDataset(null);
          setQuality(null);
          setCharts([]);
          setAnalysis(null);
          setReports([]);
          return;
        }

        const storedDatasetId = localStorage.getItem(
          "datamind_dataset_id"
        );

        const activeDataset =
          datasetList.find(
            (dataset) => dataset.dataset_id === storedDatasetId
          ) || datasetList[0];

        setSelectedDataset(activeDataset);

        const results = await Promise.allSettled([
          getDatasetQuality(activeDataset.dataset_id, {
            forceRefresh: isRefresh,
          }),
          getDatasetCharts(activeDataset.dataset_id, {
            forceRefresh: isRefresh,
          }),
          getDatasetAnalysis(activeDataset.dataset_id, {
            forceRefresh: isRefresh,
          }),
          getDatasetReportHistory(activeDataset.dataset_id, {
            forceRefresh: isRefresh,
          }),
        ]);
        if (!active) return;

        const [qualityResult, chartsResult, analysisResult, reportsResult] =
          results;

        if (qualityResult.status === "fulfilled") {
          setQuality(
            qualityResult.value.success
              ? qualityResult.value.quality
              : null
          );
        } else {
          setQuality(null);
        }

        if (chartsResult.status === "fulfilled") {
          setCharts(chartsResult.value.charts || []);
        } else {
          setCharts([]);
        }

        if (analysisResult.status === "fulfilled") {
          setAnalysis(
            analysisResult.value.success
              ? analysisResult.value.analysis
              : null
          );
        } else {
          setAnalysis(null);
        }

        if (reportsResult.status === "fulfilled") {
          setReports(reportsResult.value.reports || []);
        } else {
          setReports([]);
        }

        if (results.some((result) => result.status === "rejected")) {
          setAnalyticsError(
            "Some analytics sections could not be loaded. You can still use the available dashboard data."
          );
        }
      } catch (err) {
        if (!active) return;

        setError(
          getErrorMessage(
            err,
            "Unable to load dashboard data. Check your backend connection."
          )
        );
      } finally {
        if (active) {
          setLoading(false);
          setRefreshing(false);
        }
      }
    }

    fetchList();

    return () => {
      active = false;
    };
  }, [listRequest]);

  const totals = useMemo(() => {
    return datasets.reduce(
      (result, dataset) => ({
        rows: result.rows + Number(dataset.row_count || 0),
        columns: result.columns + Number(dataset.column_count || 0),
      }),
      { rows: 0, columns: 0 }
    );
  }, [datasets]);

  const recentDatasets = useMemo(() => {
    return [...datasets]
      .sort(
        (a, b) =>
          new Date(b.created_at || 0) - new Date(a.created_at || 0)
      )
      .slice(0, 5);
  }, [datasets]);

  const recentReports = useMemo(() => {
    return [...reports]
      .sort(
        (a, b) =>
          new Date(b.created_at || 0) - new Date(a.created_at || 0)
      )
      .slice(0, 4);
  }, [reports]);

  const findings = analysis?.findings || [];
  const overview = quality?.overview || {};

  const missingValues = overview.total_missing_values ?? 0;
  const duplicateRows = overview.duplicate_rows ?? 0;

  const hasQualityData = Boolean(quality);

  return (
    <div className="space-y-8">
      <BackendStatus />

      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-xs font-medium text-[var(--dm-text-muted)]">
            WORKSPACE OVERVIEW
          </p>

          <h1 className="mt-2 text-2xl font-semibold tracking-tight text-[var(--dm-text-primary)]">
            Dashboard
          </h1>

          <p className="mt-1 text-sm text-[var(--dm-text-secondary)]">
            Monitor your datasets, data quality and analytical activity.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => loadDashboard(true)}
            disabled={refreshing || loading}
            className="inline-flex items-center gap-2 rounded-md border border-[var(--dm-border)] bg-white px-3 py-2.5 text-sm font-medium text-[var(--dm-text-secondary)] transition-colors hover:bg-slate-50 disabled:opacity-60"
          >
            <RefreshCw
              size={15}
              className={refreshing ? "animate-spin" : ""}
            />
            Refresh
          </button>

          <a data-dm-dashboard-upload=""
            href="/upload"
            className="inline-flex items-center gap-2 rounded-md bg-[var(--dm-brand)] px-4 py-2.5 text-sm font-medium text-white transition-colors hover:bg-[var(--dm-brand-hover)]"
          >
            <Upload size={16} />
            Upload dataset
          </a>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          <AlertCircle size={17} />
          {error}
        </div>
      )}

      {analyticsError && !error && (
        <div className="flex items-center gap-2 rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
          <AlertCircle size={17} />
          {analyticsError}
        </div>
      )}

      {/* Workspace statistics */}
      <section>
        <SectionHeader
          title="Workspace overview"
          description="Combined statistics across your uploaded datasets."
        />

        <div className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatCard
            title="Total datasets"
            value={loading ? "—" : formatNumber(datasets.length)}
            description="Currently stored datasets"
            icon={Database}
          />

          <StatCard
            title="Total records"
            value={loading ? "—" : formatNumber(totals.rows)}
            description="Across all datasets"
            icon={Rows3}
          />

          <StatCard
            title="Total columns"
            value={loading ? "—" : formatNumber(totals.columns)}
            description="Across all datasets"
            icon={Columns3}
          />

          <StatCard
            title="Visualizations"
            value={loading ? "—" : formatNumber(charts.length)}
            description="For the selected dataset"
            icon={ChartNoAxesCombined}
          />
        </div>
      </section>

      {loading ? (
        <div className="flex items-center justify-center gap-2 rounded-xl border border-[var(--dm-border)] bg-white py-16 text-sm text-[var(--dm-text-secondary)]">
          <LoaderCircle size={18} className="animate-spin" />
          Loading your analytics workspace...
        </div>
      ) : datasets.length === 0 ? (
        <section className="rounded-xl border border-[var(--dm-border)] bg-white">
          <EmptyState
            icon={Database}
            title="Your workspace is ready"
            description="Upload your first CSV or Excel dataset to start exploring statistics, data quality and visualizations."
            action={
              <a data-dm-dashboard-upload=""
                href="/upload"
                className="mt-4 inline-flex items-center gap-2 rounded-md bg-[var(--dm-brand)] px-4 py-2.5 text-sm font-medium text-white hover:bg-[var(--dm-brand-hover)]"
              >
                <Upload size={15} />
                Upload your first dataset
              </a>
            }
          />
        </section>
      ) : (
        <>
          {/* Selected dataset */}
          <section className="rounded-xl border border-[var(--dm-border)] bg-white p-5 shadow-sm sm:p-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div className="flex min-w-0 items-center gap-3">
                <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-[var(--dm-brand-subtle)] text-[var(--dm-brand)]">
                  <FileSpreadsheet size={21} />
                </div>

                <div className="min-w-0">
                  <p className="text-xs text-[var(--dm-text-muted)]">
                    CURRENT DATASET
                  </p>

                  <h2 className="mt-1 truncate text-base font-semibold text-[var(--dm-text-primary)]">
                    {selectedDataset?.filename}
                  </h2>

                  <p className="mt-1 text-xs text-[var(--dm-text-secondary)]">
                    {formatNumber(selectedDataset?.row_count)} rows
                    <span className="mx-2">·</span>
                    {formatNumber(selectedDataset?.column_count)} columns
                  </p>
                </div>
              </div>

              <a
                href="/analysis"
                className="inline-flex items-center gap-2 text-sm font-medium text-[var(--dm-brand)] hover:text-[var(--dm-brand-hover)]"
              >
                Open analysis
                <ArrowRight size={15} />
              </a>
            </div>
          </section>

          {/* Quality overview */}
          <section>
            <SectionHeader
              title="Data quality overview"
              description="Quality indicators for your selected dataset."
              action={
                <a
                  href="/quality"
                  className="text-xs font-medium text-[var(--dm-brand)] hover:text-[var(--dm-brand-hover)]"
                >
                  View full report
                </a>
              }
            />

            <div className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              <div className="rounded-xl border border-[var(--dm-border)] bg-white p-5">
                <div className="flex items-center justify-between">
                  <p className="text-sm font-medium text-[var(--dm-text-secondary)]">
                    Missing values
                  </p>
                  <Activity size={18} className="text-[var(--dm-text-muted)]" />
                </div>

                <p className="mt-3 text-2xl font-semibold text-[var(--dm-text-primary)]">
                  {hasQualityData ? formatNumber(missingValues) : "—"}
                </p>

                <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
                  Total missing cells detected
                </p>
              </div>

              <div className="rounded-xl border border-[var(--dm-border)] bg-white p-5">
                <div className="flex items-center justify-between">
                  <p className="text-sm font-medium text-[var(--dm-text-secondary)]">
                    Duplicate rows
                  </p>
                  <FileSpreadsheet size={18} className="text-[var(--dm-text-muted)]" />
                </div>

                <p className="mt-3 text-2xl font-semibold text-[var(--dm-text-primary)]">
                  {hasQualityData ? formatNumber(duplicateRows) : "—"}
                </p>

                <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
                  Duplicate records identified
                </p>
              </div>

              <div className="rounded-xl border border-[var(--dm-border)] bg-white p-5">
                <div className="flex items-center justify-between">
                  <p className="text-sm font-medium text-[var(--dm-text-secondary)]">
                    Quality checks
                  </p>
                  <ShieldCheck size={18} className="text-[var(--dm-text-muted)]" />
                </div>

                <p className="mt-3 text-2xl font-semibold text-[var(--dm-text-primary)]">
                  {hasQualityData ? "Completed" : "—"}
                </p>

                <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
                  {hasQualityData
                    ? `${(quality.columns || []).length} columns assessed`
                    : "Quality data unavailable"}
                </p>
              </div>
            </div>
          </section>

          {/* Analytical findings */}
          <section className="overflow-hidden rounded-xl border border-[var(--dm-border)] bg-white">
            <div className="border-b border-[var(--dm-border)] px-5 py-4 sm:px-6">
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-2">
                  <Sparkles
                    size={17}
                    className="text-[var(--dm-brand)]"
                  />
                  <h2 className="text-sm font-semibold text-[var(--dm-text-primary)]">
                    Analytical findings
                  </h2>
                </div>

                <a
                  href="/analysis"
                  className="text-xs font-medium text-[var(--dm-brand)] hover:text-[var(--dm-brand-hover)]"
                >
                  View analysis
                </a>
              </div>

              <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
                Important observations identified by the analytics engine.
              </p>
            </div>

            {findings.length > 0 ? (
              <div className="divide-y divide-[var(--dm-border)]">
                {findings.slice(0, 4).map((finding, index) => (
                  <div
                    key={`${finding.title || finding.type || "finding"}-${index}`}
                    className="flex items-start gap-3 px-5 py-4 sm:px-6"
                  >
                    <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-[var(--dm-surface-muted)] text-[var(--dm-text-secondary)]">
                      <CheckCircle2 size={15} />
                    </div>

                    <div className="min-w-0">
                      <p className="text-sm font-medium text-[var(--dm-text-primary)]">
                        {finding.title || finding.type || "Data observation"}
                      </p>

                      <p className="mt-1 text-xs leading-5 text-[var(--dm-text-secondary)]">
                        {finding.description ||
                          finding.message ||
                          finding.observation ||
                          "An analytical observation was identified in this dataset."}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <EmptyState
                icon={BarChart3}
                title="No analytical findings available"
                description="Your dataset analysis findings will appear here when available."
                action={
                  <a
                    href="/analysis"
                    className="mt-3 text-xs font-medium text-[var(--dm-brand)] hover:text-[var(--dm-brand-hover)]"
                  >
                    Open analysis
                  </a>
                }
              />
            )}
          </section>

          {/* Visualization and reports */}
          <div className="grid gap-6 xl:grid-cols-2">
            <section className="overflow-hidden rounded-xl border border-[var(--dm-border)] bg-white">
              <div className="flex items-center justify-between border-b border-[var(--dm-border)] px-5 py-4">
                <div>
                  <h2 className="text-sm font-semibold text-[var(--dm-text-primary)]">
                    Visualizations
                  </h2>
                  <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
                    Charts generated for the selected dataset.
                  </p>
                </div>

                <a
                  href="/analysis"
                  className="text-xs font-medium text-[var(--dm-brand)] hover:text-[var(--dm-brand-hover)]"
                >
                  View all
                </a>
              </div>

              {charts.length > 0 ? (
                <div className="divide-y divide-[var(--dm-border)]">
                  {charts.slice(0, 5).map((chart, index) => (
                    <div
                      key={chart.chart_id || index}
                      className="flex items-center gap-3 px-5 py-3.5"
                    >
                      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[var(--dm-surface-muted)] text-[var(--dm-text-secondary)]">
                        <ChartNoAxesCombined size={17} />
                      </div>

                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-medium text-[var(--dm-text-primary)]">
                          {chart.title ||
                            chart.chart_title ||
                            chart.name ||
                            chart.chart_type ||
                            "Visualization"}
                        </p>

                        <p className="mt-0.5 text-xs text-[var(--dm-text-muted)]">
                          {chart.chart_type || chart.type || "Generated chart"}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <EmptyState
                  icon={ChartNoAxesCombined}
                  title="No visualizations available"
                  description="Charts will appear here when generated for your dataset."
                />
              )}
            </section>

            <section className="overflow-hidden rounded-xl border border-[var(--dm-border)] bg-white">
              <div className="flex items-center justify-between border-b border-[var(--dm-border)] px-5 py-4">
                <div>
                  <h2 className="text-sm font-semibold text-[var(--dm-text-primary)]">
                    Recent reports
                  </h2>
                  <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
                    Recently generated PDF and Excel reports.
                  </p>
                </div>

                <a
                  href="/reports"
                  className="text-xs font-medium text-[var(--dm-brand)] hover:text-[var(--dm-brand-hover)]"
                >
                  View all
                </a>
              </div>

              {recentReports.length > 0 ? (
                <div className="divide-y divide-[var(--dm-border)]">
                  {recentReports.map((report) => (
                    <div
                      key={report.report_id}
                      className="flex items-center gap-3 px-5 py-3.5"
                    >
                      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[var(--dm-surface-muted)] text-[var(--dm-text-secondary)]">
                        <FileText size={17} />
                      </div>

                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-medium text-[var(--dm-text-primary)]">
                          {report.filename}
                        </p>

                        <p className="mt-0.5 text-xs text-[var(--dm-text-muted)]">
                          {(report.format || "report").toUpperCase()}
                          <span className="mx-2">·</span>
                          {formatDate(report.created_at)}
                        </p>
                      </div>

                      <span className="shrink-0 text-xs text-[var(--dm-text-muted)]">
                        {formatFileSize(report.file_size)}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <EmptyState
                  icon={FileText}
                  title="No reports generated yet"
                  description="Generate a PDF or Excel report to see it in your recent activity."
                  action={
                    <a
                      href="/reports"
                      className="mt-3 text-xs font-medium text-[var(--dm-brand)] hover:text-[var(--dm-brand-hover)]"
                    >
                      Generate a report
                    </a>
                  }
                />
              )}
            </section>
          </div>
        </>
      )}

      {/* Recent datasets */}
      {!loading && datasets.length > 0 && (
        <section className="overflow-hidden rounded-xl border border-[var(--dm-border)] bg-white">
          <div className="flex items-center justify-between border-b border-[var(--dm-border)] px-5 py-4 sm:px-6">
            <div>
              <h2 className="text-sm font-semibold text-[var(--dm-text-primary)]">
                Recent datasets
              </h2>
              <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
                Your latest uploaded files.
              </p>
            </div>

            <a
              href="/datasets"
              className="text-xs font-medium text-[var(--dm-brand)] hover:text-[var(--dm-brand-hover)]"
            >
              View all datasets
            </a>
          </div>

          <div className="divide-y divide-[var(--dm-border)]">
            {recentDatasets.map((dataset) => (
              <div
                key={dataset.dataset_id}
                className="flex flex-wrap items-center justify-between gap-3 px-5 py-4 sm:px-6"
              >
                <div className="flex min-w-0 items-center gap-3">
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[var(--dm-brand-subtle)] text-[var(--dm-brand)]">
                    <FileSpreadsheet size={17} />
                  </div>

                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-[var(--dm-text-primary)]">
                      {dataset.filename}
                    </p>
                    <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
                      {formatNumber(dataset.row_count)} rows
                      <span className="mx-2">·</span>
                      {formatNumber(dataset.column_count)} columns
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-2 text-xs text-[var(--dm-text-muted)]">
                  <Clock3 size={14} />
                  {formatDate(dataset.created_at)}
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Quick actions */}
      <section>
        <SectionHeader
          title="Quick actions"
          description="Continue working with your data."
        />

        <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <QuickAction
            icon={BarChart3}
            title="Data analysis"
            description="Explore statistics and analytical findings."
            href="/analysis"
          />

          <QuickAction
            icon={ShieldCheck}
            title="Data quality"
            description="Identify missing values and data issues."
            href="/quality"
          />

          <QuickAction
            icon={WandSparkles}
            title="Data cleaning"
            description="Prepare and improve dataset quality."
            href="/cleaning"
          />

          <QuickAction
            icon={Workflow}
            title="Transformations"
            description="Convert, standardize and derive columns."
            href="/transformations"
          />
        </div>
      </section>
    </div>
  );
}
