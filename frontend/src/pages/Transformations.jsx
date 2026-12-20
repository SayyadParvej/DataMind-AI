import useWorkspaceState, {
  useWorkspaceRequest,
} from "../hooks/useWorkspaceState";

import {
  beginWorkspaceRequest,
  endWorkspaceRequest,
  isWorkspaceRequestCurrent,
  isWorkspaceRequestPending,
} from "../services/cache/workspaceState";



import {
  useEffect,
  useMemo,
  useState,
} from "react";

import {
  ArrowDown,
  ArrowUp,
  ArrowRight,
  Plus,
  Trash2,
  RefreshCw,
  WandSparkles,
  Eye,
  CheckCircle2,
  AlertCircle,
  ShieldCheck,
  LoaderCircle,
} from "lucide-react";

import {
  previewDatasetTransformations,
  applyDatasetTransformations,
} from "../services/api/transformations";

import { getDatasetQuality } from "../services/api/quality";

import StateMessage from "../components/StateMessage";

const emptyConfig = () => ({
  type_conversions: [],
  text_transformations: [],
  date_extractions: [],
  rename_columns: [],
  drop_columns: [],
  column_order: [],
  derived_columns: [],
});

const inputClass =
  "w-full min-w-0 rounded-md border border-[var(--dm-border-strong)] bg-white px-3 py-2.5 text-sm text-[var(--dm-text-primary)] outline-none transition focus:border-[var(--dm-brand)] disabled:cursor-not-allowed disabled:opacity-50";

const buttonClass =
  "inline-flex items-center justify-center gap-2 rounded-md px-4 py-2.5 text-sm font-medium transition disabled:cursor-not-allowed disabled:opacity-50";

const primaryButtonClass =
  `${buttonClass} bg-[var(--dm-brand)] text-white hover:bg-[var(--dm-brand-hover)]`;

const secondaryButtonClass =
  `${buttonClass} border border-[var(--dm-border-strong)] bg-white text-[var(--dm-text-primary)] hover:bg-[var(--dm-surface-muted)]`;

const textOperations = [
  ["trim", "Trim leading and trailing spaces"],
  ["lowercase", "Convert to lowercase"],
  ["uppercase", "Convert to uppercase"],
  ["collapse_whitespace", "Collapse whitespace"],
  ["remove_extra_spaces", "Remove repeated spaces"],
  ["null_if_empty", "Convert empty values to NULL"],
];

const targetTypes = [
  "integer",
  "bigint",
  "double",
  "varchar",
  "boolean",
  "date",
  "timestamp",
];

const dateParts = [
  "year",
  "quarter",
  "month",
  "month_name",
  "day",
  "day_name",
];

const derivedOperations = [
  "add",
  "subtract",
  "multiply",
  "divide",
  "concat",
  "constant",
];

function getErrorMessage(error, fallback) {
  return (
    error?.userMessage ||
    error?.message ||
    fallback
  );
}

function formatValue(value) {
  if (value === null || value === undefined) {
    return "—";
  }

  if (typeof value === "number") {
    return Number.isFinite(value)
      ? value.toLocaleString("en-IN", {
          maximumFractionDigits: 2,
        })
      : "—";
  }

  return String(value);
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

function TransformationRow({
  children,
  onRemove,
}) {
  return (
    <div className="grid min-w-0 grid-cols-1 items-start gap-3 rounded-lg border border-[var(--dm-border)] bg-[var(--dm-surface-muted)] p-3 md:grid-cols-[1fr_auto]">
      <div className="grid min-w-0 grid-cols-1 gap-3 md:grid-cols-2">
        {children}
      </div>

      <button
        type="button"
        onClick={onRemove}
        className="justify-self-end rounded-md p-2 text-[var(--dm-text-muted)] transition hover:bg-red-50 hover:text-red-600"
        title="Remove rule"
        aria-label="Remove transformation rule"
      >
        <Trash2 size={17} />
      </button>
    </div>
  );
}

function ColumnSelect({
  columns,
  value,
  onChange,
  label = "Select column",
}) {
  return (
    <select
      aria-label={label}
      className={inputClass}
      value={value}
      onChange={(event) =>
        onChange(event.target.value)
      }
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

function AddRuleButton({
  children,
  onClick,
  disabled,
}) {
  return (
    <button
      type="button"
      className={secondaryButtonClass}
      onClick={onClick}
      disabled={disabled}
    >
      <Plus size={16} />

      {children}
    </button>
  );
}

function Metric({
  label,
  value,
}) {
  return (
    <div className="min-w-0 rounded-lg border border-[var(--dm-border)] bg-white p-4">
      <p className="text-xs text-[var(--dm-text-muted)]">
        {label}
      </p>

      <p className="mt-2 break-words text-xl font-semibold tabular-nums text-[var(--dm-text-primary)]">
        {formatValue(value)}
      </p>
    </div>
  );
}

function TransformationSuccess({
  result,
  message,
  onOpenDataset,
  disabled,
}) {
  if (!result) return null;

  const summary =
    result.transformation_summary || {};

  const after = summary.after || {};

  return (
    <section className="space-y-5 rounded-xl border border-[var(--dm-border)] bg-white p-5 shadow-[var(--dm-shadow-sm)]">

      <div
        role="status"
        className="flex items-start gap-3"
      >
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700">
          <CheckCircle2 size={22} />
        </div>

        <div>
          <h2 className="text-sm font-semibold text-[var(--dm-text-primary)]">
            Transformed dataset created successfully
          </h2>

          <p className="mt-1 text-sm leading-6 text-[var(--dm-text-secondary)]">
            {message ||
              "Your transformations have been applied successfully."}
          </p>

          <p className="mt-1 text-xs leading-5 text-[var(--dm-text-muted)]">
            Your original dataset remains unchanged.
            The new dataset is available in your
            dataset library.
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

      {(after.total_rows != null ||
        after.total_columns != null) && (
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
      )}

      <div>
        <p className="mb-2 text-xs font-medium text-[var(--dm-text-primary)]">
          Dataset ID
        </p>

        <p className="break-all rounded-md border border-[var(--dm-border)] bg-[var(--dm-surface-muted)] p-3 font-mono text-xs text-[var(--dm-text-secondary)]">
          {result.dataset_id}
        </p>
      </div>

      <div className="flex flex-wrap items-center justify-end border-t border-[var(--dm-border)] pt-4">
        <button
          type="button"
          onClick={onOpenDataset}
          disabled={disabled}
          className={primaryButtonClass}
        >
          Open transformed dataset

          <ArrowRight size={16} />
        </button>
      </div>
    </section>
  );
}

export default function TransformationsPage() {
  const datasetId =
    localStorage.getItem(
      "datamind_dataset_id"
    ) || "";

  const filename =
    localStorage.getItem(
      "datamind_filename"
    ) || "";

  const PREVIEW_REQUEST = "transformations.preview";
  const APPLY_REQUEST = "transformations.apply";

  const isRequestPending = () =>
    isWorkspaceRequestPending(
      datasetId,
      PREVIEW_REQUEST
    ) ||
    isWorkspaceRequestPending(
      datasetId,
      APPLY_REQUEST
    );

  const [columns, setColumns] =
    useState([]);

  const [loadingColumns, setLoadingColumns] =
    useState(Boolean(datasetId));

  const [columnError, setColumnError] =
    useState("");

  const [reloadKey, setReloadKey] =
    useState(0);

  const [config, setConfig] =
    useWorkspaceState(
      datasetId,
      "transformations.config",
      emptyConfig
    );

  const [preview, setPreview] =
    useWorkspaceState(
      datasetId,
      "transformations.preview",
      null
    );

  const [result, setResult] =
    useWorkspaceState(
      datasetId,
      "transformations.result",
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
      "transformations.error",
      ""
    );

  const [successMessage, setSuccessMessage] =
    useWorkspaceState(
      datasetId,
      "transformations.successMessage",
      ""
    );

  const loading =
    loadingPreview || applying;

  // Load available dataset columns.
  useEffect(() => {
    if (!datasetId) return;

    let cancelled = false;

    const loadColumns = async () => {
      setLoadingColumns(true);
      setColumnError("");
      setColumns([]);

      try {
        const response =
          await getDatasetQuality(datasetId, {
            forceRefresh: reloadKey > 0,
          });

        const quality =
          response?.quality || response;

        if (!Array.isArray(quality?.columns)) {
          throw new Error(
            "Invalid dataset column information received."
          );
        }

        const availableColumns =
          quality.columns
            .map((item) =>
              typeof item === "string"
                ? item
                : item?.column_name
            )
            .filter(
              (item) =>
                typeof item === "string" &&
                item.length > 0
            );

        if (!cancelled) {
          setColumns(availableColumns);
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
    };

    loadColumns();

    return () => {
      cancelled = true;
    };
  }, [datasetId, reloadKey]);

  // Invalidate outdated transformation results.
  const invalidatePreview = () => {
    setPreview(null);
    setResult(null);
    setError("");
    setSuccessMessage("");
  };

  // Update an existing transformation rule.
  const updateRule = (
    category,
    index,
    field,
    value
  ) => {
    if (isRequestPending()) return;

    setConfig((previous) => ({
      ...previous,

      [category]: previous[category].map(
        (rule, i) =>
          i === index
            ? {
                ...rule,
                [field]: value,
              }
            : rule
      ),
    }));

    invalidatePreview();
  };

  // Add a transformation rule.
  const addRule = (category, rule) => {
    if (isRequestPending()) return;

    setConfig((previous) => ({
      ...previous,

      [category]: [
        ...previous[category],
        rule,
      ],
    }));

    invalidatePreview();
  };

  // Remove a transformation rule.
  const removeRule = (category, index) => {
    if (isRequestPending()) return;

    setConfig((previous) => ({
      ...previous,

      [category]: previous[category].filter(
        (_, i) => i !== index
      ),
    }));

    invalidatePreview();
  };

  // Select columns to remove.
  const handleDropColumn = (
    column,
    checked
  ) => {
    if (isRequestPending()) return;

    setConfig((previous) => ({
      ...previous,

      drop_columns: checked
        ? [
            ...new Set([
              ...previous.drop_columns,
              column,
            ]),
          ]
        : previous.drop_columns.filter(
            (item) => item !== column
          ),

      // Reset the ordering when drop selections
      // change to avoid an outdated column order.
      column_order: [],
    }));

    invalidatePreview();
  };

  // Change the order of columns.
  const handleColumnOrder = (
    index,
    direction
  ) => {
    if (isRequestPending()) return;

    const next = [
      ...config.column_order,
    ];

    const target = index + direction;

    if (
      target < 0 ||
      target >= next.length
    ) {
      return;
    }

    [next[index], next[target]] = [
      next[target],
      next[index],
    ];

    setConfig((previous) => ({
      ...previous,

      column_order: next,
    }));

    invalidatePreview();
  };

  // Initialize column ordering.
  const initializeColumnOrder = () => {
    if (isRequestPending()) return;

    setConfig((previous) => ({
      ...previous,

      column_order: columns.filter(
        (column) =>
          !previous.drop_columns.includes(
            column
          )
      ),
    }));

    invalidatePreview();
  };

  // Clear the configured column ordering.
  const clearColumnOrder = () => {
    if (isRequestPending()) return;

    setConfig((previous) => ({
      ...previous,

      column_order: [],
    }));

    invalidatePreview();
  };

  // Change a derived column operation.
  const handleDerivedOperation = (
    index,
    operation
  ) => {
    if (isRequestPending()) return;

    const defaultColumns =
      operation === "constant"
        ? []
        : [
            columns[0] || "",
            columns[1] || "",
          ];

    setConfig((previous) => ({
      ...previous,

      derived_columns:
        previous.derived_columns.map(
          (rule, i) => {
            if (i !== index) {
              return rule;
            }

            const updatedRule = {
              new_column: rule.new_column,
              operation,
              columns: defaultColumns,
            };

            if (operation === "constant") {
              updatedRule.value = "";
            }

            if (operation === "concat") {
              updatedRule.separator = "";
            }

            return updatedRule;
          }
        ),
    }));

    invalidatePreview();
  };

  // Reset all transformation rules.
  const resetRules = () => {
    if (isRequestPending()) return;

    setConfig(emptyConfig());

    invalidatePreview();
  };

  // Count configured transformation operations.
  const transformationCount = useMemo(
    () =>
      config.type_conversions.length +
      config.text_transformations.length +
      config.date_extractions.length +
      config.rename_columns.length +
      config.drop_columns.length +
      config.derived_columns.length +
      (
        config.column_order.length > 0
          ? 1
          : 0
      ),
    [config]
  );

  // Validate configured transformation rules.
  const validateConfig = () => {
    if (transformationCount === 0) {
      return "Add at least one transformation before previewing.";
    }

    for (const rule of config.type_conversions) {
      if (!rule.column) {
        return "Select a column for every type conversion.";
      }
    }

    for (const rule of config.text_transformations) {
      if (!rule.column) {
        return "Select a column for every text transformation.";
      }

      if (!rule.operations.length) {
        return "Select at least one text operation for every text rule.";
      }
    }

    for (const rule of config.date_extractions) {
      if (!rule.source_column) {
        return "Select a source column for every date extraction.";
      }

      if (!rule.new_column.trim()) {
        return "Enter a new column name for every date extraction.";
      }
    }

    for (const rule of config.rename_columns) {
      if (!rule.old_name) {
        return "Select a column for every rename rule.";
      }

      if (!rule.new_name.trim()) {
        return "Enter a new name for every rename rule.";
      }
    }

    for (const rule of config.derived_columns) {
      if (!rule.new_column.trim()) {
        return "Enter a name for every derived column.";
      }

      if (rule.operation === "constant") {
        if (
          rule.value === undefined ||
          rule.value === null ||
          rule.value === ""
        ) {
          return "Enter a value for every constant column.";
        }

        continue;
      }

      if (
        !Array.isArray(rule.columns) ||
        rule.columns.length < 2 ||
        rule.columns.some(
          (column) => !column
        )
      ) {
        return "Select at least two source columns for every non-constant derived column.";
      }

      if (
        new Set(rule.columns).size !==
        rule.columns.length
      ) {
        return "Select distinct source columns for each derived column.";
      }
    }

    return "";
  };

  // Build the existing backend request payload.
  const buildPayload = () => ({
    ...config,

    type_conversions:
      config.type_conversions.map(
        (rule) => {
          const updatedRule = {
            ...rule,
          };

          if (
            !["date", "timestamp"].includes(
              updatedRule.target_type
            ) ||
            !updatedRule.date_format?.trim()
          ) {
            delete updatedRule.date_format;
          }

          return updatedRule;
        }
      ),

    column_order: config.column_order,
  });

  // Generate a transformation preview.
  const handlePreview = async () => {
    if (isRequestPending()) {
      return;
    }

    setError("");
    setSuccessMessage("");
    setResult(null);
    setPreview(null);

    if (!datasetId) {
      setError(
        "Please upload or select a dataset first."
      );

      return;
    }

    const validationError =
      validateConfig();

    if (validationError) {
      setError(validationError);

      return;
    }

    const token = beginWorkspaceRequest(
      datasetId,
      PREVIEW_REQUEST
    );

    if (!token) return;

    try {
      const response =
        await previewDatasetTransformations(
          datasetId,
          buildPayload()
        );

      if (!isWorkspaceRequestCurrent(
        datasetId,
        PREVIEW_REQUEST,
        token
      )) return;

      if (
        !response ||
        response.success === false
      ) {
        throw new Error(
          "Transformation preview could not be generated."
        );
      }

      const previewData =
        response.preview || response;

      if (
        typeof previewData !== "object" ||
        Array.isArray(previewData)
      ) {
        throw new Error(
          "Invalid transformation preview received."
        );
      }

      setPreview(previewData);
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
          "Unable to generate transformation preview."
        )
      );
    } finally {
      endWorkspaceRequest(
        datasetId,
        PREVIEW_REQUEST,
        token
      );
    }
  };

  // Apply transformations and create a new dataset.
  const handleApply = async () => {
    if (isRequestPending()) {
      return;
    }

    if (!datasetId || !preview) {
      setError(
        "Generate a preview before applying transformations."
      );

      return;
    }

    const validationError =
      validateConfig();

    if (validationError) {
      setError(validationError);

      return;
    }

    const confirmed = window.confirm(
      "Apply these transformations? A new transformed dataset will be created. Your original dataset will remain unchanged."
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
    setSuccessMessage("");
    setResult(null);

    try {
      const response =
        await applyDatasetTransformations(
          datasetId,
          buildPayload()
        );



      if (!isWorkspaceRequestCurrent(
        datasetId,
        APPLY_REQUEST,
        token
      )) return;

      if (
        !response ||
        response.success === false ||
        typeof response.dataset_id !==
          "string" ||
        !response.dataset_id.trim()
      ) {
        throw new Error(
          "The server did not return a valid new dataset ID. Check your dataset library before retrying."
        );
      }

      // Preserve the source dataset selection.
      // Do not update localStorage here.

      setConfig(emptyConfig());

      setPreview(null);

      setResult(response);

      setSuccessMessage(
        "Transformations applied successfully. Open the new dataset when you are ready."
      );

      // Refresh the Header dataset library.
      // The active dataset remains unchanged.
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
          "Unable to apply transformations."
        )
      );
    } finally {
      endWorkspaceRequest(
        datasetId,
        APPLY_REQUEST,
        token
      );
    }
  };

  // Explicitly activate the transformed dataset.
  const handleOpenTransformedDataset = () => {
    if (
      isRequestPending() ||
      !result?.dataset_id
    ) {
      return;
    }

    localStorage.setItem(
      "datamind_dataset_id",
      result.dataset_id
    );

    if (result.filename) {
      localStorage.setItem(
        "datamind_filename",
        result.filename
      );
    } else {
      localStorage.removeItem(
        "datamind_filename"
      );
    }

    // Synchronize the global application.
    // App.jsx remounts the dataset-dependent page.
    window.dispatchEvent(
      new Event("datamind:dataset-changed")
    );
  };

  const previewSummary =
    preview?.summary ||
    preview?.after ||
    {};

  // Empty dataset state.
  if (!datasetId) {
    return (
      <StateMessage
        type="empty"
        title="No dataset selected"
        message="Upload or select a dataset before using Data Transformations."
      />
    );
  }

  // Dataset loading state.
  if (loadingColumns) {
    return (
      <StateMessage
        type="loading"
        title="Preparing data transformations"
        message="Loading dataset columns and available transformation options."
      />
    );
  }

  // Dataset loading error state.
  if (columnError) {
    return (
      <StateMessage
        type="error"
        title="Unable to load dataset"
        message={columnError}
        onRetry={() =>
          setReloadKey(
            (previous) => previous + 1
          )
        }
      />
    );
  }

  // Empty columns state.
  if (!columns.length) {
    return (
      <StateMessage
        type="empty"
        title="No columns available"
        message="The selected dataset does not contain any available columns."
      />
    );
  }

  return (
    <div className="mx-auto max-w-7xl space-y-7 pb-10">

      {/* Page Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <WandSparkles
              size={22}
              className="text-[var(--dm-brand)]"
            />

            <h1 className="text-2xl font-semibold tracking-tight text-[var(--dm-text-primary)]">
              Data Transformations
            </h1>
          </div>

          <p className="mt-2 text-sm leading-6 text-[var(--dm-text-secondary)]">
            Prepare, standardize and reshape
            your dataset.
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
          onClick={resetRules}
          disabled={loading}
          className={secondaryButtonClass}
        >
          <RefreshCw size={16} />

          Reset rules
        </button>
      </div>

      {/* Operation Error */}
      {error && (
        <div
          role="alert"
          className="flex items-start gap-3 rounded-lg border border-red-200 bg-red-50 p-4"
        >
          <AlertCircle
            size={18}
            className="mt-0.5 shrink-0 text-red-600"
          />

          <p className="min-w-0 break-words text-sm leading-6 text-red-700">
            {error}
          </p>
        </div>
      )}

      {/* Successful Transformation Result */}
      <TransformationSuccess
        result={result}
        message={successMessage}
        disabled={loading}
        onOpenDataset={
          handleOpenTransformedDataset
        }
      />

      {/* Transformation Configuration */}
      <fieldset
        disabled={loading}
        className="min-w-0 space-y-7"
      >

        {/* 1. Data Type Conversion */}
        <Section
          title="1. Data type conversion"
          description="Convert columns into the required data type."
        >
          <div className="space-y-3">
            {config.type_conversions.map(
              (rule, index) => (
                <TransformationRow
                  key={index}
                  onRemove={() =>
                    removeRule(
                      "type_conversions",
                      index
                    )
                  }
                >
                  <ColumnSelect
                    columns={columns}
                    value={rule.column}
                    onChange={(value) =>
                      updateRule(
                        "type_conversions",
                        index,
                        "column",
                        value
                      )
                    }
                  />

                  <select
                    aria-label="Target data type"
                    className={inputClass}
                    value={rule.target_type}
                    onChange={(event) =>
                      updateRule(
                        "type_conversions",
                        index,
                        "target_type",
                        event.target.value
                      )
                    }
                  >
                    {targetTypes.map((type) => (
                      <option
                        key={type}
                        value={type}
                      >
                        {type}
                      </option>
                    ))}
                  </select>

                  {["date", "timestamp"].includes(
                    rule.target_type
                  ) && (
                    <input
                      aria-label="Date format"
                      className={inputClass}
                      placeholder="Optional format, e.g. %d-%m-%Y"
                      value={
                        rule.date_format || ""
                      }
                      onChange={(event) =>
                        updateRule(
                          "type_conversions",
                          index,
                          "date_format",
                          event.target.value
                        )
                      }
                    />
                  )}
                </TransformationRow>
              )
            )}

            <AddRuleButton
              disabled={!columns.length}
              onClick={() =>
                addRule(
                  "type_conversions",
                  {
                    column: columns[0] || "",
                    target_type: "varchar",
                  }
                )
              }
            >
              Add conversion
            </AddRuleButton>
          </div>
        </Section>

        {/* 2. Text Standardization */}
        <Section
          title="2. Text standardization"
          description="Clean text values using one or more operations."
        >
          <div className="space-y-3">
            {config.text_transformations.map(
              (rule, index) => (
                <TransformationRow
                  key={index}
                  onRemove={() =>
                    removeRule(
                      "text_transformations",
                      index
                    )
                  }
                >
                  <ColumnSelect
                    columns={columns}
                    value={rule.column}
                    onChange={(value) =>
                      updateRule(
                        "text_transformations",
                        index,
                        "column",
                        value
                      )
                    }
                  />

                  <div className="space-y-3 rounded-lg border border-[var(--dm-border)] bg-white p-3 text-sm">
                    {textOperations.map(
                      ([value, label]) => (
                        <label
                          key={value}
                          className="flex cursor-pointer items-start gap-2 text-[var(--dm-text-secondary)]"
                        >
                          <input
                            type="checkbox"
                            className="mt-0.5 h-4 w-4 shrink-0 accent-[var(--dm-brand)]"
                            checked={
                              rule.operations.includes(
                                value
                              )
                            }
                            onChange={(event) => {
                              const operations =
                                event.target.checked
                                  ? [
                                      ...rule.operations,
                                      value,
                                    ]
                                  : rule.operations.filter(
                                      (item) =>
                                        item !== value
                                    );

                              updateRule(
                                "text_transformations",
                                index,
                                "operations",
                                operations
                              );
                            }}
                          />

                          <span>
                            {label}
                          </span>
                        </label>
                      )
                    )}
                  </div>
                </TransformationRow>
              )
            )}

            <AddRuleButton
              disabled={!columns.length}
              onClick={() =>
                addRule(
                  "text_transformations",
                  {
                    column: columns[0] || "",
                    operations: ["trim"],
                  }
                )
              }
            >
              Add text rule
            </AddRuleButton>
          </div>
        </Section>

        {/* 3. Date Extraction */}
        <Section
          title="3. Date extraction"
          description="Create new columns from date components."
        >
          <div className="space-y-3">
            {config.date_extractions.map(
              (rule, index) => (
                <TransformationRow
                  key={index}
                  onRemove={() =>
                    removeRule(
                      "date_extractions",
                      index
                    )
                  }
                >
                  <ColumnSelect
                    columns={columns}
                    value={rule.source_column}
                    label="Select source column"
                    onChange={(value) =>
                      updateRule(
                        "date_extractions",
                        index,
                        "source_column",
                        value
                      )
                    }
                  />

                  <input
                    aria-label="New date column name"
                    className={inputClass}
                    placeholder="New column name"
                    value={rule.new_column}
                    onChange={(event) =>
                      updateRule(
                        "date_extractions",
                        index,
                        "new_column",
                        event.target.value
                      )
                    }
                  />

                  <select
                    aria-label="Date component"
                    className={inputClass}
                    value={rule.part}
                    onChange={(event) =>
                      updateRule(
                        "date_extractions",
                        index,
                        "part",
                        event.target.value
                      )
                    }
                  >
                    {dateParts.map((part) => (
                      <option
                        key={part}
                        value={part}
                      >
                        {part.replaceAll("_", " ")}
                      </option>
                    ))}
                  </select>
                </TransformationRow>
              )
            )}

            <AddRuleButton
              disabled={!columns.length}
              onClick={() =>
                addRule(
                  "date_extractions",
                  {
                    source_column:
                      columns[0] || "",

                    new_column: "",

                    part: "year",
                  }
                )
              }
            >
              Add date extraction
            </AddRuleButton>
          </div>
        </Section>

        {/* 4. Column Management */}
        <Section
          title="4. Column management"
          description="Rename, remove or change the order of columns."
        >

          {/* Rename Columns */}
          <div className="space-y-3">
            {config.rename_columns.map(
              (rule, index) => (
                <TransformationRow
                  key={index}
                  onRemove={() =>
                    removeRule(
                      "rename_columns",
                      index
                    )
                  }
                >
                  <ColumnSelect
                    columns={columns}
                    value={rule.old_name}
                    onChange={(value) =>
                      updateRule(
                        "rename_columns",
                        index,
                        "old_name",
                        value
                      )
                    }
                  />

                  <input
                    aria-label="New column name"
                    className={inputClass}
                    placeholder="New column name"
                    value={rule.new_name}
                    onChange={(event) =>
                      updateRule(
                        "rename_columns",
                        index,
                        "new_name",
                        event.target.value
                      )
                    }
                  />
                </TransformationRow>
              )
            )}

            <AddRuleButton
              disabled={!columns.length}
              onClick={() =>
                addRule(
                  "rename_columns",
                  {
                    old_name:
                      columns[0] || "",

                    new_name: "",
                  }
                )
              }
            >
              Add rename rule
            </AddRuleButton>
          </div>

          {/* Drop Columns */}
          <div className="mt-6 border-t border-[var(--dm-border)] pt-5">
            <h3 className="mb-3 text-sm font-medium text-[var(--dm-text-primary)]">
              Drop columns
            </h3>

            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {columns.map((column) => (
                <label
                  key={column}
                  className="flex min-w-0 cursor-pointer items-center gap-2 rounded-md border border-[var(--dm-border)] p-3 text-sm text-[var(--dm-text-secondary)]"
                >
                  <input
                    type="checkbox"
                    className="h-4 w-4 shrink-0 accent-[var(--dm-brand)]"
                    checked={
                      config.drop_columns.includes(
                        column
                      )
                    }
                    onChange={(event) =>
                      handleDropColumn(
                        column,
                        event.target.checked
                      )
                    }
                  />

                  <span
                    title={column}
                    className="truncate"
                  >
                    {column}
                  </span>
                </label>
              ))}
            </div>

            <p className="mt-3 text-xs leading-5 text-[var(--dm-text-muted)]">
              Drop selections refer to final
              column names after renaming and
              creation. Apply complex rename
              and drop operations separately
              if required.
            </p>
          </div>

          {/* Column Ordering */}
          <div className="mt-6 border-t border-[var(--dm-border)] pt-5">
            <h3 className="mb-3 text-sm font-medium text-[var(--dm-text-primary)]">
              Column order
            </h3>

            {config.column_order.length === 0 && (
              <p className="text-xs leading-5 text-[var(--dm-text-muted)]">
                Initialize the column order to
                rearrange the remaining columns.
              </p>
            )}

            <div className="space-y-2">
              {config.column_order.map(
                (column, index) => (
                  <div
                    key={column}
                    className="flex min-w-0 items-center justify-between gap-3 rounded-md border border-[var(--dm-border)] px-3 py-2 text-sm"
                  >
                    <div className="flex min-w-0 items-center gap-3">
                      <span className="w-6 shrink-0 text-xs tabular-nums text-[var(--dm-text-muted)]">
                        {index + 1}
                      </span>

                      <span
                        title={column}
                        className="truncate text-[var(--dm-text-primary)]"
                      >
                        {column}
                      </span>
                    </div>

                    <div className="flex shrink-0 gap-1">
                      <button
                        type="button"
                        className="rounded-md p-2 text-[var(--dm-text-muted)] hover:bg-[var(--dm-surface-muted)] disabled:opacity-30"
                        disabled={index === 0}
                        onClick={() =>
                          handleColumnOrder(
                            index,
                            -1
                          )
                        }
                        title="Move column up"
                        aria-label={`Move ${column} up`}
                      >
                        <ArrowUp size={16} />
                      </button>

                      <button
                        type="button"
                        className="rounded-md p-2 text-[var(--dm-text-muted)] hover:bg-[var(--dm-surface-muted)] disabled:opacity-30"
                        disabled={
                          index ===
                          config.column_order.length - 1
                        }
                        onClick={() =>
                          handleColumnOrder(
                            index,
                            1
                          )
                        }
                        title="Move column down"
                        aria-label={`Move ${column} down`}
                      >
                        <ArrowDown size={16} />
                      </button>
                    </div>
                  </div>
                )
              )}
            </div>

            <div className="mt-4 flex flex-wrap gap-3">
              <button
                type="button"
                className={secondaryButtonClass}
                onClick={initializeColumnOrder}
              >
                <RefreshCw size={15} />

                Use current column order
              </button>

              {config.column_order.length > 0 && (
                <button
                  type="button"
                  className={secondaryButtonClass}
                  onClick={clearColumnOrder}
                >
                  <Trash2 size={15} />

                  Clear column order
                </button>
              )}
            </div>

            <p className="mt-3 text-xs leading-5 text-[var(--dm-text-muted)]">
              When creating or renaming columns,
              apply those changes before
              configuring the final column order
              if necessary.
            </p>
          </div>
        </Section>

        {/* 5. Derived Columns */}
        <Section
          title="5. Derived columns"
          description="Create new columns using existing column values."
        >
          <div className="space-y-3">
            {config.derived_columns.map(
              (rule, index) => (
                <TransformationRow
                  key={index}
                  onRemove={() =>
                    removeRule(
                      "derived_columns",
                      index
                    )
                  }
                >
                  <input
                    aria-label="Derived column name"
                    className={inputClass}
                    placeholder="New column name"
                    value={rule.new_column}
                    onChange={(event) =>
                      updateRule(
                        "derived_columns",
                        index,
                        "new_column",
                        event.target.value
                      )
                    }
                  />

                  <select
                    aria-label="Derived column operation"
                    className={inputClass}
                    value={rule.operation}
                    onChange={(event) =>
                      handleDerivedOperation(
                        index,
                        event.target.value
                      )
                    }
                  >
                    {derivedOperations.map(
                      (operation) => (
                        <option
                          key={operation}
                          value={operation}
                        >
                          {operation}
                        </option>
                      )
                    )}
                  </select>

                  {rule.operation !== "constant" && (
                    <div className="space-y-2">
                      {rule.columns.map(
                        (column, columnIndex) => (
                          <div
                            key={columnIndex}
                            className="flex min-w-0 gap-2"
                          >
                            <ColumnSelect
                              columns={columns}
                              value={column}
                              label={`Source column ${columnIndex + 1}`}
                              onChange={(value) => {
                                const next = [
                                  ...rule.columns,
                                ];

                                next[columnIndex] =
                                  value;

                                updateRule(
                                  "derived_columns",
                                  index,
                                  "columns",
                                  next
                                );
                              }}
                            />

                            {rule.operation ===
                              "concat" && (
                              <button
                                type="button"
                                disabled={
                                  rule.columns.length <= 2
                                }
                                className="shrink-0 rounded-md border border-[var(--dm-border)] px-3 text-[var(--dm-text-muted)] hover:bg-white disabled:opacity-40"
                                onClick={() =>
                                  updateRule(
                                    "derived_columns",
                                    index,
                                    "columns",
                                    rule.columns.filter(
                                      (_, i) =>
                                        i !== columnIndex
                                    )
                                  )
                                }
                                title="Remove column"
                                aria-label="Remove source column"
                              >
                                <Trash2 size={15} />
                              </button>
                            )}
                          </div>
                        )
                      )}

                      {rule.operation ===
                        "concat" && (
                        <button
                          type="button"
                          disabled={
                            rule.columns.length >= 10 ||
                            rule.columns.length >= columns.length
                          }
                          className="text-xs font-medium text-[var(--dm-brand)] hover:opacity-80 disabled:opacity-40"
                          onClick={() => {
                            const nextColumn =
                              columns.find(
                                (column) =>
                                  !rule.columns.includes(
                                    column
                                  )
                              ) || "";

                            updateRule(
                              "derived_columns",
                              index,
                              "columns",
                              [
                                ...rule.columns,
                                nextColumn,
                              ]
                            );
                          }}
                        >
                          + Add another column
                        </button>
                      )}
                    </div>
                  )}

                  {rule.operation ===
                    "constant" && (
                    <input
                      aria-label="Constant value"
                      className={inputClass}
                      placeholder="Constant value"
                      value={rule.value ?? ""}
                      onChange={(event) =>
                        updateRule(
                          "derived_columns",
                          index,
                          "value",
                          event.target.value
                        )
                      }
                    />
                  )}

                  {rule.operation ===
                    "concat" && (
                    <input
                      aria-label="Concatenation separator"
                      className={inputClass}
                      placeholder="Separator (optional)"
                      value={rule.separator || ""}
                      onChange={(event) =>
                        updateRule(
                          "derived_columns",
                          index,
                          "separator",
                          event.target.value
                        )
                      }
                    />
                  )}
                </TransformationRow>
              )
            )}

            <AddRuleButton
              disabled={!columns.length}
              onClick={() =>
                addRule(
                  "derived_columns",
                  columns.length >= 2
                    ? {
                        new_column: "",
                        operation: "add",
                        columns: [
                          columns[0],
                          columns[1],
                        ],
                      }
                    : {
                        new_column: "",
                        operation: "constant",
                        columns: [],
                        value: "",
                      }
                )
              }
            >
              Add derived column
            </AddRuleButton>
          </div>
        </Section>
      </fieldset>

      {/* Transformation Operation Controls */}
      <section className="rounded-lg border border-[var(--dm-border)] bg-white p-5 shadow-[var(--dm-shadow-sm)]">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex items-start gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-[var(--dm-surface-muted)] text-[var(--dm-brand)]">
              <WandSparkles size={20} />
            </div>

            <div>
              <h3 className="text-sm font-semibold text-[var(--dm-text-primary)]">
                Transformation operations
              </h3>

              <p className="mt-1 text-xs leading-5 text-[var(--dm-text-muted)]">
                {transformationCount}{" "}
                {transformationCount === 1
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
              onClick={handlePreview}
              disabled={
                loading ||
                loadingColumns ||
                transformationCount === 0
              }
              className={secondaryButtonClass}
            >
              {loadingPreview ? (
                <LoaderCircle
                  size={16}
                  className="animate-spin"
                />
              ) : (
                <Eye size={16} />
              )}

              {loadingPreview
                ? "Generating preview..."
                : "Generate preview"}
            </button>

            <button
              type="button"
              onClick={handleApply}
              disabled={
                loading ||
                !preview ||
                transformationCount === 0
              }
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
                ? "Applying transformations..."
                : "Apply transformations"}
            </button>
          </div>
        </div>

        {loading && (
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
                  ? "Creating transformed dataset"
                  : "Analyzing transformation operations"}
              </p>

              <p className="mt-1 text-xs leading-5 text-[var(--dm-text-muted)]">
                {applying
                  ? "Applying the configured transformations and saving a separate dataset."
                  : "Calculating the expected impact of your transformation rules."}
              </p>
            </div>
          </div>
        )}
      </section>

      {/* Transformation Preview */}
      {preview && (
        <Section
          title="Transformation preview"
          description="Review the planned changes before applying them."
        >
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Metric
              label="Original rows"
              value={
                previewSummary.original_rows ??
                preview.before?.total_rows
              }
            />

            <Metric
              label="Remaining rows"
              value={
                previewSummary.remaining_rows ??
                previewSummary.final_rows ??
                previewSummary.total_rows ??
                preview.after?.total_rows
              }
            />

            <Metric
              label="Final columns"
              value={
                previewSummary.final_columns ??
                previewSummary.total_columns ??
                preview.after?.total_columns
              }
            />

            <Metric
              label="Operations"
              value={transformationCount}
            />
          </div>

          {Array.isArray(preview.final_schema) && (
            <div className="mt-5">
              <h3 className="mb-3 text-sm font-medium text-[var(--dm-text-primary)]">
                Resulting columns
              </h3>

              <div className="overflow-x-auto rounded-lg border border-[var(--dm-border)]">
                <table className="w-full min-w-[350px] text-left text-sm">
                  <thead className="bg-[var(--dm-surface-muted)]">
                    <tr>
                      <th
                        scope="col"
                        className="w-16 px-4 py-3 font-medium text-[var(--dm-text-secondary)]"
                      >
                        No.
                      </th>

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
                        Data type
                      </th>
                    </tr>
                  </thead>

                  <tbody>
                    {preview.final_schema.map(
                      (item, index) => (
                        <tr
                          key={`${item.name}-${index}`}
                          className="border-t border-[var(--dm-border)]"
                        >
                          <td className="px-4 py-3 text-xs tabular-nums text-[var(--dm-text-muted)]">
                            {index + 1}
                          </td>

                          <td className="px-4 py-3 font-medium text-[var(--dm-text-primary)]">
                            {item.name}
                          </td>

                          <td className="px-4 py-3 text-[var(--dm-text-secondary)]">
                            <span className="rounded-md bg-[var(--dm-surface-muted)] px-2 py-1 font-mono text-xs">
                              {item.type ||
                                item.data_type ||
                                "Unknown"}
                            </span>
                          </td>
                        </tr>
                      )
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <div className="mt-5 flex items-start gap-3 rounded-lg border border-[var(--dm-border)] bg-[var(--dm-surface-muted)] p-4">
            <ShieldCheck
              size={19}
              className="mt-0.5 shrink-0 text-[var(--dm-brand)]"
            />

            <p className="text-xs leading-6 text-[var(--dm-text-secondary)]">
              This is a preview only. No changes
              have been made to your original
              dataset. Applying transformations
              will create a separate dataset.
            </p>
          </div>

          <div className="mt-5 flex justify-end">
            <button
              type="button"
              onClick={handleApply}
              disabled={loading}
              className={primaryButtonClass}
            >
              {applying ? (
                <LoaderCircle
                  size={16}
                  className="animate-spin"
                />
              ) : (
                <CheckCircle2 size={16} />
              )}

              {applying
                ? "Applying transformations..."
                : "Apply transformations"}

              {!applying && (
                <ArrowRight size={16} />
              )}
            </button>
          </div>
        </Section>
      )}

      {/* Original Data Protection */}
      <section className="flex items-start gap-3 rounded-lg border border-[var(--dm-border)] bg-white p-5">
        <ShieldCheck
          size={21}
          className="mt-0.5 shrink-0 text-[var(--dm-brand)]"
        />

        <div>
          <h3 className="text-sm font-semibold text-[var(--dm-text-primary)]">
            Original data protection
          </h3>

          <p className="mt-1 text-xs leading-6 text-[var(--dm-text-muted)]">
            Transformations create a new dataset
            rather than modifying the original
            file. You can continue using the
            source dataset or select the
            transformed version from the global
            dataset selector.
          </p>
        </div>
      </section>
    </div>
  );
}