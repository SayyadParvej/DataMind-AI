import useInsightsWorkspace from "../hooks/useInsightsWorkspace";
import {
  BrainCircuit,
  RefreshCw,
  Lightbulb,
  Target,
  ShieldCheck,
  AlertCircle,
  Sparkles,
  ArrowUpRight,
  LoaderCircle,
} from "lucide-react";

import StateMessage from "../components/StateMessage";

const primaryButtonClass =
  "inline-flex items-center justify-center gap-2 rounded-md bg-[var(--dm-brand)] px-4 py-2.5 text-sm font-medium text-white transition hover:bg-[var(--dm-brand-hover)] disabled:cursor-not-allowed disabled:opacity-60";

const sectionClass =
  "rounded-lg border border-[var(--dm-border)] bg-white p-5 shadow-[var(--dm-shadow-sm)] sm:p-6";

function SectionHeading({ title, description, icon: Icon }) {
  return (
    <div className="flex items-start gap-3">
      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[var(--dm-brand-subtle)] text-[var(--dm-brand)]">
        <Icon size={18} strokeWidth={1.8} />
      </div>

      <div>
        <h2 className="text-sm font-semibold text-[var(--dm-text-primary)]">
          {title}
        </h2>

        {description && (
          <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
            {description}
          </p>
        )}
      </div>
    </div>
  );
}

function PriorityBadge({ priority }) {
  const styles = {
    high: "bg-red-50 text-red-700 border-red-100",
    medium: "bg-amber-50 text-amber-700 border-amber-100",
    low: "bg-slate-100 text-slate-600 border-slate-200",
  };

  const normalizedPriority = String(
    priority || ""
  ).toLowerCase();

  const validPriority = Object.prototype.hasOwnProperty.call(
    styles,
    normalizedPriority
  );

  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-1 text-[11px] font-medium capitalize ${
        validPriority
          ? styles[normalizedPriority]
          : styles.low
      }`}
    >
      {validPriority
        ? `${normalizedPriority} priority`
        : "Priority unspecified"}
    </span>
  );
}

function GenerateButton({
  loading,
  hasInsights,
  onGenerate,
}) {
  return (
    <button
      type="button"
      onClick={onGenerate}
      disabled={loading}
      className={primaryButtonClass}
    >
      {loading ? (
        <LoaderCircle
          size={16}
          className="animate-spin"
        />
      ) : hasInsights ? (
        <RefreshCw size={16} />
      ) : (
        <Sparkles size={16} />
      )}

      {loading
        ? "Generating insights..."
        : hasInsights
          ? "Regenerate insights"
          : "Generate insights"}
    </button>
  );
}

function InitialState({ onGenerate }) {
  return (
    <div className="rounded-lg border border-dashed border-[var(--dm-border-strong)] bg-white px-6 py-16 text-center">
      <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-lg bg-[var(--dm-brand-subtle)] text-[var(--dm-brand)]">
        <BrainCircuit
          size={23}
          strokeWidth={1.7}
        />
      </div>

      <h2 className="mt-5 text-base font-semibold text-[var(--dm-text-primary)]">
        Generate AI-powered insights
      </h2>

      <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-[var(--dm-text-secondary)]">
        Let DataMind AI interpret your dataset's
        statistical results and identify meaningful
        patterns, business opportunities, and
        recommendations.
      </p>

      <div className="mt-6">
        <GenerateButton
          loading={false}
          hasInsights={false}
          onGenerate={onGenerate}
        />
      </div>

      <p className="mx-auto mt-4 max-w-md text-xs leading-5 text-[var(--dm-text-muted)]">
        Insights are generated only when requested.
        Your dataset remains unchanged.
      </p>
    </div>
  );
}

function ErrorBanner({ message, onRetry, loading }) {
  if (!message) return null;

  return (
    <div
      role="alert"
      className="flex flex-col gap-3 rounded-lg border border-red-200 bg-red-50 p-4 sm:flex-row sm:items-center sm:justify-between"
    >
      <div className="flex items-start gap-2 text-sm text-red-700">
        <AlertCircle
          size={18}
          className="mt-0.5 shrink-0"
        />

        <span>{message}</span>
      </div>

      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          disabled={loading}
          className="inline-flex shrink-0 items-center justify-center gap-2 rounded-md border border-red-200 bg-white px-3 py-2 text-xs font-medium text-red-700 transition hover:bg-red-100 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <RefreshCw
            size={14}
            className={loading ? "animate-spin" : ""}
          />

          Try again
        </button>
      )}
    </div>
  );
}

function GenerationProgress() {
  return (
    <div
      role="status"
      className="flex items-start gap-3 rounded-lg border border-[var(--dm-border)] bg-[var(--dm-surface-muted)] p-4"
    >
      <LoaderCircle
        size={20}
        className="mt-0.5 shrink-0 animate-spin text-[var(--dm-brand)]"
      />

      <div>
        <p className="text-sm font-medium text-[var(--dm-text-primary)]">
          Regenerating AI insights
        </p>

        <p className="mt-1 text-xs leading-5 text-[var(--dm-text-muted)]">
          Gemini is interpreting your analytical
          results. Your previous insights will remain
          visible until the new results are ready.
        </p>
      </div>
    </div>
  );
}

function ExecutiveSummary({ summary }) {
  return (
    <section className={sectionClass}>
      <SectionHeading
        title="Executive summary"
        description="A high-level overview of the dataset."
        icon={BrainCircuit}
      />

      <p className="mt-5 whitespace-pre-line break-words text-sm leading-7 text-[var(--dm-text-secondary)]">
        {summary ||
          "No executive summary is available."}
      </p>
    </section>
  );
}

function KeyInsights({ insights }) {
  return (
    <section className={sectionClass}>
      <SectionHeading
        title="Key insights"
        description="Important patterns and observations identified in your data."
        icon={Lightbulb}
      />

      {insights.length > 0 ? (
        <div className="mt-5 divide-y divide-[var(--dm-border)]">
          {insights.map((insight, index) => (
            <div
              key={index}
              className="py-5 first:pt-0 last:pb-0"
            >
              <div className="flex items-start gap-3">
                <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-slate-100 text-xs font-semibold text-[var(--dm-text-secondary)]">
                  {String(index + 1).padStart(2, "0")}
                </div>

                <div className="min-w-0 flex-1">
                  <h3 className="break-words text-sm font-semibold text-[var(--dm-text-primary)]">
                    {insight.title ||
                      `Insight ${index + 1}`}
                  </h3>

                  {insight.observation && (
                    <p className="mt-2 whitespace-pre-line break-words text-sm leading-6 text-[var(--dm-text-secondary)]">
                      {insight.observation}
                    </p>
                  )}

                  {insight.business_impact && (
                    <div className="mt-3 rounded-md bg-[var(--dm-surface-muted)] p-3">
                      <p className="text-xs font-medium text-[var(--dm-text-secondary)]">
                        Business impact
                      </p>

                      <p className="mt-1 whitespace-pre-line break-words text-sm leading-6 text-[var(--dm-text-secondary)]">
                        {insight.business_impact}
                      </p>
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <p className="mt-5 text-sm text-[var(--dm-text-muted)]">
          No significant insights were identified.
        </p>
      )}
    </section>
  );
}

function BusinessRecommendations({ recommendations }) {
  return (
    <section className={sectionClass}>
      <SectionHeading
        title="Business recommendations"
        description="Practical actions based on the analytical findings."
        icon={Target}
      />

      {recommendations.length > 0 ? (
        <div className="mt-5 grid grid-cols-1 gap-4 lg:grid-cols-2">
          {recommendations.map(
            (recommendation, index) => (
              <div
                key={index}
                className="min-w-0 rounded-lg border border-[var(--dm-border)] p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <span className="text-xs font-medium text-[var(--dm-text-muted)]">
                    Recommendation{" "}
                    {String(index + 1).padStart(
                      2,
                      "0"
                    )}
                  </span>

                  <PriorityBadge
                    priority={
                      recommendation.priority
                    }
                  />
                </div>

                <h3 className="mt-4 break-words text-sm font-semibold leading-6 text-[var(--dm-text-primary)]">
                  {recommendation.action ||
                    "Recommended action"}
                </h3>

                {recommendation.reason && (
                  <p className="mt-2 whitespace-pre-line break-words text-sm leading-6 text-[var(--dm-text-secondary)]">
                    {recommendation.reason}
                  </p>
                )}

                {recommendation.suggested_action && (
                  <div className="mt-4 border-t border-[var(--dm-border)] pt-3">
                    <div className="flex items-center gap-1 text-xs font-medium text-[var(--dm-brand)]">
                      Suggested action

                      <ArrowUpRight size={13} />
                    </div>

                    <p className="mt-2 whitespace-pre-line break-words text-sm leading-6 text-[var(--dm-text-secondary)]">
                      {recommendation.suggested_action}
                    </p>
                  </div>
                )}
              </div>
            )
          )}
        </div>
      ) : (
        <p className="mt-5 text-sm text-[var(--dm-text-muted)]">
          No recommendations are available.
        </p>
      )}
    </section>
  );
}

function DataQualityObservations({ notes }) {
  return (
    <section className={sectionClass}>
      <SectionHeading
        title="Data quality observations"
        description="Potential limitations and data quality considerations."
        icon={ShieldCheck}
      />

      {notes.length > 0 ? (
        <div className="mt-5 space-y-3">
          {notes.map((note, index) => (
            <div
              key={index}
              className="flex items-start gap-3"
            >
              <AlertCircle
                size={17}
                className="mt-0.5 shrink-0 text-[var(--dm-warning)]"
              />

              <p className="min-w-0 whitespace-pre-line break-words text-sm leading-6 text-[var(--dm-text-secondary)]">
                {note}
              </p>
            </div>
          ))}
        </div>
      ) : (
        <p className="mt-5 text-sm text-[var(--dm-text-muted)]">
          No data quality concerns were reported.
        </p>
      )}
    </section>
  );
}

function InsightsDisclaimer() {
  return (
    <div className="flex items-start gap-3 rounded-lg border border-[var(--dm-border)] bg-[var(--dm-surface-muted)] p-4">
      <ShieldCheck
        size={18}
        className="mt-0.5 shrink-0 text-[var(--dm-text-muted)]"
      />

      <p className="text-xs leading-5 text-[var(--dm-text-muted)]">
        AI-generated insights are interpretations of
        statistical results and should be reviewed
        before making important business decisions.
        Recommendations do not establish causation.
      </p>
    </div>
  );
}

function normalizeInsights(data) {
  return {
    executive_summary:
      typeof data.executive_summary === "string"
        ? data.executive_summary
        : "",

    key_insights: Array.isArray(data.key_insights)
      ? data.key_insights.filter(
          (item) =>
            item &&
            typeof item === "object" &&
            !Array.isArray(item)
        )
      : [],

    recommendations: Array.isArray(
      data.recommendations
    )
      ? data.recommendations.filter(
          (item) =>
            item &&
            typeof item === "object" &&
            !Array.isArray(item)
        )
      : [],

    data_quality_notes: Array.isArray(
      data.data_quality_notes
    )
      ? data.data_quality_notes.filter(
          (item) =>
            typeof item === "string" &&
            item.trim()
        )
      : [],
  };
}

export default function InsightsPage() {
  const datasetId = localStorage.getItem(
    "datamind_dataset_id"
  );

  const filename = localStorage.getItem(
    "datamind_filename"
  );

  const {
    insights,
    generatedAt,
    error,
    loading,
    handleGenerateInsights,
  } = useInsightsWorkspace(
    datasetId,
    normalizeInsights
  );

  // Empty dataset state.
  if (!datasetId) {
    return (
      <StateMessage
        type="empty"
        title="No dataset selected"
        message="Upload or select a dataset before generating AI-powered insights."
      />
    );
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6 pb-10">

      {/* Page header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-2xl font-semibold tracking-tight text-[var(--dm-text-primary)]">
              AI Insights
            </h1>

            <span className="rounded-md border border-[var(--dm-border)] bg-white px-2 py-1 text-[11px] font-medium text-[var(--dm-text-secondary)]">
              Gemini
            </span>
          </div>

          <p className="mt-1 text-sm text-[var(--dm-text-secondary)]">
            AI-powered interpretation of your dataset.
          </p>

          {filename && (
            <p className="mt-2 break-all text-xs text-[var(--dm-text-muted)]">
              Active dataset:{" "}

              <span className="font-medium">
                {filename}
              </span>
            </p>
          )}

          {generatedAt && (
            <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
              Last generated:{" "}

              {generatedAt.toLocaleString(
                "en-IN",
                {
                  dateStyle: "medium",
                  timeStyle: "short",
                }
              )}
            </p>
          )}
        </div>

        {(insights || loading) && (
          <GenerateButton
            loading={loading}
            hasInsights={Boolean(insights)}
            onGenerate={handleGenerateInsights}
          />
        )}
      </div>

      {/* Initial generation state */}
      {!insights && !loading && !error && (
        <InitialState
          onGenerate={handleGenerateInsights}
        />
      )}

      {/* Initial loading state */}
      {!insights && loading && (
        <StateMessage
          type="loading"
          title="Generating AI insights"
          message="Analyzing your dataset and preparing business insights using Gemini. This may take some time."
        />
      )}

      {/* Initial generation error */}
      {!insights && !loading && error && (
        <StateMessage
          type="error"
          title="Unable to generate insights"
          message={error}
          onRetry={handleGenerateInsights}
          actionLabel="Try again"
        />
      )}

      {/* Regeneration progress */}
      {insights && loading && (
        <GenerationProgress />
      )}

      {/* Regeneration error */}
      {insights && error && !loading && (
        <ErrorBanner
          message={error}
          onRetry={handleGenerateInsights}
          loading={loading}
        />
      )}

      {/* Generated insights */}
      {insights && (
        <div className="space-y-6">

          {/* Executive summary */}
          <ExecutiveSummary
            summary={insights.executive_summary}
          />

          {/* Key insights */}
          <KeyInsights
            insights={insights.key_insights}
          />

          {/* Business recommendations */}
          <BusinessRecommendations
            recommendations={
              insights.recommendations
            }
          />

          {/* Data quality observations */}
          <DataQualityObservations
            notes={insights.data_quality_notes}
          />

          {/* AI disclaimer */}
          <InsightsDisclaimer />
        </div>
      )}
    </div>
  );
}