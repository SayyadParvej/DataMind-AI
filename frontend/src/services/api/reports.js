import api from "./axios";

import {
  createCacheKey,
  fetchWithCache,
  invalidateCache,
} from "../cache/workspaceCache";

const REPORT_HISTORY_TTL = 60 * 1000;

/**
 * Create the report history cache key.
 */
function getReportHistoryKey(datasetId) {
  return createCacheKey(
    datasetId,
    "report-history"
  );
}

/**
 * Invalidate cached report history.
 */
export function invalidateReportHistory(
  datasetId
) {
  invalidateCache(
    getReportHistoryKey(datasetId)
  );
}

/**
 * Generate a new dataset report.
 */
export const generateDatasetReport = async (
  datasetId,
  reportConfig
) => {
  const response = await api.post(
    `/datasets/${datasetId}/reports`,
    reportConfig
  );

  invalidateReportHistory(datasetId);

  return response.data;
};

/**
 * Retrieve cached report history.
 */
export const getDatasetReportHistory = async (
  datasetId,
  options = {}
) => {
  if (!datasetId) {
    throw new Error(
      "Dataset ID is required for report history."
    );
  }

  return fetchWithCache(
    getReportHistoryKey(datasetId),
    async () => {
      const response = await api.get(
        `/datasets/${datasetId}/reports`
      );

      return response.data;
    },
    {
      ttl: REPORT_HISTORY_TTL,
      ...options,
    }
  );
};

/**
 * Download a generated report.
 *
 * Binary report files are not cached.
 */
export const downloadDatasetReport = async (
  datasetId,
  reportId
) => {
  const response = await api.get(
    `/datasets/${datasetId}/reports/${reportId}/download`,
    {
      responseType: "blob",
    }
  );

  return response;
};

/**
 * Delete a generated report.
 */
export const deleteDatasetReport = async (
  datasetId,
  reportId
) => {
  const response = await api.delete(
    `/datasets/${datasetId}/reports/${reportId}`
  );

  invalidateReportHistory(datasetId);

  return response.data;
};