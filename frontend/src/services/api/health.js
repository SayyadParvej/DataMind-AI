import axios from "axios";

import {
  API_BASE_URL,
  API_TIMEOUTS,
} from "./axios";

// Derive the backend URL from the API configuration.
const BACKEND_URL = API_BASE_URL.replace(
  /\/api\/v1\/?$/,
  ""
);

// Dedicated client for backend health checks.
const healthClient = axios.create({
  baseURL: BACKEND_URL,

  timeout: API_TIMEOUTS.HEALTH,

  headers: {
    Accept: "application/json",
  },
});

export async function checkBackendHealth() {
  try {
    const response = await healthClient.get("/health");

    return {
      connected: true,
      data: response.data,
    };
  } catch (error) {
    const timedOut =
      error.code === "ECONNABORTED" ||
      error.code === "ETIMEDOUT";

    return {
      connected: false,

      error: timedOut
        ? "Backend health check timed out."
        : error.response?.data?.detail ||
          error.message ||
          "Unable to connect to backend.",
    };
  }
}