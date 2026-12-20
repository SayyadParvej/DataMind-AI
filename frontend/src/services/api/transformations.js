import api from "./axios";
import { invalidateDatasetList } from "./datasets";

export const previewDatasetTransformations = async (
  datasetId,
  config
) => {
  const response = await api.post(
    `/datasets/${datasetId}/transformations/preview`,
    config
  );

  return response.data;
};

export const applyDatasetTransformations = async (
  datasetId,
  config
) => {
  const response = await api.post(
    `/datasets/${datasetId}/transformations/apply`,
    config
  );

  invalidateDatasetList();

  return response.data;
};