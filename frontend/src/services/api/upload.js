import api from "./axios";
import { invalidateDatasetList } from "./datasets";

const UPLOAD_TIMEOUT = 10 * 60 * 1000;

export async function uploadDataset(
  file,
  onUploadProgress
) {
  const formData = new FormData();

  formData.append("file", file);

  const response = await api.post(
    "/datasets/upload",
    formData,
    {
      timeout: UPLOAD_TIMEOUT,

      onUploadProgress: (progressEvent) => {
        if (onUploadProgress && progressEvent.total) {
          const percentage = Math.round(
            (progressEvent.loaded * 100) /
              progressEvent.total
          );

          onUploadProgress(percentage);
        }
      },
    }
  );

  invalidateDatasetList();

  return response.data;
}