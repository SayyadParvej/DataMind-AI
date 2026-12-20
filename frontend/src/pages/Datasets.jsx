import {
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";

import {
  Database,
  Search,
  RefreshCw,
  Trash2,
  Eye,
  FileSpreadsheet,
  Rows3,
  Columns3,
  CalendarDays,
  X,
  AlertCircle,
  CheckCircle2,
  LoaderCircle,
  ChevronRight,
  Upload,
} from "lucide-react";

import { useNavigate } from "react-router-dom";

import {
  getDatasets,
  getDatasetDetails,
  deleteDataset,
} from "../services/api/datasets";

import StateMessage from "../components/StateMessage";

const secondaryButtonClass =
  "inline-flex items-center justify-center gap-2 rounded-md border border-[var(--dm-border)] bg-white px-4 py-2.5 text-sm font-medium text-[var(--dm-text-secondary)] transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50";

const primaryButtonClass =
  "inline-flex items-center justify-center gap-2 rounded-md bg-[var(--dm-brand)] px-4 py-2.5 text-sm font-medium text-white transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50";

function formatDate(value) {
  if (!value) return "—";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "—";
  }

  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

function formatNumber(value) {
  if (value === null || value === undefined) {
    return "—";
  }

  const number = Number(value);

  if (!Number.isFinite(number)) {
    return "—";
  }

  return number.toLocaleString("en-IN");
}

function getErrorMessage(err, fallback) {
  return (
    err?.userMessage ||
    err?.message ||
    fallback
  );
}

function StatCard({
  label,
  value,
  description,
  icon: Icon,
}) {
  return (
    <div className="rounded-xl border border-[var(--dm-border)] bg-white p-5 shadow-sm">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-sm font-medium text-[var(--dm-text-secondary)]">
            {label}
          </p>

          <p className="mt-3 break-words text-2xl font-semibold tracking-tight text-[var(--dm-text-primary)]">
            {value}
          </p>

          <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
            {description}
          </p>
        </div>

        <div className="shrink-0 rounded-lg bg-[var(--dm-brand-subtle)] p-2.5 text-[var(--dm-brand)]">
          <Icon size={19} strokeWidth={1.8} />
        </div>
      </div>
    </div>
  );
}

function StatusMessage({ type, message }) {
  if (!message) return null;

  const isError = type === "error";

  const Icon = isError
    ? AlertCircle
    : CheckCircle2;

  return (
    <div
      role={isError ? "alert" : "status"}
      className={`flex items-start gap-2 rounded-lg border px-4 py-3 text-sm ${
        isError
          ? "border-red-200 bg-red-50 text-red-700"
          : "border-green-200 bg-green-50 text-green-700"
      }`}
    >
      <Icon
        size={17}
        className="mt-0.5 shrink-0"
      />

      <span className="min-w-0 break-words">
        {message}
      </span>
    </div>
  );
}

function DetailCard({ label, value }) {
  return (
    <div className="min-w-0 rounded-lg border border-[var(--dm-border)] p-4">
      <p className="text-xs text-[var(--dm-text-muted)]">
        {label}
      </p>

      <p className="mt-2 break-words text-sm font-semibold text-[var(--dm-text-primary)]">
        {value ?? "—"}
      </p>
    </div>
  );
}

function DatasetDetailsModal({
  dataset,
  onClose,
  onSelect,
  isActive,
}) {
  const [details, setDetails] = useState(null);

  const [loading, setLoading] = useState(true);

  const [error, setError] = useState("");

  const [retryKey, setRetryKey] = useState(0);

  const closeButtonRef = useRef(null);

  // Load dataset metadata.
  useEffect(() => {
    let active = true;

    async function loadDetails() {
      setLoading(true);
      setError("");
      setDetails(null);

      try {
        const response = await getDatasetDetails(
          dataset.dataset_id,
          {
            forceRefresh: retryKey > 0,
          }
        );

        if (
          !response?.dataset ||
          typeof response.dataset !== "object"
        ) {
          throw new Error(
            "The server returned invalid dataset details."
          );
        }

        if (active) {
          setDetails(response);
        }
      } catch (err) {
        if (active) {
          setError(
            getErrorMessage(
              err,
              "Unable to load dataset details."
            )
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadDetails();

    return () => {
      active = false;
    };
  }, [dataset.dataset_id, retryKey]);

  // Focus the close button when the dialog opens.
  useEffect(() => {
    const previousFocus = document.activeElement;

    closeButtonRef.current?.focus();

    return () => {
      if (previousFocus?.isConnected) {
        previousFocus.focus();
      }
    };
  }, []);

  const metadata = details?.dataset;

  const columns = Array.isArray(metadata?.columns)
    ? metadata.columns
    : [];

  const overview = details?.profile?.overview;

  return (
    <div
      className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/40 p-4"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) {
          onClose();
        }
      }}
      onKeyDown={(event) => {
        if (event.key === "Escape") {
          onClose();
        }
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="dataset-details-title"
        className="max-h-[85dvh] w-full max-w-2xl overflow-y-auto rounded-xl border border-[var(--dm-border)] bg-white shadow-xl"
      >
        {/* Modal Header */}
        <div className="sticky top-0 z-10 flex items-center justify-between gap-3 border-b border-[var(--dm-border)] bg-white px-5 py-4 sm:px-6">
          <div>
            <h2
              id="dataset-details-title"
              className="text-base font-semibold text-[var(--dm-text-primary)]"
            >
              Dataset details
            </h2>

            <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
              Metadata and column information
            </p>
          </div>

          <button
            ref={closeButtonRef}
            type="button"
            onClick={onClose}
            aria-label="Close details"
            className="rounded-md p-2 text-[var(--dm-text-muted)] transition hover:bg-slate-100"
          >
            <X size={18} />
          </button>
        </div>

        {/* Modal Content */}
        <div className="p-4 sm:p-6">
          {loading ? (
            <StateMessage
              type="loading"
              title="Loading dataset details"
              message="Retrieving metadata and column information."
            />
          ) : error ? (
            <StateMessage
              type="error"
              title="Unable to load dataset details"
              message={error}
              onRetry={() =>
                setRetryKey((previous) => previous + 1)
              }
            />
          ) : metadata ? (
            <>
              {/* Dataset Metadata */}
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <DetailCard
                  label="Filename"
                  value={metadata.filename}
                />

                <DetailCard
                  label="Uploaded"
                  value={formatDate(
                    metadata.created_at
                  )}
                />

                <DetailCard
                  label="Total rows"
                  value={formatNumber(
                    metadata.row_count
                  )}
                />

                <DetailCard
                  label="Total columns"
                  value={formatNumber(
                    metadata.column_count
                  )}
                />
              </div>

              {/* Dataset ID */}
              <div className="mt-4">
                <DetailCard
                  label="Dataset ID"
                  value={metadata.dataset_id}
                />
              </div>

              {/* Dataset Columns */}
              <div className="mt-6">
                <h3 className="text-sm font-semibold text-[var(--dm-text-primary)]">
                  Dataset columns
                </h3>

                <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
                  {columns.length} available columns
                </p>

                {columns.length > 0 ? (
                  <div className="mt-3 flex flex-wrap gap-2">
                    {columns.map((column, index) => (
                      <span
                        key={`${column}-${index}`}
                        className="max-w-full break-all rounded-md border border-[var(--dm-border)] bg-[var(--dm-surface-muted)] px-3 py-1.5 text-xs text-[var(--dm-text-secondary)]"
                      >
                        {column}
                      </span>
                    ))}
                  </div>
                ) : (
                  <p className="mt-3 text-sm text-[var(--dm-text-muted)]">
                    No column information available.
                  </p>
                )}
              </div>

              {/* Data Quality Overview */}
              {overview && (
                <div className="mt-6 rounded-lg bg-[var(--dm-surface-muted)] p-4">
                  <h3 className="text-sm font-semibold text-[var(--dm-text-primary)]">
                    Data quality overview
                  </h3>

                  <div className="mt-4 grid grid-cols-2 gap-4">
                    <div>
                      <p className="text-xs text-[var(--dm-text-muted)]">
                        Duplicate rows
                      </p>

                      <p className="mt-1 text-lg font-semibold text-[var(--dm-text-primary)]">
                        {formatNumber(
                          overview.duplicate_rows
                        )}
                      </p>
                    </div>

                    <div>
                      <p className="text-xs text-[var(--dm-text-muted)]">
                        Missing values
                      </p>

                      <p className="mt-1 text-lg font-semibold text-[var(--dm-text-primary)]">
                        {formatNumber(
                          overview.total_missing_values
                        )}
                      </p>
                    </div>
                  </div>
                </div>
              )}

              {/* Modal Actions */}
              <div className="mt-6 flex flex-wrap items-center justify-end gap-3 border-t border-[var(--dm-border)] pt-5">
                <button
                  type="button"
                  onClick={onClose}
                  className={secondaryButtonClass}
                >
                  Close
                </button>

                <button
                  type="button"
                  disabled={isActive}
                  onClick={() => onSelect(dataset)}
                  className={primaryButtonClass}
                >
                  {isActive ? (
                    <>
                      <CheckCircle2 size={16} />
                      Active dataset
                    </>
                  ) : (
                    <>
                      <Database size={16} />
                      Use dataset
                    </>
                  )}
                </button>
              </div>
            </>
          ) : (
            <StateMessage
              type="empty"
              title="No dataset details"
              message="Metadata is unavailable for this dataset."
            />
          )}
        </div>
      </div>
    </div>
  );
}

function DeleteConfirmation({
  dataset,
  onCancel,
  onConfirm,
  deleting,
  error,
  isActive,
}) {
  const cancelButtonRef = useRef(null);

  useEffect(() => {
    const previousFocus = document.activeElement;

    cancelButtonRef.current?.focus();

    return () => {
      if (previousFocus?.isConnected) {
        previousFocus.focus();
      }
    };
  }, []);

  return (
    <div
      className="fixed inset-0 z-[110] flex items-center justify-center bg-slate-950/40 p-4"
      onKeyDown={(event) => {
        if (
          event.key === "Escape" &&
          !deleting
        ) {
          onCancel();
        }
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="delete-title"
        className="w-full max-w-md rounded-xl border border-[var(--dm-border)] bg-white p-6 shadow-xl"
      >
        <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-red-50 text-red-600">
          <Trash2 size={20} />
        </div>

        <h2
          id="delete-title"
          className="mt-4 text-base font-semibold text-[var(--dm-text-primary)]"
        >
          Delete dataset?
        </h2>

        <p className="mt-2 break-words text-sm leading-6 text-[var(--dm-text-secondary)]">
          Are you sure you want to delete{" "}
          <strong className="text-[var(--dm-text-primary)]">
            {dataset.filename}
          </strong>
          ? This action cannot be undone.
        </p>

        {isActive && (
          <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs leading-5 text-amber-800">
            This is your currently active dataset.
            Deleting it will clear your active
            dataset selection.
          </div>
        )}

        {error && (
          <div className="mt-4">
            <StatusMessage
              type="error"
              message={error}
            />
          </div>
        )}

        <div className="mt-6 flex flex-wrap justify-end gap-3">
          <button
            ref={cancelButtonRef}
            type="button"
            onClick={onCancel}
            disabled={deleting}
            className={secondaryButtonClass}
          >
            Cancel
          </button>

          <button
            type="button"
            onClick={onConfirm}
            disabled={deleting}
            className="inline-flex items-center justify-center gap-2 rounded-md bg-red-600 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-red-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {deleting ? (
              <LoaderCircle
                size={15}
                className="animate-spin"
              />
            ) : (
              <Trash2 size={15} />
            )}

            {deleting
              ? "Deleting..."
              : "Delete dataset"}
          </button>
        </div>
      </div>
    </div>
  );
}

export default function DatasetsPage() {
  const navigate = useNavigate();

  const [datasets, setDatasets] = useState([]);

  const [loading, setLoading] = useState(true);

  const [refreshing, setRefreshing] =
    useState(false);

  const [loadError, setLoadError] =
    useState("");

  const [deleteError, setDeleteError] =
    useState("");

  const [search, setSearch] = useState("");

  const [selectedDataset, setSelectedDataset] =
    useState(null);

  const [datasetToDelete, setDatasetToDelete] =
    useState(null);

  const [deleting, setDeleting] =
    useState(false);

  const [successMessage, setSuccessMessage] =
    useState("");

  const [activeDatasetId, setActiveDatasetId] =
    useState(
      () =>
        localStorage.getItem(
          "datamind_dataset_id"
        ) || ""
    );

  const loadingRef = useRef(false);

  const deletingRef = useRef(false);

  const operationInProgress =
    loading || refreshing || deleting;

  // Synchronize active dataset selection.
  useEffect(() => {
    function synchronizeDataset() {
      setActiveDatasetId(
        localStorage.getItem(
          "datamind_dataset_id"
        ) || ""
      );
    }

    window.addEventListener(
      "datamind:dataset-changed",
      synchronizeDataset
    );

    window.addEventListener(
      "storage",
      synchronizeDataset
    );

    return () => {
      window.removeEventListener(
        "datamind:dataset-changed",
        synchronizeDataset
      );

      window.removeEventListener(
        "storage",
        synchronizeDataset
      );
    };
  }, []);

  // Retrieve uploaded datasets.
  const [listRequest, setListRequest] =
    useState({ refresh: false });


  // Handle explicit user refresh and retry actions.
  function loadDatasets(refresh = false) {
    if (loadingRef.current || deletingRef.current) return;
    loadingRef.current = true;
    if (refresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }

    setLoadError("");
    setSuccessMessage("");

    setListRequest({ refresh });
  }


  // Retrieve data and ignore outdated responses.
  useEffect(() => {
    let active = true;

    loadingRef.current = true;
    const showRefresh = listRequest.refresh;

    async function fetchList() {
      try {
        const response = await getDatasets({
          forceRefresh: showRefresh,
        });
        if (!active) return;

        if (!Array.isArray(response?.datasets)) {
          throw new Error(
            "The server returned an invalid dataset list."
          );
        }

        setDatasets(response.datasets);

        // Remove stale active dataset selections.
        const storedDatasetId =
          localStorage.getItem(
            "datamind_dataset_id"
          );

        if (
          storedDatasetId &&
          !response.datasets.some(
            (dataset) =>
              dataset.dataset_id ===
              storedDatasetId
          )
        ) {
          localStorage.removeItem(
            "datamind_dataset_id"
          );

          localStorage.removeItem(
            "datamind_filename"
          );

          setActiveDatasetId("");

          window.dispatchEvent(
            new Event("datamind:dataset-changed")
          );
        }
      } catch (err) {
        if (!active) return;

        setLoadError(
          getErrorMessage(
            err,
            "Unable to load datasets. Please check your backend connection."
          )
        );
      } finally {
        if (active) {
          loadingRef.current = false;
          setLoading(false);
          setRefreshing(false);
        }
      }
    }

    fetchList();

    return () => {
      active = false;
      loadingRef.current = false;
    };
  }, [listRequest]);

  // Filter datasets by filename.
  const filteredDatasets = useMemo(() => {
    const query = search.trim().toLowerCase();

    if (!query) return datasets;

    return datasets.filter((dataset) =>
      String(dataset.filename || "")
        .toLowerCase()
        .includes(query)
    );
  }, [datasets, search]);

  // Calculate workspace statistics.
  const totalRows = useMemo(
    () =>
      datasets.reduce(
        (total, dataset) =>
          total +
          (Number(dataset.row_count) || 0),
        0
      ),
    [datasets]
  );

  const totalColumns = useMemo(
    () =>
      datasets.reduce(
        (total, dataset) =>
          total +
          (Number(dataset.column_count) || 0),
        0
      ),
    [datasets]
  );

  // Activate a dataset.
  function handleSelectDataset(dataset) {
    if (
      !dataset?.dataset_id ||
      deletingRef.current ||
      loadingRef.current
    ) {
      return;
    }

    localStorage.setItem(
      "datamind_dataset_id",
      dataset.dataset_id
    );

    if (dataset.filename) {
      localStorage.setItem(
        "datamind_filename",
        dataset.filename
      );
    } else {
      localStorage.removeItem(
        "datamind_filename"
      );
    }

    setActiveDatasetId(dataset.dataset_id);

    setSelectedDataset(null);

    window.dispatchEvent(
      new Event("datamind:dataset-changed")
    );
  }

  // Open dataset deletion confirmation.
  function handleOpenDelete(dataset) {
    if (operationInProgress) return;

    setDeleteError("");
    setSuccessMessage("");
    setDatasetToDelete(dataset);
  }

  // Close dataset deletion confirmation.
  function handleCancelDelete() {
    if (deletingRef.current) return;

    setDatasetToDelete(null);
    setDeleteError("");
  }

  // Delete a dataset safely.
  async function handleDelete() {
    if (
      !datasetToDelete ||
      deletingRef.current ||
      loadingRef.current
    ) {
      return;
    }

    const target = datasetToDelete;

    deletingRef.current = true;

    setDeleting(true);
    setDeleteError("");
    setSuccessMessage("");

    try {
      await deleteDataset(target.dataset_id);

      setDatasets((current) =>
        current.filter(
          (dataset) =>
            dataset.dataset_id !==
            target.dataset_id
        )
      );

      if (
        selectedDataset?.dataset_id ===
        target.dataset_id
      ) {
        setSelectedDataset(null);
      }

      setDatasetToDelete(null);

      setSuccessMessage(
        `${target.filename} was deleted successfully.`
      );

      // Clear the active dataset if it was deleted.
      const storedDatasetId =
        localStorage.getItem(
          "datamind_dataset_id"
        );

      if (
        storedDatasetId === target.dataset_id
      ) {
        localStorage.removeItem(
          "datamind_dataset_id"
        );

        localStorage.removeItem(
          "datamind_filename"
        );

        setActiveDatasetId("");
      }

      // Notify the shared application dataset selector.
      window.dispatchEvent(
        new Event("datamind:dataset-changed")
      );
    } catch (err) {
      setDeleteError(
        getErrorMessage(
          err,
          "Unable to delete this dataset."
        )
      );
    } finally {
      deletingRef.current = false;

      setDeleting(false);
    }
  }

  return (
    <div className="mx-auto max-w-7xl space-y-7 pb-10">

      {/* Page Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2 text-xs text-[var(--dm-text-muted)]">
            <span>Workspace</span>

            <ChevronRight size={13} />

            <span className="text-[var(--dm-text-secondary)]">
              Datasets
            </span>
          </div>

          <h1 className="mt-2 text-2xl font-semibold tracking-tight text-[var(--dm-text-primary)]">
            Datasets
          </h1>

          <p className="mt-1 text-sm text-[var(--dm-text-secondary)]">
            Manage and explore your uploaded datasets.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={() => loadDatasets(true)}
            disabled={operationInProgress}
            className={secondaryButtonClass}
          >
            <RefreshCw
              size={15}
              className={
                refreshing
                  ? "animate-spin"
                  : ""
              }
            />

            {refreshing
              ? "Refreshing..."
              : "Refresh"}
          </button>

          <button
            type="button"
            onClick={() => navigate("/upload")}
            disabled={deleting}
            className={primaryButtonClass}
          >
            <Upload size={16} />

            Upload dataset
          </button>
        </div>
      </div>

      {/* Success Notification */}
      {successMessage && (
        <StatusMessage
          type="success"
          message={successMessage}
        />
      )}

      {/* Workspace Statistics */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <StatCard
          label="Total datasets"
          value={
            loading ||
            (loadError && !datasets.length)
              ? "—"
              : formatNumber(datasets.length)
          }
          description="Currently stored datasets"
          icon={Database}
        />

        <StatCard
          label="Total rows"
          value={
            loading ||
            (loadError && !datasets.length)
              ? "—"
              : formatNumber(totalRows)
          }
          description="Across all datasets"
          icon={Rows3}
        />

        <StatCard
          label="Total columns"
          value={
            loading ||
            (loadError && !datasets.length)
              ? "—"
              : formatNumber(totalColumns)
          }
          description="Across all datasets"
          icon={Columns3}
        />
      </div>

      {/* Dataset Management */}
      <section className="overflow-hidden rounded-xl border border-[var(--dm-border)] bg-white shadow-sm">

        {/* Table Header */}
        <div className="flex flex-col gap-4 border-b border-[var(--dm-border)] p-5 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-sm font-semibold text-[var(--dm-text-primary)]">
              All datasets
            </h2>

            <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
              {filteredDatasets.length} of{" "}
              {datasets.length} datasets
            </p>
          </div>

          {/* Dataset Search */}
          <div className="relative w-full sm:max-w-xs">
            <Search
              size={16}
              className="absolute left-3 top-1/2 -translate-y-1/2 text-[var(--dm-text-muted)]"
            />

            <input
              type="text"
              value={search}
              aria-label="Search datasets"
              onChange={(event) =>
                setSearch(event.target.value)
              }
              placeholder="Search datasets..."
              className="h-10 w-full rounded-md border border-[var(--dm-border)] bg-white pl-9 pr-9 text-sm text-[var(--dm-text-primary)] outline-none placeholder:text-[var(--dm-text-muted)] focus:border-[var(--dm-brand)] focus:ring-2 focus:ring-[var(--dm-brand)]/10"
            />

            {search && (
              <button
                type="button"
                onClick={() => setSearch("")}
                aria-label="Clear search"
                className="absolute right-3 top-1/2 -translate-y-1/2 text-[var(--dm-text-muted)] hover:text-[var(--dm-text-primary)]"
              >
                <X size={15} />
              </button>
            )}
          </div>
        </div>

        {/* Dataset Loading State */}
        {loading ? (
          <div className="p-5">
            <StateMessage
              type="loading"
              title="Loading datasets"
              message="Retrieving your uploaded datasets from the backend."
            />
          </div>
        ) : loadError && !datasets.length ? (
          <div className="p-5">
            <StateMessage
              type="error"
              title="Unable to load datasets"
              message={loadError}
              onRetry={() => loadDatasets(true)}
            />
          </div>
        ) : datasets.length === 0 ? (
          <div className="space-y-4 p-5">
            <StateMessage
              type="empty"
              title="No datasets uploaded yet"
              message="Upload a CSV or Excel file to start exploring your data."
            />

            <div className="flex justify-center">
              <button
                type="button"
                onClick={() => navigate("/upload")}
                className={primaryButtonClass}
              >
                <Upload size={16} />

                Upload your first dataset
              </button>
            </div>
          </div>
        ) : (
          <>
            {/* Refresh Error */}
            {loadError && (
              <div className="space-y-3 border-b border-[var(--dm-border)] p-4">
                <StatusMessage
                  type="error"
                  message={loadError}
                />

                <p className="text-xs text-[var(--dm-text-muted)]">
                  Showing the last successfully loaded
                  dataset list.
                </p>

                <button
                  type="button"
                  onClick={() => loadDatasets(true)}
                  disabled={operationInProgress}
                  className={secondaryButtonClass}
                >
                  <RefreshCw size={14} />
                  Retry refresh
                </button>
              </div>
            )}

            {/* Search Empty State */}
            {filteredDatasets.length === 0 ? (
              <div className="px-6 py-14 text-center">
                <Search
                  size={25}
                  className="mx-auto text-[var(--dm-text-muted)]"
                />

                <p className="mt-3 text-sm font-medium text-[var(--dm-text-primary)]">
                  No matching datasets
                </p>

                <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
                  Try searching for another filename.
                </p>

                <button
                  type="button"
                  onClick={() => setSearch("")}
                  className={`${secondaryButtonClass} mt-4`}
                >
                  Clear search
                </button>
              </div>
            ) : (
              /* Dataset Table */
              <div className="overflow-x-auto">
                <table className="w-full min-w-[900px] text-left">
                  <thead className="bg-[var(--dm-surface-muted)]">
                    <tr>
                      {[
                        "Dataset",
                        "Uploaded",
                        "Rows",
                        "Columns",
                        "Status",
                        "Actions",
                      ].map((heading) => (
                        <th
                          key={heading}
                          scope="col"
                          className={`whitespace-nowrap px-5 py-3 text-xs font-semibold text-[var(--dm-text-secondary)] ${
                            heading === "Actions"
                              ? "text-right"
                              : ""
                          }`}
                        >
                          {heading}
                        </th>
                      ))}
                    </tr>
                  </thead>

                  <tbody className="divide-y divide-[var(--dm-border)]">
                    {filteredDatasets.map(
                      (dataset) => {
                        const isActive =
                          dataset.dataset_id ===
                          activeDatasetId;

                        return (
                          <tr
                            key={dataset.dataset_id}
                            className="transition-colors hover:bg-slate-50/70"
                          >
                            {/* Dataset Name */}
                            <td className="px-5 py-4">
                              <div className="flex items-center gap-3">
                                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[var(--dm-brand-subtle)] text-[var(--dm-brand)]">
                                  <FileSpreadsheet
                                    size={18}
                                  />
                                </div>

                                <div className="min-w-0">
                                  <p
                                    title={dataset.filename}
                                    className="max-w-[240px] truncate text-sm font-medium text-[var(--dm-text-primary)]"
                                  >
                                    {dataset.filename}
                                  </p>

                                  <p className="mt-0.5 text-[11px] text-[var(--dm-text-muted)]">
                                    {String(
                                      dataset.dataset_id
                                    ).slice(0, 8)}
                                    ...
                                  </p>
                                </div>
                              </div>
                            </td>

                            {/* Uploaded Date */}
                            <td className="px-5 py-4">
                              <div className="flex items-center gap-2 whitespace-nowrap text-xs text-[var(--dm-text-secondary)]">
                                <CalendarDays
                                  size={14}
                                  className="shrink-0 text-[var(--dm-text-muted)]"
                                />

                                {formatDate(
                                  dataset.created_at
                                )}
                              </div>
                            </td>

                            {/* Rows */}
                            <td className="px-5 py-4 text-sm tabular-nums text-[var(--dm-text-secondary)]">
                              {formatNumber(
                                dataset.row_count
                              )}
                            </td>

                            {/* Columns */}
                            <td className="px-5 py-4 text-sm tabular-nums text-[var(--dm-text-secondary)]">
                              {formatNumber(
                                dataset.column_count
                              )}
                            </td>

                            {/* Active Status */}
                            <td className="px-5 py-4">
                              {isActive ? (
                                <span className="inline-flex items-center gap-1 whitespace-nowrap rounded-md bg-emerald-50 px-2 py-1 text-xs font-medium text-emerald-700">
                                  <CheckCircle2
                                    size={13}
                                  />

                                  Active
                                </span>
                              ) : (
                                <span className="text-xs text-[var(--dm-text-muted)]">
                                  Available
                                </span>
                              )}
                            </td>

                            {/* Dataset Actions */}
                            <td className="px-5 py-4">
                              <div className="flex items-center justify-end gap-2">
                                {!isActive && (
                                  <button
                                    type="button"
                                    disabled={
                                      operationInProgress
                                    }
                                    onClick={() =>
                                      handleSelectDataset(
                                        dataset
                                      )
                                    }
                                    className="whitespace-nowrap rounded-md border border-[var(--dm-border)] px-3 py-1.5 text-xs font-medium text-[var(--dm-brand)] transition hover:bg-[var(--dm-brand-subtle)] disabled:cursor-not-allowed disabled:opacity-50"
                                  >
                                    Use dataset
                                  </button>
                                )}

                                <button
                                  type="button"
                                  disabled={
                                    operationInProgress
                                  }
                                  onClick={() =>
                                    setSelectedDataset(
                                      dataset
                                    )
                                  }
                                  title="View details"
                                  aria-label={`View ${dataset.filename} details`}
                                  className="rounded-md p-2 text-[var(--dm-text-muted)] transition hover:bg-[var(--dm-brand-subtle)] hover:text-[var(--dm-brand)] disabled:cursor-not-allowed disabled:opacity-50"
                                >
                                  <Eye size={17} />
                                </button>

                                <button
                                  type="button"
                                  disabled={
                                    operationInProgress
                                  }
                                  onClick={() =>
                                    handleOpenDelete(
                                      dataset
                                    )
                                  }
                                  title="Delete dataset"
                                  aria-label={`Delete ${dataset.filename}`}
                                  className="rounded-md p-2 text-[var(--dm-text-muted)] transition hover:bg-red-50 hover:text-red-600 disabled:cursor-not-allowed disabled:opacity-50"
                                >
                                  <Trash2 size={17} />
                                </button>
                              </div>
                            </td>
                          </tr>
                        );
                      }
                    )}
                  </tbody>
                </table>
              </div>
            )}
          </>
        )}
      </section>

      {/* Page Footer */}
      <p className="text-xs leading-5 text-[var(--dm-text-muted)]">
        Datasets are stored on the backend.
        Select a dataset to use it across Analysis,
        Data Quality, Cleaning, Transformations,
        Insights, Reports and Data Chat.
      </p>

      {/* Dataset Details Modal */}
      {selectedDataset && (
        <DatasetDetailsModal
          dataset={selectedDataset}
          onClose={() =>
            setSelectedDataset(null)
          }
          onSelect={handleSelectDataset}
          isActive={
            selectedDataset.dataset_id ===
            activeDatasetId
          }
        />
      )}

      {/* Dataset Deletion Modal */}
      {datasetToDelete && (
        <DeleteConfirmation
          dataset={datasetToDelete}
          onCancel={handleCancelDelete}
          onConfirm={handleDelete}
          deleting={deleting}
          error={deleteError}
          isActive={
            datasetToDelete.dataset_id ===
            activeDatasetId
          }
        />
      )}
    </div>
  );
}