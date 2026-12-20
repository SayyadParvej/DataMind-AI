import {
  getSession,
} from "../../services/auth/session";

import {
  logoutWorkspace,
} from "../../services/api/auth";

import { LogOut } from "lucide-react";

import {
  createCacheKey,
  invalidateCache,
} from "../../services/cache/workspaceCache";

import { useEffect, useState } from "react";

import {
  ChevronRight,
  Menu,
  Database,
  RefreshCw,
  AlertCircle,
} from "lucide-react";

import { useLocation } from "react-router-dom";

import { getDatasets } from "../../services/api/datasets";
import BrandLogo from "../branding/BrandLogo";

const pageTitles = {
  "/": "Dashboard",
  "/upload": "Upload Data",
  "/datasets": "Datasets",
  "/analysis": "Analysis",
  "/quality": "Data Quality",
  "/cleaning": "Data Cleaning",
  "/transformations": "Data Transformations",
  "/reports": "Reports",
  "/insights": "Insights",
  "/chat": "Data Chat",
};

export default function Header({
  onMenuClick,
  activeDatasetId = "",
  activeDatasetFilename = "",
  datasetRevision = 0,
  onDatasetChange,
}) {
  const location = useLocation();

  const [datasets, setDatasets] =
    useState([]);

  const [loading, setLoading] =
    useState(true);

  const [error, setError] =
    useState("");

  const [refreshKey, setRefreshKey] =
    useState(0);

  const currentPage =
    pageTitles[location.pathname] ||
    "Workspace";

  // Dynamic browser tab title.
  useEffect(() => {
    document.title =
      `${currentPage} | DataMind AI`;
  }, [currentPage]);

  // Refresh the dataset list.
  useEffect(() => {
    let active = true;

    async function loadDatasets() {
      setLoading(true);
      setError("");

      try {
        const response = await getDatasets();

        if (!Array.isArray(response?.datasets)) {
          throw new Error(
            "Invalid dataset list received."
          );
        }

        if (active) {
          setDatasets(response.datasets);
        }
      } catch (err) {
        if (active) {
          setError(
            err?.userMessage ||
              err?.message ||
              "Unable to load datasets."
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadDatasets();

    return () => {
      active = false;
    };
  }, [datasetRevision, refreshKey]);

  const activeDatasetExists =
    datasets.some(
      (dataset) =>
        dataset.dataset_id === activeDatasetId
    );

  const showActiveFallback =
    Boolean(activeDatasetId) &&
    !activeDatasetExists;

  function handleSelection(event) {
    const datasetId = event.target.value;

    if (datasetId === activeDatasetId) {
      return;
    }

    if (!datasetId) {
      onDatasetChange("", "");
      return;
    }

    const selected = datasets.find(
      (dataset) =>
        dataset.dataset_id === datasetId
    );

    if (!selected) {
      return;
    }

    onDatasetChange(
      selected.dataset_id,
      selected.filename || ""
    );
  }

  function handleRefresh() {
    if (loading) return;

    invalidateCache(createCacheKey("", "dataset-list"));

    setRefreshKey(
      (previous) => previous + 1
    );
  }

  return (
    <header className="sticky top-0 z-30 border-b border-[var(--dm-border)] bg-white">
      <div className="flex min-h-[72px] flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6 lg:px-8">

        {/* Navigation and page title */}
        <div className="flex min-w-0 items-center gap-2 sm:gap-3">

          {/* Mobile menu */}
          <button
            type="button"
            onClick={onMenuClick}
            aria-label="Open navigation menu"
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md text-[var(--dm-text-secondary)] transition-colors hover:bg-[var(--dm-surface-muted)] md:hidden"
          >
            <Menu size={20} />
          </button>

          {/* Breadcrumb */}
          <nav
            aria-label="Breadcrumb"
            className="flex min-w-0 items-center gap-2 text-sm"
          >
            <span className="hidden text-[var(--dm-text-muted)] sm:inline">
              Workspace
            </span>

            <ChevronRight
              size={15}
              aria-hidden="true"
              className="hidden shrink-0 text-[var(--dm-text-muted)] sm:block"
            />

            <span
              aria-current="page"
              className="truncate font-medium text-[var(--dm-text-primary)]"
            >
              {currentPage}
            </span>
          </nav>
        </div>

        {/* Header actions */}
        <div className="flex min-w-0 flex-wrap items-center gap-2 sm:gap-3">

          {/* Global dataset selector */}
          <div className="flex min-w-0 items-center gap-2 rounded-lg border border-[var(--dm-border)] bg-white px-2.5 py-2">

            <Database
              size={16}
              aria-hidden="true"
              className="shrink-0 text-[var(--dm-text-muted)]"
            />

            <select
              aria-label="Select active dataset"
              aria-busy={loading}
              value={activeDatasetId || ""}
              onChange={handleSelection}
              disabled={loading}
              title={
                activeDatasetFilename ||
                "Select active dataset"
              }
              className="w-[130px] min-w-0 cursor-pointer truncate bg-transparent text-xs font-medium text-[var(--dm-text-primary)] outline-none disabled:cursor-wait disabled:opacity-60 sm:w-[180px] xl:w-[240px]"
            >
              <option value="">
                {loading
                  ? "Loading datasets..."
                  : "Select dataset"}
              </option>

              {showActiveFallback && (
                <option value={activeDatasetId}>
                  {activeDatasetFilename ||
                    "Selected dataset"}
                </option>
              )}

              {datasets.map((dataset) => (
                <option
                  key={dataset.dataset_id}
                  value={dataset.dataset_id}
                >
                  {dataset.filename}
                </option>
              ))}
            </select>

            {/* Dataset refresh */}
            <button
              type="button"
              onClick={handleRefresh}
              disabled={loading}
              aria-label="Refresh dataset list"
              title="Refresh dataset list"
              className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md text-[var(--dm-text-muted)] transition hover:bg-[var(--dm-surface-muted)] hover:text-[var(--dm-brand)] disabled:cursor-wait disabled:opacity-60"
            >
              <RefreshCw
                size={14}
                className={
                  loading
                    ? "animate-spin"
                    : ""
                }
              />
            </button>

            {error && (
              <span
                role="status"
                title={error}
                aria-label={error}
                className="flex shrink-0 items-center text-amber-600"
              >
                <AlertCircle size={16} />
              </span>
            )}
          </div>

          {/* Workspace logout */}
          {getSession() && (
            <button
              type="button"
              onClick={logoutWorkspace}
              title="Sign out of workspace"
              aria-label="Sign out of workspace"
              className="flex h-9 shrink-0 items-center justify-center gap-2 rounded-lg border border-[var(--dm-border)] bg-white px-3 text-xs font-medium text-[var(--dm-text-secondary)] transition hover:bg-slate-50 hover:text-[var(--dm-text-primary)]"
            >
              <LogOut size={16} />

              <span className="hidden sm:inline">
                Sign out
              </span>
            </button>
          )}

          {/* Workspace divider */}
          <div className="hidden h-8 w-px bg-[var(--dm-border)] lg:block" />

          {/* Workspace branding */}
          <div className="flex shrink-0 items-center gap-2.5">
            <BrandLogo
              size={32}
              showText={false}
            />

            <div className="hidden lg:block">
              <p className="text-xs font-semibold text-[var(--dm-text-primary)]">
                DataMind AI
              </p>

              <p className="text-[11px] text-[var(--dm-text-secondary)]">
                Analytics workspace
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Dataset selector error */}
      {error && (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-2 border-t border-amber-100 bg-amber-50 px-4 py-2 text-xs text-amber-800 sm:px-6 lg:px-8"
        >
          <span>
            Unable to refresh the dataset list.
            Previously loaded datasets may still
            be available.
          </span>

          <button
            type="button"
            onClick={handleRefresh}
            disabled={loading}
            className="font-semibold underline underline-offset-2 disabled:opacity-50"
          >
            Retry
          </button>
        </div>
      )}
    </header>
  );
}