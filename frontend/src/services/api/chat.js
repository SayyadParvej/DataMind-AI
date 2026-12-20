
import api from "./axios";

export async function sendChatMessage(datasetId, question) {
  if (!datasetId) {
    throw new Error("Please upload or select a dataset first.");
  }

  if (!question || !question.trim()) {
    throw new Error("Please enter a question.");
  }

  const response = await api.post(
    `/datasets/${datasetId}/chat`,
    {
      question: question.trim(),
    }
  );

  return response.data;
}
