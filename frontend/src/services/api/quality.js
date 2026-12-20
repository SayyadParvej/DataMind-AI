import api from "./axios";

import {
  createCacheKey,
  fetchWithCache,
} from "../cache/workspaceCache";

export async function getDatasetQuality(
  datasetId,
  options = {}
) {
  if (!datasetId) {
    throw new Error(
      "Dataset ID is required for data quality analysis."
    );
  }

  const key = createCacheKey(
    datasetId,
    "quality"
  );

  return fetchWithCache(
    key,
    async () => {
      const response = await api.get(
        `/datasets/${datasetId}/quality`
      );

      return response.data;
    },
    options
  );
}