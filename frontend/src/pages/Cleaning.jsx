import useWorkspaceState, {
  useWorkspaceRequest,
} from "../hooks/useWorkspaceState";

import {
  beginWorkspaceRequest,
  endWorkspaceRequest,
  isWorkspaceRequestCurrent,
  isWorkspaceRequestPending,
} from "../services/cache/workspaceState";



import { useEffect, useMemo, useState } from "react";

import {
  AlertCircle,
  CheckCircle2,
  ClipboardCheck,
  LoaderCircle,
  RefreshCw,
  ShieldCheck,
  WandSparkles,
  Trash2,
  Plus,
  ArrowRight,
} from "lucide-react";

import StateMessage from "../components/StateMessage";

import {
  previewDatasetCleaning,
  applyDatasetCleaning,
} from "../services/api/cleaning";

import { getDatasetQuality } from "../services/api/quality";

const primaryButtonClass =
  "inline-flex items-center justify-center gap-2 rounded-md bg-[var(--dm-brand)] px-4 py-2.5 text-sm font-medium text-white transition hover:bg-[var(--dm-brand-hover)] disabled:cursor-not-allowed disabled:opacity-50";

const secondaryButtonClass =
  "inline-flex items-center justify-center gap-2 rounded-md border border-[var(--dm-border-strong)] bg-white px-4 py-2.5 text-sm font-medium text-[var(--dm-text-primary)] transition hover:bg-[var(--dm-surface-muted)] disabled:cursor-not-allowed disabled:opacity-50";

const inputClass =
  "w-full min-w-0 rounded-md border border-[var(--dm-border-strong)] bg-white px-3 py-2.5 text-sm text-[var(--dm-text-primary)] outline-none focus:border-[var(--dm-brand)] disabled:cursor-not-allowed disabled:opacity-50";

function getErrorMessage(error, fallback) {
  return (
    error?.userMessage ||
    error?.message ||
    fallback
  );
}

function formatNumber(value) {
  if (value === null || value === undefined) {
    return "—";
  }

  const number = Number(value);

  if (!Number.isFinite(number)) {
    return "—";
  }

  return number.toLocaleString("en-IN", {
    maximumFractionDigits: 2,
  });
}

function Section({
  title,
  description,
  children,
}) {
  return (
    <section className="min-w-0 rounded-lg border border-[var(--dm-border)] bg-white shadow-[var(--dm-shadow-sm)]">
      <div className="border-b border-[var(--dm-border)] px-5 py-4">
        <h2 className="text-sm font-semibold text-[var(--dm-text-primary)]">
          {title}
        </h2>

        {description && (
          <p className="mt-1 text-xs leading-5 text-[var(--dm-text-muted)]">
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

function Metric({
  label,
  value,
  description,
}) {
  return (
    <div className="min-w-0 rounded-lg border border-[var(--dm-border)] bg-white p-4 sm:p-5">
      <p className="text-sm text-[var(--dm-text-secondary)]">
        {label}
      </p>

      <p className="mt-3 break-words text-2xl font-semibold tabular-nums text-[var(--dm-text-primary)]">
        {formatNumber(value)}
      </p>

      {description && (
        <p className="mt-1 text-xs leading-5 text-[var(--dm-text-muted)]">
          {description}
        </p>
      )}
    </div>
  );
}

function Toggle({
  checked,
  onChange,
  label,
  description,
  disabled = false,
}) {
  return (
    <label
      className={`flex items-start gap-3 rounded-lg border p-4 transition-colors ${
        checked
          ? "border-[var(--dm-brand)] bg-[var(--dm-brand-subtle)]"
          : "border-[var(--dm-border)] bg-white"
      } ${
        disabled
          ? "cursor-not-allowed opacity-60"
          : "cursor-pointer"
      }`}
    >
      <input
        type="checkbox"
        checked={checked}
        disabled={disabled}
        onChange={(event) =>
          onChange(event.target.checked)
        }
        className="mt-1 h-4 w-4 shrink-0 accent-[var(--dm-brand)]"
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

function EmptyState({ children }) {
  return (
    <div className="mt-4 rounded-lg border border-dashed border-[var(--dm-border)] bg-[var(--dm-surface-muted)] px-4 py-5 text-center">
      <p className="text-sm text-[var(--dm-text-muted)]">
        {children}
      </p>
    </div>
  );
}

function ColumnSelect({
  value,
  onChange,
  columns,
  disabled = false,
  label = "Select column",
}) {
  return (
    <select
      aria-label={label}
      value={value}
      disabled={disabled}
      onChange={(event) =>
        onChange(event.target.value)
      }
      className={inputClass}
    >
      <option value="">
        {label}
      </option>

      {columns.map((column) => (
        <option
          key={column}
          value={column}
        >
          {column}
        </option>
      ))}
    </select>
  );
}

function ErrorMessage({ message }) {
  if (!message) return null;

  return (
    <div
      role="alert"
      className="flex items-start gap-3 rounded-lg border border-red-200 bg-red-50 p-4"
    >
      <AlertCircle
        size={18}
        className="mt-0.5 shrink-0 text-red-600"
      />

      <p className="min-w-0 break-words text-sm leading-6 text-red-700">
        {message}
      </p>
    </div>
  );
}

function CleaningSuccess({
  result,
  onOpenDataset,
  disabled,
}) {
  if (!result) return null;

  const summary =
    result.cleaning_summary || {};

  const after = summary.after || {};

  return (
    <section className="space-y-5 rounded-xl border border-[var(--dm-border)] bg-white p-5 shadow-sm">

      <div
        role="status"
        className="flex items-start gap-3"
      >
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700">
          <CheckCircle2 size={22} />
        </div>

        <div>
          <h2 className="text-sm font-semibold text-[var(--dm-text-primary)]">
            Cleaned dataset created successfully
          </h2>

          <p className="mt-1 text-sm leading-6 text-[var(--dm-text-secondary)]">
            Your original dataset has not been
            modified.
          </p>

          <p className="mt-1 text-xs leading-5 text-[var(--dm-text-muted)]">
            The cleaned dataset is now available
            in your dataset library. Your source
            dataset remains active until you
            select the new dataset.
          </p>
        </div>
      </div>

      {result.filename && (
        <div className="rounded-md bg-[var(--dm-surface-muted)] p-3">
          <p className="text-xs text-[var(--dm-text-muted)]">
            New dataset
          </p>

          <p className="mt-1 break-words text-sm font-medium text-[var(--dm-text-primary)]">
            {result.filename}
          </p>
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        <Metric
          label="New dataset rows"
          value={after.total_rows}
        />

        <Metric
          label="New dataset columns"
          value={after.total_columns}
        />
      </div>

      <div>
        <p className="mb-2 text-xs font-medium text-[var(--dm-text-primary)]">
          Dataset ID
        </p>

        <p className="break-all rounded-md border border-[var(--dm-border)] bg-[var(--dm-surface-muted)] p-3 font-mono text-xs text-[var(--dm-text-secondary)]">
          {result.dataset_id}
        </p>
      </div>

      <div className="flex flex-wrap justify-end border-t border-[var(--dm-border)] pt-4">
        <button
          type="button"
          disabled={disabled}
          onClick={onOpenDataset}
          className={primaryButtonClass}
        >
          Open cleaned dataset

          <ArrowRight size={16} />
        </button>
      </div>
    </section>
  );
}

function CleaningPreview({ preview }) {
  if (!preview) return null;

  const summary =
    preview.summary || preview;

  const before = preview.before || {};
  const after = preview.after || {};

  const originalRows =
    summary.original_rows ??
    before.total_rows;

  const remainingRows =
    summary.remaining_rows ??
    after.total_rows;

  const rowsRemoved =
    summary.rows_removed ??
    (
      originalRows != null &&
      remainingRows != null
        ? originalRows - remainingRows
        : null
    );

  const cellsModified =
    summary.cells_modified;

  return (
    <Section
      title="Cleaning Preview"
      description="Review the expected impact before creating a cleaned dataset."
    >
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Metric
          label="Original rows"
          value={originalRows}
        />

        <Metric
          label="Remaining rows"
          value={remainingRows}
        />

        <Metric
          label="Rows removed"
          value={rowsRemoved}
        />

        <Metric
          label="Cells modified"
          value={cellsModified}
        />
      </div>

      <div className="mt-5 overflow-x-auto rounded-lg border border-[var(--dm-border)]">
        <table className="w-full min-w-[400px] text-left text-sm">
          <thead className="bg-[var(--dm-surface-muted)]">
            <tr>
              <th
                scope="col"
                className="px-4 py-3 font-medium text-[var(--dm-text-secondary)]"
              >
                Metric
              </th>

              <th
                scope="col"
                className="px-4 py-3 font-medium text-[var(--dm-text-secondary)]"
              >
                Before
              </th>

              <th
                scope="col"
                className="px-4 py-3 font-medium text-[var(--dm-text-secondary)]"
              >
                After
              </th>
            </tr>
          </thead>

          <tbody>
            {[
              {
                label: "Total rows",
                before: originalRows,
                after: remainingRows,
              },
              {
                label: "Total columns",
                before: before.total_columns,
                after: after.total_columns,
              },
              {
                label: "Missing values",
                before:
                  before.total_missing_values ??
                  before.missing_values,
                after:
                  after.total_missing_values ??
                  after.missing_values,
              },
              {
                label: "Duplicate rows",
                before: before.duplicate_rows,
                after: after.duplicate_rows,
              },
            ].map((item) => (
              <tr
                key={item.label}
                className="border-t border-[var(--dm-border)]"
              >
                <td className="px-4 py-3 text-[var(--dm-text-secondary)]">
                  {item.label}
                </td>

                <td className="px-4 py-3 tabular-nums text-[var(--dm-text-primary)]">
                  {formatNumber(item.before)}
                </td>

                <td className="px-4 py-3 tabular-nums text-[var(--dm-text-primary)]">
                  {formatNumber(item.after)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="mt-5 flex items-start gap-3 rounded-lg border border-[var(--dm-border)] bg-[var(--dm-surface-muted)] p-4">
        <ShieldCheck
          size={19}
          className="mt-0.5 shrink-0 text-[var(--dm-brand)]"
        />

        <p className="text-xs leading-6 text-[var(--dm-text-secondary)]">
          This is a preview only. No changes have
          been made to your original dataset.
          Applying the operations will create a
          separate cleaned dataset.
        </p>
      </div>
    </Section>
  );
}

export default function CleaningPage() {
  const datasetId =
    localStorage.getItem(
      "datamind_dataset_id"
    );

  const filename =
    localStorage.getItem(
      "datamind_filename"
    );

  const PREVIEW_REQUEST = "cleaning.preview";
  const APPLY_REQUEST = "cleaning.apply";

  const isRequestPending = () =>
    isWorkspaceRequestPending(
      datasetId,
      PREVIEW_REQUEST
    ) ||
    isWorkspaceRequestPending(
      datasetId,
      APPLY_REQUEST
    );

  const [loadingColumns, setLoadingColumns] =
    useState(Boolean(datasetId));

  const [columnError, setColumnError] =
    useState("");

  const [reloadKey, setReloadKey] =
    useState(0);

  const [removeDuplicates, setRemoveDuplicates] =
    useWorkspaceState(
      datasetId,
      "cleaning.removeDuplicates",
      false
    );

  const [removeMissingRows, setRemoveMissingRows] =
    useWorkspaceState(
      datasetId,
      "cleaning.removeMissingRows",
      false
    );

  const [missingRules, setMissingRules] =
    useWorkspaceState(
      datasetId,
      "cleaning.missingRules",
      []
    );

  const [outlierRules, setOutlierRules] =
    useWorkspaceState(
      datasetId,
      "cleaning.outlierRules",
      []
    );

  const [preview, setPreview] =
    useWorkspaceState(
      datasetId,
      "cleaning.preview",
      null
    );

  const loadingPreview = useWorkspaceRequest(
    datasetId,
    PREVIEW_REQUEST
  );

  const applying = useWorkspaceRequest(
    datasetId,
    APPLY_REQUEST
  );

  const [error, setError] =
    useWorkspaceState(
      datasetId,
      "cleaning.error",
      ""
    );

  const [success, setSuccess] =
    useWorkspaceState(
      datasetId,
      "cleaning.success",
      null
    );

  const [newMissingColumn, setNewMissingColumn] =
    useWorkspaceState(
      datasetId,
      "cleaning.newMissingColumn",
      ""
    );

  const [newMissingStrategy, setNewMissingStrategy] =
    useWorkspaceState(
      datasetId,
      "cleaning.newMissingStrategy",
      "mean"
    );

  const [newMissingValue, setNewMissingValue] =
    useWorkspaceState(
      datasetId,
      "cleaning.newMissingValue",
      ""
    );

  const [newOutlierColumn, setNewOutlierColumn] =
    useWorkspaceState(
      datasetId,
      "cleaning.newOutlierColumn",
      ""
    );

  const [newOutlierAction, setNewOutlierAction] =
    useWorkspaceState(
      datasetId,
      "cleaning.newOutlierAction",
      "cap"
    );

  const [newOutlierMultiplier, setNewOutlierMultiplier] =
    useWorkspaceState(
      datasetId,
      "cleaning.newOutlierMultiplier",
      "1.5"
    );

  const [availableColumns, setAvailableColumns] =
    useState([]);

  const [numericalColumns, setNumericalColumns] =
    useState([]);

  const isBusy =
    loadingPreview || applying;

  // Load available dataset columns.
  useEffect(() => {
    if (!datasetId) return;

    let cancelled = false;

    async function loadColumnOptions() {
      setLoadingColumns(true);
      setColumnError("");

      try {
        const response =
          await getDatasetQuality(datasetId, {
            forceRefresh: reloadKey > 0,
          });

        const quality = response?.quality;

        if (
          !quality ||
          !Array.isArray(quality.columns)
        ) {
          throw new Error(
            "Invalid dataset column information received."
          );
        }

        const columns = quality.columns;

        const available = columns
          .map((column) => column.column_name)
          .filter(
            (column) =>
              typeof column === "string" &&
              column.length > 0
          );

        const numerical = Array.isArray(
          quality.column_types?.numerical
        )
          ? quality.column_types.numerical
          : columns
              .filter(
                (column) =>
                  column.classification ===
                  "numerical"
              )
              .map(
                (column) =>
                  column.column_name
              );

        if (!cancelled) {
          setAvailableColumns(available);

          setNumericalColumns(
            numerical.filter((column) =>
              available.includes(column)
            )
          );
        }
      } catch (err) {
        if (!cancelled) {
          setColumnError(
            getErrorMessage(
              err,
              "Unable to load dataset columns."
            )
          );
        }
      } finally {
        if (!cancelled) {
          setLoadingColumns(false);
        }
      }
    }

    loadColumnOptions();

    return () => {
      cancelled = true;
    };
  }, [datasetId, reloadKey]);

  // Build the existing backend cleaning payload.
  const cleaningConfig = useMemo(
    () => ({
      remove_duplicates: removeDuplicates,

      remove_missing_rows: removeMissingRows,

      missing_values: missingRules.map(
        (rule) => ({
          column: rule.column,

          strategy: rule.strategy,

          ...(rule.strategy === "constant"
            ? { value: rule.value }
            : {}),
        })
      ),

      outlier_rules: outlierRules.map(
        (rule) => ({
          column: rule.column,

          action: rule.action,

          method: "iqr",

          multiplier: Number(
            rule.multiplier
          ),
        })
      ),
    }),
    [
      removeDuplicates,
      removeMissingRows,
      missingRules,
      outlierRules,
    ]
  );

  const operationCount =
    Number(removeDuplicates) +
    Number(removeMissingRows) +
    missingRules.length +
    outlierRules.length;

  const hasOperations =
    operationCount > 0;

  // Clear outdated results whenever
  // configured operations change.
  function invalidatePreview() {
    setPreview(null);
    setSuccess(null);
    setError("");
  }

  function handleRemoveDuplicates(value) {
    if (isRequestPending()) return;

    setRemoveDuplicates(value);

    invalidatePreview();
  }

  function handleRemoveMissingRows(value) {
    if (isRequestPending()) return;

    setRemoveMissingRows(value);

    invalidatePreview();
  }

  // Add a missing-value treatment rule.
  function addMissingRule() {
    if (
      isRequestPending() ||
      !newMissingColumn
    ) {
      return;
    }

    if (
      !availableColumns.includes(
        newMissingColumn
      )
    ) {
      setError(
        "Select a valid dataset column."
      );

      return;
    }

    if (
      missingRules.some(
        (rule) =>
          rule.column === newMissingColumn
      )
    ) {
      setError(
        "A missing-value rule already exists for this column."
      );

      return;
    }

    if (
      ["mean", "median"].includes(
        newMissingStrategy
      ) &&
      !numericalColumns.includes(
        newMissingColumn
      )
    ) {
      setError(
        "Mean and median require a numerical column. Use mode or a custom value for other columns."
      );

      return;
    }

    if (
      newMissingStrategy === "constant" &&
      !newMissingValue.trim()
    ) {
      setError(
        "Enter a value for the constant fill strategy."
      );

      return;
    }

    setMissingRules((current) => [
      ...current,
      {
        column: newMissingColumn,

        strategy: newMissingStrategy,

        value: newMissingValue,
      },
    ]);

    setNewMissingColumn("");
    setNewMissingValue("");

    invalidatePreview();
  }

  function removeMissingRule(index) {
    if (isRequestPending()) return;

    setMissingRules((current) =>
      current.filter(
        (_, ruleIndex) =>
          ruleIndex !== index
      )
    );

    invalidatePreview();
  }

  // Add an IQR outlier treatment rule.
  function addOutlierRule() {
    if (
      isRequestPending() ||
      !newOutlierColumn
    ) {
      return;
    }

    if (
      !numericalColumns.includes(
        newOutlierColumn
      )
    ) {
      setError(
        "Outlier treatment requires a numerical column."
      );

      return;
    }

    if (
      outlierRules.some(
        (rule) =>
          rule.column === newOutlierColumn
      )
    ) {
      setError(
        "An outlier rule already exists for this column."
      );

      return;
    }

    const multiplier = Number(
      newOutlierMultiplier
    );

    if (
      !Number.isFinite(multiplier) ||
      multiplier < 0.1 ||
      multiplier > 5
    ) {
      setError(
        "The IQR multiplier must be between 0.1 and 5."
      );

      return;
    }

    setOutlierRules((current) => [
      ...current,
      {
        column: newOutlierColumn,

        action: newOutlierAction,

        multiplier,
      },
    ]);

    setNewOutlierColumn("");

    invalidatePreview();
  }

  function removeOutlierRule(index) {
    if (isRequestPending()) return;

    setOutlierRules((current) =>
      current.filter(
        (_, ruleIndex) =>
          ruleIndex !== index
      )
    );

    invalidatePreview();
  }

  // Reset the cleaning configuration.
  function resetCleaningRules() {
    if (isRequestPending()) return;

    setRemoveDuplicates(false);
    setRemoveMissingRows(false);

    setMissingRules([]);
    setOutlierRules([]);

    setNewMissingColumn("");
    setNewMissingStrategy("mean");
    setNewMissingValue("");

    setNewOutlierColumn("");
    setNewOutlierAction("cap");
    setNewOutlierMultiplier("1.5");

    invalidatePreview();
  }

  // Generate a cleaning preview.
  async function handlePreview() {
    if (isRequestPending()) {
      return;
    }

    if (!datasetId) {
      setError(
        "No dataset found. Please upload a dataset first."
      );

      return;
    }

    if (!hasOperations) {
      setError(
        "Select at least one cleaning operation."
      );

      return;
    }

    const token = beginWorkspaceRequest(
      datasetId,
      PREVIEW_REQUEST
    );

    if (!token) return;
    setError("");
    setSuccess(null);
    setPreview(null);

    try {
      const response =
        await previewDatasetCleaning(
          datasetId,
          cleaningConfig
        );

      if (!isWorkspaceRequestCurrent(
        datasetId,
        PREVIEW_REQUEST,
        token
      )) return;

      if (
        !response?.success ||
        !response.preview ||
        typeof response.preview !== "object" ||
        Array.isArray(response.preview)
      ) {
        throw new Error(
          "Cleaning preview could not be generated."
        );
      }

      setPreview(response.preview);
    } catch (err) {
      if (!isWorkspaceRequestCurrent(
        datasetId,
        PREVIEW_REQUEST,
        token
      )) return;

      setPreview(null);

      setError(
        getErrorMessage(
          err,
          "Unable to generate cleaning preview."
        )
      );
    } finally {
      endWorkspaceRequest(
        datasetId,
        PREVIEW_REQUEST,
        token
      );
    }
  }

  // Apply cleaning and create a new dataset.
  async function handleApply() {
    if (isRequestPending()) {
      return;
    }

    if (!datasetId || !preview) {
      setError(
        "Generate a cleaning preview before applying changes."
      );

      return;
    }

    const confirmed = window.confirm(
      "Apply these cleaning operations? A new cleaned dataset will be created. Your original dataset will remain unchanged."
    );

    if (!confirmed) {
      return;
    }

    const token = beginWorkspaceRequest(
      datasetId,
      APPLY_REQUEST
    );

    if (!token) return;
    setError("");
    setSuccess(null);

    try {
      const response =
        await applyDatasetCleaning(
          datasetId,
          cleaningConfig
        );



      if (!isWorkspaceRequestCurrent(
        datasetId,
        APPLY_REQUEST,
        token
      )) return;

      if (
        !response?.success ||
        typeof response.dataset_id !==
          "string" ||
        !response.dataset_id.trim()
      ) {
        throw new Error(
          "Dataset cleaning could not be completed. Check your dataset library before retrying."
        );
      }

      setSuccess(response);

      setPreview(null);

      // Refresh the global dataset library
      // without changing the active dataset.
      window.dispatchEvent(
        new Event("datamind:dataset-changed")
      );
    } catch (err) {
      if (!isWorkspaceRequestCurrent(
        datasetId,
        APPLY_REQUEST,
        token
      )) return;

      setError(
        getErrorMessage(
          err,
          "Unable to clean dataset."
        )
      );
    } finally {
      endWorkspaceRequest(
        datasetId,
        APPLY_REQUEST,
        token
      );
    }
  }

  // Activate the cleaned dataset only
  // when explicitly requested.
  function handleOpenCleanedDataset() {
    if (
      isRequestPending() ||
      !success?.dataset_id
    ) {
      return;
    }

    localStorage.setItem(
      "datamind_dataset_id",
      success.dataset_id
    );

    if (success.filename) {
      localStorage.setItem(
        "datamind_filename",
        success.filename
      );
    } else {
      localStorage.removeItem(
        "datamind_filename"
      );
    }

    // Synchronize the application without
    // reloading the entire browser.
    window.dispatchEvent(
      new Event("datamind:dataset-changed")
    );
  }

  // Missing dataset state.
  if (!datasetId) {
    return (
      <StateMessage
        type="empty"
        title="No dataset selected"
        message="Upload or select a dataset before using Data Cleaning."
      />
    );
  }

  // Dataset column loading state.
  if (loadingColumns) {
    return (
      <StateMessage
        type="loading"
        title="Loading dataset columns"
        message="Preparing the available cleaning operations."
      />
    );
  }

  // Dataset column loading error.
  if (columnError) {
    return (
      <StateMessage
        type="error"
        title="Unable to load dataset columns"
        message={columnError}
        onRetry={() =>
          setReloadKey(
            (previous) => previous + 1
          )
        }
      />
    );
  }

  if (!availableColumns.length) {
    return (
      <StateMessage
        type="empty"
        title="No columns available"
        message="The selected dataset does not contain available columns for cleaning."
      />
    );
  }

  return (
    <div className="mx-auto max-w-7xl space-y-7 pb-10">

      {/* Page Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <h1 className="text-2xl font-semibold tracking-tight text-[var(--dm-text-primary)]">
            Data Cleaning
          </h1>

          <p className="mt-2 text-sm leading-6 text-[var(--dm-text-secondary)]">
            Configure cleaning operations,
            review their impact and create a
            cleaned dataset.
          </p>

          {filename && (
            <p className="mt-2 break-words text-xs text-[var(--dm-text-muted)]">
              Source dataset:{" "}

              <span className="font-medium text-[var(--dm-text-secondary)]">
                {filename}
              </span>
            </p>
          )}
        </div>

        <button
          type="button"
          disabled={isBusy}
          onClick={resetCleaningRules}
          className={secondaryButtonClass}
        >
          <RefreshCw size={16} />

          Reset rules
        </button>
      </div>

      {/* Error Notification */}
      <ErrorMessage message={error} />

      {/* Successful Cleaning Result */}
      <CleaningSuccess
        result={success}
        disabled={isBusy}
        onOpenDataset={
          handleOpenCleanedDataset
        }
      />

      {/* Cleaning Configuration */}
      <fieldset
        disabled={isBusy}
        className="min-w-0 space-y-7"
      >

        {/* Basic Cleaning */}
        <Section
          title="Basic Cleaning"
          description="Remove duplicate records or rows containing missing values."
        >
          <div className="grid gap-3 md:grid-cols-2">
            <Toggle
              checked={removeDuplicates}
              disabled={isBusy}
              onChange={
                handleRemoveDuplicates
              }
              label="Remove duplicate rows"
              description="Keep one occurrence of each exact duplicate record."
            />

            <Toggle
              checked={removeMissingRows}
              disabled={isBusy}
              onChange={
                handleRemoveMissingRows
              }
              label="Remove rows with missing values"
              description="Remove rows containing NULL, NaN or empty string values."
            />
          </div>
        </Section>

        {/* Missing Value Treatment */}
        <Section
          title="Missing Value Treatment"
          description="Fill missing values in selected columns using statistical or custom strategies."
        >
          <div className="grid gap-3 md:grid-cols-3">

            {/* Missing Value Column */}
            <div className="min-w-0">
              <label className="mb-2 block text-xs font-medium text-[var(--dm-text-secondary)]">
                Column
              </label>

              <ColumnSelect
                value={newMissingColumn}
                onChange={
                  setNewMissingColumn
                }
                columns={availableColumns}
                disabled={isBusy}
              />
            </div>

            {/* Fill Strategy */}
            <div>
              <label className="mb-2 block text-xs font-medium text-[var(--dm-text-secondary)]">
                Fill strategy
              </label>

              <select
                aria-label="Fill strategy"
                value={newMissingStrategy}
                disabled={isBusy}
                onChange={(event) =>
                  setNewMissingStrategy(
                    event.target.value
                  )
                }
                className={inputClass}
              >
                <option value="mean">
                  Mean
                </option>

                <option value="median">
                  Median
                </option>

                <option value="mode">
                  Mode
                </option>

                <option value="constant">
                  Custom value
                </option>
              </select>
            </div>

            {/* Constant Fill Value */}
            {newMissingStrategy ===
              "constant" && (
              <div>
                <label className="mb-2 block text-xs font-medium text-[var(--dm-text-secondary)]">
                  Custom value
                </label>

                <input
                  aria-label="Custom fill value"
                  value={newMissingValue}
                  disabled={isBusy}
                  onChange={(event) =>
                    setNewMissingValue(
                      event.target.value
                    )
                  }
                  placeholder="Enter fill value"
                  className={inputClass}
                />
              </div>
            )}
          </div>

          <button
            type="button"
            onClick={addMissingRule}
            disabled={
              !newMissingColumn || isBusy
            }
            className={`${secondaryButtonClass} mt-4`}
          >
            <Plus size={16} />

            Add fill rule
          </button>

          {/* Configured Missing Value Rules */}
          {missingRules.length > 0 ? (
            <div className="mt-5 overflow-x-auto rounded-lg border border-[var(--dm-border)]">
              <table className="w-full min-w-[480px] text-left text-sm">
                <thead className="bg-[var(--dm-surface-muted)]">
                  <tr>
                    <th
                      scope="col"
                      className="px-4 py-3 font-medium text-[var(--dm-text-secondary)]"
                    >
                      Column
                    </th>

                    <th
                      scope="col"
                      className="px-4 py-3 font-medium text-[var(--dm-text-secondary)]"
                    >
                      Strategy
                    </th>

                    <th
                      scope="col"
                      className="px-4 py-3 font-medium text-[var(--dm-text-secondary)]"
                    >
                      Value
                    </th>

                    <th
                      scope="col"
                      className="px-4 py-3 text-right font-medium text-[var(--dm-text-secondary)]"
                    >
                      Action
                    </th>
                  </tr>
                </thead>

                <tbody>
                  {missingRules.map(
                    (rule, index) => (
                      <tr
                        key={rule.column}
                        className="border-t border-[var(--dm-border)]"
                      >
                        <td className="px-4 py-3 font-medium text-[var(--dm-text-primary)]">
                          {rule.column}
                        </td>

                        <td className="px-4 py-3 capitalize text-[var(--dm-text-secondary)]">
                          {rule.strategy}
                        </td>

                        <td className="px-4 py-3 text-[var(--dm-text-secondary)]">
                          {rule.strategy ===
                          "constant"
                            ? rule.value
                            : "—"}
                        </td>

                        <td className="px-4 py-3 text-right">
                          <button
                            type="button"
                            disabled={isBusy}
                            onClick={() =>
                              removeMissingRule(
                                index
                              )
                            }
                            aria-label={`Remove fill rule for ${rule.column}`}
                            className="rounded-md p-2 text-[var(--dm-text-muted)] transition hover:bg-red-50 hover:text-red-600 disabled:opacity-50"
                          >
                            <Trash2 size={16} />
                          </button>
                        </td>
                      </tr>
                    )
                  )}
                </tbody>
              </table>
            </div>
          ) : (
            <EmptyState>
              No missing-value rules configured.
            </EmptyState>
          )}
        </Section>

        {/* Outlier Treatment */}
        <Section
          title="Outlier Treatment"
          description="Remove or cap numerical outliers using the interquartile range (IQR) method."
        >
          {numericalColumns.length > 0 ? (
            <>
              <div className="grid gap-3 md:grid-cols-3">

                {/* Numerical Column */}
                <div className="min-w-0">
                  <label className="mb-2 block text-xs font-medium text-[var(--dm-text-secondary)]">
                    Numerical column
                  </label>

                  <ColumnSelect
                    value={newOutlierColumn}
                    onChange={
                      setNewOutlierColumn
                    }
                    columns={numericalColumns}
                    disabled={isBusy}
                    label="Select numerical column"
                  />
                </div>

                {/* Outlier Action */}
                <div>
                  <label className="mb-2 block text-xs font-medium text-[var(--dm-text-secondary)]">
                    Treatment
                  </label>

                  <select
                    aria-label="Outlier treatment"
                    value={newOutlierAction}
                    disabled={isBusy}
                    onChange={(event) =>
                      setNewOutlierAction(
                        event.target.value
                      )
                    }
                    className={inputClass}
                  >
                    <option value="cap">
                      Cap outliers
                    </option>

                    <option value="remove">
                      Remove outlier rows
                    </option>
                  </select>
                </div>

                {/* IQR Multiplier */}
                <div>
                  <label className="mb-2 block text-xs font-medium text-[var(--dm-text-secondary)]">
                    IQR multiplier
                  </label>

                  <input
                    aria-label="IQR multiplier"
                    type="number"
                    min="0.1"
                    max="5"
                    step="0.1"
                    value={newOutlierMultiplier}
                    disabled={isBusy}
                    onChange={(event) =>
                      setNewOutlierMultiplier(
                        event.target.value
                      )
                    }
                    className={inputClass}
                  />
                </div>
              </div>

              <p className="mt-3 text-xs leading-5 text-[var(--dm-text-muted)]">
                The standard IQR multiplier is
                1.5. Smaller values identify
                more outliers, while larger
                values are less restrictive.
              </p>

              <button
                type="button"
                disabled={
                  !newOutlierColumn || isBusy
                }
                onClick={addOutlierRule}
                className={`${secondaryButtonClass} mt-4`}
              >
                <Plus size={16} />

                Add outlier rule
              </button>
            </>
          ) : (
            <EmptyState>
              No numerical columns are available
              for outlier treatment.
            </EmptyState>
          )}

          {/* Configured Outlier Rules */}
          {outlierRules.length > 0 ? (
            <div className="mt-5 overflow-x-auto rounded-lg border border-[var(--dm-border)]">
              <table className="w-full min-w-[480px] text-left text-sm">
                <thead className="bg-[var(--dm-surface-muted)]">
                  <tr>
                    <th
                      scope="col"
                      className="px-4 py-3 font-medium text-[var(--dm-text-secondary)]"
                    >
                      Column
                    </th>

                    <th
                      scope="col"
                      className="px-4 py-3 font-medium text-[var(--dm-text-secondary)]"
                    >
                      Treatment
                    </th>

                    <th
                      scope="col"
                      className="px-4 py-3 font-medium text-[var(--dm-text-secondary)]"
                    >
                      Method
                    </th>

                    <th
                      scope="col"
                      className="px-4 py-3 font-medium text-[var(--dm-text-secondary)]"
                    >
                      Multiplier
                    </th>

                    <th
                      scope="col"
                      className="px-4 py-3 text-right font-medium text-[var(--dm-text-secondary)]"
                    >
                      Action
                    </th>
                  </tr>
                </thead>

                <tbody>
                  {outlierRules.map(
                    (rule, index) => (
                      <tr
                        key={rule.column}
                        className="border-t border-[var(--dm-border)]"
                      >
                        <td className="px-4 py-3 font-medium text-[var(--dm-text-primary)]">
                          {rule.column}
                        </td>

                        <td className="px-4 py-3 capitalize text-[var(--dm-text-secondary)]">
                          {rule.action}
                        </td>

                        <td className="px-4 py-3 text-[var(--dm-text-secondary)]">
                          IQR
                        </td>

                        <td className="px-4 py-3 tabular-nums text-[var(--dm-text-secondary)]">
                          {rule.multiplier}
                        </td>

                        <td className="px-4 py-3 text-right">
                          <button
                            type="button"
                            disabled={isBusy}
                            onClick={() =>
                              removeOutlierRule(
                                index
                              )
                            }
                            aria-label={`Remove outlier rule for ${rule.column}`}
                            className="rounded-md p-2 text-[var(--dm-text-muted)] transition hover:bg-red-50 hover:text-red-600 disabled:opacity-50"
                          >
                            <Trash2 size={16} />
                          </button>
                        </td>
                      </tr>
                    )
                  )}
                </tbody>
              </table>
            </div>
          ) : (
            numericalColumns.length > 0 && (
              <EmptyState>
                No outlier rules configured.
              </EmptyState>
            )
          )}
        </Section>
      </fieldset>

      {/* Cleaning Operation Controls */}
      <section className="rounded-lg border border-[var(--dm-border)] bg-white p-5 shadow-[var(--dm-shadow-sm)]">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex items-start gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-[var(--dm-brand-subtle)] text-[var(--dm-brand)]">
              <WandSparkles size={20} />
            </div>

            <div>
              <h3 className="text-sm font-semibold text-[var(--dm-text-primary)]">
                Cleaning operations
              </h3>

              <p className="mt-1 text-xs leading-5 text-[var(--dm-text-muted)]">
                {operationCount}{" "}
                {operationCount === 1
                  ? "operation"
                  : "operations"}{" "}
                configured. Generate a preview
                before applying changes.
              </p>
            </div>
          </div>

          <div className="flex flex-col gap-3 sm:flex-row">
            <button
              type="button"
              disabled={
                !hasOperations || isBusy
              }
              onClick={handlePreview}
              className={secondaryButtonClass}
            >
              {loadingPreview ? (
                <LoaderCircle
                  size={16}
                  className="animate-spin"
                />
              ) : (
                <ClipboardCheck size={16} />
              )}

              {loadingPreview
                ? "Generating preview..."
                : "Preview cleaning"}
            </button>

            <button
              type="button"
              disabled={
                !preview ||
                !hasOperations ||
                isBusy
              }
              onClick={handleApply}
              className={primaryButtonClass}
            >
              {applying ? (
                <LoaderCircle
                  size={16}
                  className="animate-spin"
                />
              ) : (
                <WandSparkles size={16} />
              )}

              {applying
                ? "Applying cleaning..."
                : "Apply cleaning"}
            </button>
          </div>
        </div>

        {isBusy && (
          <div
            role="status"
            className="mt-4 flex items-start gap-3 rounded-md border border-[var(--dm-border)] bg-[var(--dm-surface-muted)] p-4"
          >
            <LoaderCircle
              size={18}
              className="mt-0.5 shrink-0 animate-spin text-[var(--dm-brand)]"
            />

            <div>
              <p className="text-sm font-medium text-[var(--dm-text-primary)]">
                {applying
                  ? "Creating cleaned dataset"
                  : "Analyzing cleaning operations"}
              </p>

              <p className="mt-1 text-xs leading-5 text-[var(--dm-text-muted)]">
                {applying
                  ? "Applying the configured rules and saving a separate dataset."
                  : "Calculating the expected impact of your cleaning rules."}
              </p>
            </div>
          </div>
        )}
      </section>

      {/* Cleaning Preview */}
      <CleaningPreview preview={preview} />

      {/* Data Protection Information */}
      <section className="flex items-start gap-3 rounded-lg border border-[var(--dm-border)] bg-white p-5">
        <ShieldCheck
          size={21}
          className="mt-0.5 shrink-0 text-[var(--dm-brand)]"
        />

        <div>
          <h3 className="text-sm font-semibold text-[var(--dm-text-primary)]">
            Original data protection
          </h3>

          <p className="mt-1 text-xs leading-6 text-[var(--dm-text-secondary)]">
            Cleaning operations create a new
            dataset rather than modifying the
            original file. You can continue
            using the original dataset or
            select the cleaned version from
            the global dataset selector.
          </p>
        </div>
      </section>
    </div>
  );
}