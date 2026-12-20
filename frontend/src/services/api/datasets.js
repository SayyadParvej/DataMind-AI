import api from "./axios";

import {
  createCacheKey,
  fetchWithCache,
  invalidateCache,
  invalidateDatasetCache,
} from "../cache/workspaceCache";

import {
  clearDatasetWorkspace,
} from "../cache/workspaceState";

const DATASET_LIST_KEY = createCacheKey(
  "",
  "dataset-list"
);

const DATASET_LIST_TTL = 60 * 1000;

/**
 * Invalidate the dataset library cache.
 */
export function invalidateDatasetList() {
  invalidateCache(DATASET_LIST_KEY);
}

/**
 * Fetch all uploaded datasets.
 */
export async function getDatasets(
  options = {}
) {
  return fetchWithCache(
    DATASET_LIST_KEY,
    async () => {
      const response = await api.get(
        "/datasets"
      );

      return response.data;
    },
    {
      ttl: DATASET_LIST_TTL,
      ...options,
    }
  );
}

/**
 * Fetch details of a specific dataset.
 */
export async function getDatasetDetails(
  datasetId,
  options = {}
) {
  if (!datasetId) {
    throw new Error("Dataset ID is required.");
  }

  const key = createCacheKey(
    datasetId,
    "dataset-details"
  );

  return fetchWithCache(
    key,
    async () => {
      const response = await api.get(
        `/datasets/${datasetId}`
      );

      return response.data;
    },
    options
  );
}

/**
 * Delete a dataset and remove its cached state.
 */
export async function deleteDataset(datasetId) {
  if (!datasetId) {
    throw new Error("Dataset ID is required.");
  }

  const response = await api.delete(
    `/datasets/${datasetId}`
  );

  invalidateDatasetCache(datasetId);

  clearDatasetWorkspace(datasetId);

  invalidateDatasetList();

  return response.data;
}