import api from "./axios";

import {
  createCacheKey,
  fetchWithCache,
} from "../cache/workspaceCache";

export async function getDatasetCharts(
  datasetId,
  options = {}
) {
  if (!datasetId) {
    throw new Error(
      "Dataset ID is required for visualizations."
    );
  }

  const key = createCacheKey(
    datasetId,
    "visualizations"
  );

  return fetchWithCache(
    key,
    async () => {
      const response = await api.get(
        `/datasets/${datasetId}/visualizations/charts`
      );

      return response.data;
    },
    options
  );
}