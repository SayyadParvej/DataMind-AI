import api from "./axios";

import {
  createCacheKey,
  fetchWithCache,
} from "../cache/workspaceCache";

export async function getDatasetAnalysis(
  datasetId,
  options = {}
) {
  if (!datasetId) {
    throw new Error("Dataset ID is required for analysis.");
  }

  const key = createCacheKey(
    datasetId,
    "analysis"
  );

  return fetchWithCache(
    key,
    async () => {
      const response = await api.get(
        `/datasets/${datasetId}/analysis`
      );

      return response.data;
    },
    options
  );
}