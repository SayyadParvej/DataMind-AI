import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import {
  Upload as UploadIcon,
  FileSpreadsheet,
  X,
  File,
  CheckCircle2,
  AlertCircle,
  LoaderCircle,
  BarChart3,
  Database,
  RefreshCw,
  Info,
} from "lucide-react";

import { uploadDataset } from "../services/api/upload";

const MAX_CSV_FILE_SIZE = 500 * 1024 * 1024;
const MAX_XLSX_FILE_SIZE = 50 * 1024 * 1024;

const FILE_LIMITS = {
  csv: {
    maxSize: MAX_CSV_FILE_SIZE,
    label: "500 MB",
  },
  xlsx: {
    maxSize: MAX_XLSX_FILE_SIZE,
    label: "50 MB",
  },
};

const primaryButtonClass =
  "inline-flex items-center justify-center gap-2 rounded-md bg-[var(--dm-brand)] px-5 py-2.5 text-sm font-medium text-white transition hover:bg-[var(--dm-brand-hover)] disabled:cursor-not-allowed disabled:opacity-50";

const secondaryButtonClass =
  "inline-flex items-center justify-center gap-2 rounded-md border border-[var(--dm-border-strong)] bg-white px-4 py-2.5 text-sm font-medium text-[var(--dm-text-primary)] transition hover:bg-[var(--dm-surface-muted)] disabled:cursor-not-allowed disabled:opacity-50";

function formatFileSize(bytes) {
  if (
    typeof bytes !== "number" ||
    !Number.isFinite(bytes) ||
    bytes < 0
  ) {
    return "—";
  }

  if (bytes < 1024) {
    return `${bytes} B`;
  }

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }

  return `${(
    bytes /
    (1024 * 1024)
  ).toFixed(2)} MB`;
}

function formatNumber(value) {
  if (
    value === null ||
    value === undefined
  ) {
    return "—";
  }

  const number = Number(value);

  return Number.isFinite(number)
    ? number.toLocaleString("en-IN")
    : "—";
}

function getFileExtension(filename) {
  const name = String(filename || "");

  if (!name.includes(".")) {
    return "";
  }

  return name
    .split(".")
    .pop()
    .toLowerCase();
}

function validateFile(file) {
  if (!file) {
    return "Please select a file.";
  }

  const extension = getFileExtension(
    file.name
  );

  const limits = FILE_LIMITS[extension];

  if (
    !Object.prototype.hasOwnProperty.call(
      FILE_LIMITS,
      extension
    )
  ) {
    return "Only CSV and XLSX files are supported.";
  }

  if (file.size === 0) {
    return "The selected file is empty.";
  }

  if (file.size > limits.maxSize) {
    return `${extension.toUpperCase()} file size must not exceed ${limits.label}.`;
  }

  return "";
}

function UploadDropzone({
  fileInputRef,
  isDragging,
  isUploading,
  onDragOver,
  onDragLeave,
  onDrop,
  onFileChange,
}) {
  return (
    <div
      onDragOver={onDragOver}
      onDragLeave={onDragLeave}
      onDrop={onDrop}
      aria-busy={isUploading}
      className={`flex min-h-64 flex-col items-center justify-center rounded-lg border border-dashed px-5 py-10 text-center transition-colors ${
        isUploading
          ? "border-[var(--dm-border)] bg-[var(--dm-surface-muted)] opacity-70"
          : isDragging
            ? "border-[var(--dm-brand)] bg-[var(--dm-brand-subtle)]"
            : "border-[var(--dm-border-strong)] bg-[var(--dm-surface-muted)]"
      }`}
    >
      <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-white text-[var(--dm-brand)] shadow-sm">
        <UploadIcon
          size={23}
          strokeWidth={1.8}
        />
      </div>

      <h2 className="mt-5 text-sm font-semibold text-[var(--dm-text-primary)]">
        {isUploading
          ? "Dataset upload in progress"
          : isDragging
            ? "Drop your dataset here"
            : "Drag and drop your dataset here"}
      </h2>

      <p className="mt-2 text-xs text-[var(--dm-text-secondary)]">
        {isUploading
          ? "Please wait until the current upload finishes."
          : "Or select a file from your computer"}
      </p>

      <button
        type="button"
        disabled={isUploading}
        onClick={() =>
          fileInputRef.current?.click()
        }
        className={`${secondaryButtonClass} mt-5`}
      >
        Browse files
      </button>

      <input
        ref={fileInputRef}
        type="file"
        accept=".csv,.xlsx"
        disabled={isUploading}
        onChange={onFileChange}
        className="hidden"
      />

      <p className="mt-5 text-xs leading-5 text-[var(--dm-text-muted)]">
        CSV up to 500 MB · XLSX up to 50 MB
      </p>
    </div>
  );
}

function UploadError({
  message,
  onDismiss,
}) {
  if (!message) return null;

  return (
    <div
      role="alert"
      className="mt-4 flex items-start gap-3 rounded-lg border border-red-200 bg-red-50 px-4 py-3"
    >
      <AlertCircle
        size={18}
        className="mt-0.5 shrink-0 text-red-600"
      />

      <p className="min-w-0 flex-1 break-words text-sm leading-6 text-red-700">
        {message}
      </p>

      <button
        type="button"
        onClick={onDismiss}
        aria-label="Dismiss error"
        className="shrink-0 rounded-md p-1 text-red-500 transition hover:bg-red-100"
      >
        <X size={16} />
      </button>
    </div>
  );
}

function SelectedFileCard({
  file,
  isUploading,
  onRemove,
}) {
  if (!file) return null;

  const extension = getFileExtension(
    file.name
  );

  return (
    <div className="mt-5 flex items-center justify-between gap-3 rounded-lg border border-[var(--dm-border)] bg-white p-4">
      <div className="flex min-w-0 items-center gap-3">
        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-[var(--dm-brand-subtle)] text-[var(--dm-brand)]">
          <FileSpreadsheet size={21} />
        </div>

        <div className="min-w-0">
          <p
            title={file.name}
            className="truncate text-sm font-medium text-[var(--dm-text-primary)]"
          >
            {file.name}
          </p>

          <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-[var(--dm-text-muted)]">
            <span>
              {formatFileSize(file.size)}
            </span>

            <span>·</span>

            <span className="uppercase">
              {extension}
            </span>

            <span className="inline-flex items-center gap-1 text-emerald-700">
              <CheckCircle2 size={12} />

              File selected
            </span>
          </div>
        </div>
      </div>

      <button
        type="button"
        disabled={isUploading}
        onClick={onRemove}
        aria-label="Remove selected file"
        className="shrink-0 rounded-md p-2 text-[var(--dm-text-muted)] transition hover:bg-red-50 hover:text-red-600 disabled:cursor-not-allowed disabled:opacity-50"
      >
        <X size={18} />
      </button>
    </div>
  );
}

function UploadProgress({
  progress,
  isUploading,
}) {
  if (!isUploading) return null;

  const isProcessing = progress >= 100;

  return (
    <div
      role="status"
      className="mt-5 space-y-3 rounded-lg border border-[var(--dm-border)] bg-[var(--dm-surface-muted)] p-4"
    >
      <div className="flex items-start gap-3">
        <LoaderCircle
          size={20}
          className="mt-0.5 shrink-0 animate-spin text-[var(--dm-brand)]"
        />

        <div className="min-w-0 flex-1">
          <p className="text-sm font-medium text-[var(--dm-text-primary)]">
            {isProcessing
              ? "Processing dataset..."
              : "Uploading dataset..."}
          </p>

          <p className="mt-1 text-xs leading-5 text-[var(--dm-text-muted)]">
            {isProcessing
              ? "File transfer is complete. The backend is validating, storing and profiling your dataset."
              : "Transferring your selected file to the backend."}
          </p>
        </div>

        {!isProcessing && (
          <span className="text-sm font-semibold tabular-nums text-[var(--dm-brand)]">
            {progress}%
          </span>
        )}
      </div>

      <div
        role="progressbar"
        aria-label={
          isProcessing
            ? "Processing dataset"
            : "File upload progress"
        }
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={
          isProcessing
            ? undefined
            : progress
        }
        className="h-2 overflow-hidden rounded-full bg-[var(--dm-border)]"
      >
        {isProcessing ? (
          <div className="h-full w-full animate-pulse rounded-full bg-[var(--dm-brand)]" />
        ) : (
          <div
            className="h-full rounded-full bg-[var(--dm-brand)] transition-all duration-200"
            style={{
              width: `${progress}%`,
            }}
          />
        )}
      </div>

      <p className="text-xs leading-5 text-[var(--dm-text-muted)]">
        Large datasets may require additional
        processing time. Keep this page open
        until the upload is complete.
      </p>
    </div>
  );
}

function ResultStat({
  label,
  value,
  numeric = false,
}) {
  return (
    <div className="min-w-0 rounded-lg bg-[var(--dm-surface-muted)] p-4">
      <p className="text-xs text-[var(--dm-text-muted)]">
        {label}
      </p>

      <p
        className={`mt-2 break-words font-semibold text-[var(--dm-text-primary)] ${
          numeric
            ? "text-xl tabular-nums"
            : "text-sm"
        }`}
      >
        {value ?? "—"}
      </p>
    </div>
  );
}

function DataPreview({ preview }) {
  if (
    !Array.isArray(preview) ||
    !preview.length
  ) {
    return null;
  }

  const rows = preview.filter(
    (row) =>
      row &&
      typeof row === "object" &&
      !Array.isArray(row)
  );

  if (!rows.length) return null;

  const columns = [
    ...new Set(
      rows.flatMap((row) =>
        Object.keys(row)
      )
    ),
  ];

  if (!columns.length) return null;

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-semibold text-[var(--dm-text-primary)]">
          Data preview
        </h3>

        <span className="text-xs text-[var(--dm-text-muted)]">
          {rows.length} preview rows ·{" "}
          {columns.length} columns
        </span>
      </div>

      <div className="max-h-[400px] overflow-auto rounded-lg border border-[var(--dm-border)]">
        <table className="w-full min-w-max text-left text-xs">
          <thead className="sticky top-0 z-10 bg-[var(--dm-surface-muted)]">
            <tr>
              <th
                scope="col"
                className="border-b border-[var(--dm-border)] px-4 py-3 font-semibold text-[var(--dm-text-muted)]"
              >
                #
              </th>

              {columns.map((column) => (
                <th
                  key={column}
                  scope="col"
                  className="whitespace-nowrap border-b border-[var(--dm-border)] px-4 py-3 font-semibold text-[var(--dm-text-secondary)]"
                >
                  {column}
                </th>
              ))}
            </tr>
          </thead>

          <tbody>
            {rows.map((row, rowIndex) => (
              <tr
                key={rowIndex}
                className="border-b border-[var(--dm-border)] transition hover:bg-slate-50 last:border-0"
              >
                <td className="px-4 py-3 tabular-nums text-[var(--dm-text-muted)]">
                  {rowIndex + 1}
                </td>

                {columns.map((column) => {
                  const value = row[column];

                  const isMissing =
                    value === null ||
                    value === undefined;

                  const displayValue =
                    isMissing
                      ? "—"
                      : String(value);

                  return (
                    <td
                      key={column}
                      title={
                        isMissing
                          ? "Missing value"
                          : displayValue
                      }
                      className={`max-w-[280px] truncate px-4 py-3 ${
                        isMissing
                          ? "text-[var(--dm-text-muted)]"
                          : "text-[var(--dm-text-secondary)]"
                      }`}
                    >
                      {displayValue}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="mt-2 text-xs leading-5 text-[var(--dm-text-muted)]">
        This preview contains a sample of your
        uploaded dataset, not the entire file.
      </p>
    </div>
  );
}

function UploadSuccess({
  result,
  onUploadAnother,
  onOpenAnalysis,
  onOpenDatasets,
}) {
  const overview =
    result.profile?.overview || {};

  const rowCount =
    overview.total_rows ??
    result.row_count;

  const columnCount =
    overview.total_columns ??
    result.column_count;

  return (
    <section className="space-y-6 rounded-xl border border-[var(--dm-border)] bg-white p-5 shadow-sm sm:p-6">

      {/* Success Heading */}
      <div
        role="status"
        className="flex items-start gap-3"
      >
        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700">
          <CheckCircle2 size={23} />
        </div>

        <div>
          <h2 className="text-base font-semibold text-[var(--dm-text-primary)]">
            Dataset uploaded successfully
          </h2>

          <p className="mt-1 text-sm leading-6 text-[var(--dm-text-secondary)]">
            {result.message ||
              "Your dataset is ready for analysis."}
          </p>

          <p className="mt-2 text-xs leading-5 text-[var(--dm-text-muted)]">
            Open Analysis to explore this dataset
            or view it in your dataset library.
          </p>
        </div>
      </div>

      {/* Dataset Statistics */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <ResultStat
          label="Filename"
          value={result.filename}
        />

        <ResultStat
          label="Total rows"
          value={formatNumber(rowCount)}
          numeric
        />

        <ResultStat
          label="Total columns"
          value={formatNumber(columnCount)}
          numeric
        />
      </div>

      {/* Dataset ID */}
      <div>
        <p className="mb-2 text-xs font-semibold text-[var(--dm-text-primary)]">
          Dataset ID
        </p>

        <p className="break-all rounded-md border border-[var(--dm-border)] bg-[var(--dm-surface-muted)] p-3 font-mono text-xs text-[var(--dm-text-secondary)]">
          {result.dataset_id}
        </p>
      </div>

      {/* Dataset Preview */}
      <DataPreview
        preview={result.preview}
      />

      {/* Success Actions */}
      <div className="flex flex-col gap-3 border-t border-[var(--dm-border)] pt-5 sm:flex-row sm:flex-wrap sm:justify-end">
        <button
          type="button"
          onClick={onUploadAnother}
          className={secondaryButtonClass}
        >
          <UploadIcon size={16} />

          Upload another
        </button>

        <button
          type="button"
          onClick={onOpenDatasets}
          className={secondaryButtonClass}
        >
          <Database size={16} />

          View datasets
        </button>

        <button
          type="button"
          onClick={onOpenAnalysis}
          className={primaryButtonClass}
        >
          <BarChart3 size={16} />

          Open analysis
        </button>
      </div>
    </section>
  );
}

function UploadInformation() {
  const information = [
    "Upload CSV or Excel (.xlsx) files.",
    "CSV files: maximum 500 MB and 5 million rows.",
    "XLSX files: maximum 50 MB and 100,000 rows.",
    "Datasets can contain up to 200 columns.",
    "Datasets must contain at least one data row and one column.",
    "For Excel files, only the first worksheet is imported.",
    "Uploaded datasets are validated and stored in Parquet format.",
  ];

  return (
    <section className="rounded-xl border border-[var(--dm-border)] bg-white p-5">
      <div className="flex items-center gap-2">
        <Info
          size={17}
          className="text-[var(--dm-brand)]"
        />

        <h3 className="text-sm font-semibold text-[var(--dm-text-primary)]">
          Before you upload
        </h3>
      </div>

      <ul className="mt-4 space-y-3">
        {information.map((item) => (
          <li
            key={item}
            className="flex items-start gap-2 text-xs leading-5 text-[var(--dm-text-secondary)]"
          >
            <File
              size={14}
              className="mt-0.5 shrink-0 text-[var(--dm-text-muted)]"
            />

            <span>{item}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function UploadPage() {
  const navigate = useNavigate();

  const fileInputRef = useRef(null);

  const uploadInProgress = useRef(false);

  const [selectedFile, setSelectedFile] =
    useState(null);

  const [error, setError] =
    useState("");

  const [isDragging, setIsDragging] =
    useState(false);

  const [isUploading, setIsUploading] =
    useState(false);

  const [uploadProgress, setUploadProgress] =
    useState(0);

  const [uploadResult, setUploadResult] =
    useState(null);

  const [uploadFailed, setUploadFailed] =
    useState(false);

  // Reset the upload form.
  function resetUploadForm() {
    if (uploadInProgress.current) {
      return;
    }

    setSelectedFile(null);
    setError("");
    setUploadResult(null);
    setUploadProgress(0);
    setUploadFailed(false);
    setIsDragging(false);

    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  }

  // Validate and select exactly one file.
  function selectFiles(files) {
    if (uploadInProgress.current) {
      return;
    }

    const selectedFiles = Array.from(
      files || []
    );

    if (!selectedFiles.length) {
      return;
    }

    setSelectedFile(null);
    setUploadResult(null);
    setUploadProgress(0);
    setUploadFailed(false);
    setError("");

    if (selectedFiles.length > 1) {
      setError(
        "Please select only one dataset at a time."
      );

      return;
    }

    const file = selectedFiles[0];

    const validationError =
      validateFile(file);

    if (validationError) {
      setError(validationError);

      return;
    }

    setSelectedFile(file);
  }

  // Handle file picker.
  function handleFileChange(event) {
    selectFiles(event.target.files);

    event.target.value = "";
  }

  // Handle drag-over.
  function handleDragOver(event) {
    event.preventDefault();

    if (uploadInProgress.current) {
      event.dataTransfer.dropEffect = "none";

      return;
    }

    event.dataTransfer.dropEffect = "copy";

    setIsDragging(true);
  }

  // Handle drag-leave.
  function handleDragLeave(event) {
    if (
      event.relatedTarget instanceof Node &&
      event.currentTarget.contains(
        event.relatedTarget
      )
    ) {
      return;
    }

    setIsDragging(false);
  }

  // Handle dropped files.
  function handleDrop(event) {
    event.preventDefault();

    setIsDragging(false);

    if (uploadInProgress.current) {
      return;
    }

    selectFiles(
      event.dataTransfer.files
    );
  }

  // Upload dataset to the backend.
  async function handleUpload() {
    if (
      !selectedFile ||
      uploadInProgress.current ||
      uploadResult
    ) {
      return;
    }

    const validationError =
      validateFile(selectedFile);

    if (validationError) {
      setError(validationError);

      return;
    }

    const fileToUpload = selectedFile;

    uploadInProgress.current = true;

    setIsUploading(true);
    setIsDragging(false);
    setError("");
    setUploadFailed(false);
    setUploadProgress(0);
    setUploadResult(null);

    try {
      const result = await uploadDataset(
        fileToUpload,
        (percentage) => {
          const value = Number(percentage);

          if (!Number.isFinite(value)) {
            return;
          }

          const normalizedProgress =
            Math.min(
              100,
              Math.max(
                0,
                Math.round(value)
              )
            );

          setUploadProgress(
            (previous) =>
              Math.max(
                previous,
                normalizedProgress
              )
          );
        }
      );

      if (
        result?.success === false ||
        typeof result?.dataset_id !==
          "string" ||
        !result.dataset_id.trim()
      ) {
        throw new Error(
          "The server did not return a valid dataset ID. Check your dataset library before uploading again."
        );
      }

      const normalizedResult = {
        ...result,

        filename:
          result.filename ||
          fileToUpload.name,
      };

      setUploadProgress(100);

      setUploadResult(normalizedResult);

      // Store the newly uploaded dataset.
      localStorage.setItem(
        "datamind_dataset_id",
        normalizedResult.dataset_id
      );

      localStorage.setItem(
        "datamind_filename",
        normalizedResult.filename
      );

      // Immediately synchronize the application.
      window.dispatchEvent(
        new Event("datamind:dataset-changed")
      );

      // Do not dispatch the dataset change event
      // here. The current App route key would
      // remount this page and remove its result.
      //
      // Synchronization occurs when the user
      // opens Analysis, Datasets, or starts
      // another upload.
    } catch (err) {
      setUploadFailed(true);

      setError(
        err?.userMessage ||
          err?.message ||
          "Unable to upload dataset. Please try again."
      );
    } finally {
      uploadInProgress.current = false;

      setIsUploading(false);
    }
  }

  // Synchronize the uploaded dataset with
  // the global application selector.
  function synchronizeUploadedDataset() {
    if (!uploadResult?.dataset_id) {
      return;
    }

    localStorage.setItem(
      "datamind_dataset_id",
      uploadResult.dataset_id
    );

    localStorage.setItem(
      "datamind_filename",
      uploadResult.filename
    );

    window.dispatchEvent(
      new Event("datamind:dataset-changed")
    );
  }

  // Navigate to the selected dataset analysis.
  function handleOpenAnalysis() {
    synchronizeUploadedDataset();

    navigate("/analysis");
  }

  // Navigate to dataset management.
  function handleOpenDatasets() {
    synchronizeUploadedDataset();

    navigate("/datasets");
  }

  // Prepare another dataset upload.
  function handleUploadAnother() {
    synchronizeUploadedDataset();

    resetUploadForm();
  }

  return (
    <div className="mx-auto max-w-5xl space-y-7 pb-10">

      {/* Page Heading */}
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-[var(--dm-text-primary)]">
          Upload dataset
        </h1>

        <p className="mt-2 text-sm leading-6 text-[var(--dm-text-secondary)]">
          Import your data to begin automated
          analysis and visualization.
        </p>
      </div>

      {/* Upload Form */}
      {!uploadResult && (
        <section className="rounded-xl border border-[var(--dm-border)] bg-white p-5 shadow-sm sm:p-8">

          {/* File Selection */}
          <UploadDropzone
            fileInputRef={fileInputRef}
            isDragging={isDragging}
            isUploading={isUploading}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            onFileChange={handleFileChange}
          />

          {/* Upload Error */}
          {error && (
            <UploadError
              message={error}
              onDismiss={() => setError("")}
            />
          )}

          {/* Selected File */}
          {selectedFile && (
            <SelectedFileCard
              file={selectedFile}
              isUploading={isUploading}
              onRemove={resetUploadForm}
            />
          )}

          {/* Upload Progress */}
          <UploadProgress
            progress={uploadProgress}
            isUploading={isUploading}
          />

          {/* Failed Upload Information */}
          {uploadFailed && !isUploading && (
            <div className="mt-4 flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs leading-5 text-amber-800">
              <Info
                size={16}
                className="mt-0.5 shrink-0"
              />

              <div>
                If the connection failed or
                timed out, the backend may
                still have processed your
                file. Check your dataset
                library before retrying.

                <button
                  type="button"
                  onClick={() =>
                    navigate("/datasets")
                  }
                  className="ml-1 font-semibold underline underline-offset-2"
                >
                  View datasets
                </button>
              </div>
            </div>
          )}

          {/* Upload Action */}
          {selectedFile && (
            <div className="mt-6 flex flex-wrap items-center justify-end gap-3">
              {!isUploading && (
                <button
                  type="button"
                  onClick={resetUploadForm}
                  className={secondaryButtonClass}
                >
                  Clear selection
                </button>
              )}

              <button
                type="button"
                onClick={handleUpload}
                disabled={isUploading}
                className={primaryButtonClass}
              >
                {isUploading ? (
                  <>
                    <LoaderCircle
                      size={16}
                      className="animate-spin"
                    />

                    {uploadProgress >= 100
                      ? "Processing..."
                      : "Uploading..."}
                  </>
                ) : uploadFailed ? (
                  <>
                    <RefreshCw size={16} />

                    Retry upload
                  </>
                ) : (
                  <>
                    <UploadIcon size={16} />

                    Upload dataset
                  </>
                )}
              </button>
            </div>
          )}
        </section>
      )}

      {/* Successful Upload */}
      {uploadResult && (
        <UploadSuccess
          result={uploadResult}
          onUploadAnother={
            handleUploadAnother
          }
          onOpenAnalysis={
            handleOpenAnalysis
          }
          onOpenDatasets={
            handleOpenDatasets
          }
        />
      )}

      {/* Upload Requirements */}
      <UploadInformation />
    </div>
  );
}