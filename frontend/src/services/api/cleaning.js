import api from "./axios";
import { invalidateDatasetList } from "./datasets";

export const previewDatasetCleaning = async (
  datasetId,
  cleaningConfig
) => {
  const response = await api.post(
    `/datasets/${datasetId}/cleaning/preview`,
    cleaningConfig
  );

  return response.data;
};

export const applyDatasetCleaning = async (
  datasetId,
  cleaningConfig
) => {
  const response = await api.post(
    `/datasets/${datasetId}/cleaning/apply`,
    cleaningConfig
  );

  invalidateDatasetList();

  return response.data;
};