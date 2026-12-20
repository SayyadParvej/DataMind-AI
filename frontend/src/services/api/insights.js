
import api from "./axios";

export async function generateDatasetInsights(datasetId) {
  if (!datasetId) {
    throw new Error("Dataset ID is required to generate insights.");
  }

  const response = await api.post(
    `/datasets/${datasetId}/insights`
  );

  return response.data;
}
