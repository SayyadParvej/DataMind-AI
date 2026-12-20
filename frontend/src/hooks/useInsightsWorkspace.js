import useWorkspaceState, {
  useWorkspaceRequest,
} from "./useWorkspaceState";

import {
  beginWorkspaceRequest,
  endWorkspaceRequest,
  isWorkspaceRequestCurrent,
} from "../services/cache/workspaceState";

import {
  generateDatasetInsights,
} from "../services/api/insights";

const REQUEST_KEY = "insights.generate";

export default function useInsightsWorkspace(
  datasetId,
  normalizeInsights
) {
  const [insights, setInsights] =
    useWorkspaceState(
      datasetId,
      "insights.result",
      null
    );

  const [generatedAt, setGeneratedAt] =
    useWorkspaceState(
      datasetId,
      "insights.generatedAt",
      null
    );

  const [error, setError] =
    useWorkspaceState(
      datasetId,
      "insights.error",
      ""
    );

  const loading = useWorkspaceRequest(
    datasetId,
    REQUEST_KEY
  );

  async function handleGenerateInsights() {
    if (!datasetId) {
      setError(
        "Please upload or select a dataset before generating insights."
      );

      return;
    }

    const token = beginWorkspaceRequest(
      datasetId,
      REQUEST_KEY
    );

    if (!token) return;

    const isCurrent = () =>
      isWorkspaceRequestCurrent(
        datasetId,
        REQUEST_KEY,
        token
      );

    try {
      setError("");

      const result =
        await generateDatasetInsights(datasetId);

      if (!isCurrent()) return;

      if (
        !result?.success ||
        !result?.insights ||
        typeof result.insights !== "object" ||
        Array.isArray(result.insights)
      ) {
        throw new Error(
          "The server did not return valid insights for this dataset."
        );
      }

      const normalized = normalizeInsights(
        result.insights
      );

      const hasContent =
        normalized.executive_summary.trim() ||
        normalized.key_insights.length > 0 ||
        normalized.recommendations.length > 0 ||
        normalized.data_quality_notes.length > 0;

      if (!hasContent) {
        throw new Error(
          "The AI service returned an empty insights response. Please try again."
        );
      }

      setInsights(normalized);
      setGeneratedAt(new Date());
    } catch (err) {
      if (isCurrent()) {
        setError(
          err.userMessage ||
            err.message ||
            "Unable to generate AI insights. Please try again."
        );
      }
    } finally {
      endWorkspaceRequest(
        datasetId,
        REQUEST_KEY,
        token
      );
    }
  }

  return {
    insights,
    generatedAt,
    error,
    loading,
    handleGenerateInsights,
  };
}
