
import { AlertCircle, Database, LoaderCircle, RefreshCw } from "lucide-react";

export default function StateMessage({
  type = "empty",
  title,
  message,
  onRetry,
  actionLabel = "Try again",
}) {
  const configurations = {
    loading: {
      icon: LoaderCircle,
      title: title || "Loading data",
      message: message || "Please wait while we retrieve your information.",
    },
    error: {
      icon: AlertCircle,
      title: title || "Something went wrong",
      message: message || "We couldn't complete your request.",
    },
    empty: {
      icon: Database,
      title: title || "No data available",
      message: message || "Upload or select a dataset to get started.",
    },
  };

  const config = configurations[type] || configurations.empty;
  const Icon = config.icon;

  return (
    <div className="flex min-h-[260px] flex-col items-center justify-center rounded-xl border border-[var(--dm-border)] bg-white px-6 py-10 text-center">
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-[var(--dm-surface-muted)] text-[var(--dm-text-secondary)]">
        <Icon
          size={23}
          className={type === "loading" ? "animate-spin" : ""}
        />
      </div>

      <h3 className="text-sm font-semibold text-[var(--dm-text-primary)]">
        {config.title}
      </h3>

      <p className="mt-2 max-w-md text-sm leading-6 text-[var(--dm-text-muted)]">
        {config.message}
      </p>

      {type === "error" && onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-5 inline-flex items-center gap-2 rounded-md bg-[var(--dm-brand)] px-4 py-2 text-sm font-medium text-white transition-opacity hover:opacity-90"
        >
          <RefreshCw size={15} />
          {actionLabel}
        </button>
      )}
    </div>
  );
}
