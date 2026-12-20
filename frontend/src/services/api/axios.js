import axios from "axios";

import {
  getAccessToken,
  getSessionGeneration,
  clearSession,
} from "../auth/session";


// Centralized API timeout configuration.
// All timeout values are in milliseconds.
export const API_TIMEOUTS = Object.freeze({
  DEFAULT: 30 * 1000,

  UPLOAD: 10 * 60 * 1000,

  ANALYSIS: 2 * 60 * 1000,

  QUALITY: 2 * 60 * 1000,

  VISUALIZATION: 2 * 60 * 1000,

  INSIGHTS: 5 * 60 * 1000,

  CHAT: 2 * 60 * 1000,

  CLEANING: 3 * 60 * 1000,

  TRANSFORMATIONS: 3 * 60 * 1000,

  REPORT_GENERATION: 5 * 60 * 1000,

  REPORT_DOWNLOAD: 2 * 60 * 1000,

  HEALTH: 5 * 1000,
});

// Environment-based backend configuration.
export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  "http://127.0.0.1:8000/api/v1"
).replace(/\/+$/, "");

const api = axios.create({
  baseURL: API_BASE_URL,

  timeout: API_TIMEOUTS.DEFAULT,

  headers: {
    Accept: "application/json",
  },
});

// Resolve the appropriate timeout for each endpoint.
function resolveTimeout(config) {
  const method = (
    config.method || "get"
  ).toLowerCase();

  const path = (
    config.url || ""
  )
    .split("?")[0]
    .replace(/\/+$/, "");

  // Dataset upload.
  if (
    method === "post" &&
    /\/datasets\/upload$/.test(path)
  ) {
    return API_TIMEOUTS.UPLOAD;
  }

  // Dataset analysis.
  if (
    method === "get" &&
    /\/datasets\/[^/]+\/analysis$/.test(path)
  ) {
    return API_TIMEOUTS.ANALYSIS;
  }

  // Data quality assessment.
  if (
    method === "get" &&
    /\/datasets\/[^/]+\/quality$/.test(path)
  ) {
    return API_TIMEOUTS.QUALITY;
  }

  // Visualization recommendations and charts.
  if (
    method === "get" &&
    /\/datasets\/[^/]+\/visualizations\/(charts|recommendations)$/.test(
      path
    )
  ) {
    return API_TIMEOUTS.VISUALIZATION;
  }

  // AI insights.
  if (
    method === "post" &&
    /\/datasets\/[^/]+\/insights$/.test(path)
  ) {
    return API_TIMEOUTS.INSIGHTS;
  }

  // Natural-language data chat.
  if (
    method === "post" &&
    /\/datasets\/[^/]+\/chat$/.test(path)
  ) {
    return API_TIMEOUTS.CHAT;
  }

  // Cleaning preview and apply.
  if (
    method === "post" &&
    /\/datasets\/[^/]+\/cleaning\/(preview|apply)$/.test(
      path
    )
  ) {
    return API_TIMEOUTS.CLEANING;
  }

  // Transformation preview and apply.
  if (
    method === "post" &&
    /\/datasets\/[^/]+\/transformations\/(preview|apply)$/.test(
      path
    )
  ) {
    return API_TIMEOUTS.TRANSFORMATIONS;
  }

  // Report generation.
  if (
    method === "post" &&
    /\/datasets\/[^/]+\/reports$/.test(path)
  ) {
    return API_TIMEOUTS.REPORT_GENERATION;
  }

  // Report download.
  if (
    method === "get" &&
    /\/datasets\/[^/]+\/reports\/[^/]+\/download$/.test(
      path
    )
  ) {
    return API_TIMEOUTS.REPORT_DOWNLOAD;
  }

  return API_TIMEOUTS.DEFAULT;
}

// Identify operations that may create persistent resources.
function isResourceCreationRequest(config) {
  const method = (
    config?.method || ""
  ).toLowerCase();

  const path = (
    config?.url || ""
  )
    .split("?")[0]
    .replace(/\/+$/, "");

  if (method !== "post") {
    return false;
  }

  return (
    /\/datasets\/upload$/.test(path) ||
    /\/datasets\/[^/]+\/cleaning\/apply$/.test(path) ||
    /\/datasets\/[^/]+\/transformations\/apply$/.test(
      path
    ) ||
    /\/datasets\/[^/]+\/reports$/.test(path)
  );
}

// Apply endpoint-specific timeout settings.
api.interceptors.request.use(
  (config) => {

    // Attach the workspace token only to our API.
    const target = new URL(
      api.getUri(config),
      window.location.origin
    );

    const backend = new URL(
      API_BASE_URL,
      window.location.origin
    );

    const backendPath =
      backend.pathname.replace(/\/+$/, "");

    const isWorkspaceAPI =
      target.origin === backend.origin &&
      (
        target.pathname === backendPath ||
        target.pathname.startsWith(
          `${backendPath}/`
        )
      );

    const isPublicAuthEndpoint =
      /\/auth\/(login|status)\/?$/.test(
        target.pathname
      );

    const token = getAccessToken();

    if (isWorkspaceAPI) {
      config.workspaceSessionGeneration =
        getSessionGeneration();
    }

    if (
      token &&
      isWorkspaceAPI &&
      !isPublicAuthEndpoint
    ) {
      config.headers.set(
        "Authorization",
        `Bearer ${token}`
      );

      config.workspaceAuthToken = token;
    }


    // Preserve custom non-default timeout values
    // explicitly configured by individual services.
    if (
      config.timeout === undefined ||
      config.timeout === API_TIMEOUTS.DEFAULT
    ) {
      config.timeout = resolveTimeout(config);
    }

    return config;
  },

  (error) => Promise.reject(error)
);

// Reject responses belonging to previous sessions.
function isStaleSessionRequest(config) {
  if (
    config?.workspaceSessionGeneration === undefined
  ) {
    return false;
  }

  if (
    config.workspaceSessionGeneration !==
    getSessionGeneration()
  ) {
    return true;
  }

  return Boolean(
    config.workspaceAuthToken &&
    config.workspaceAuthToken !== getAccessToken()
  );
}


function createStaleSessionError(config) {
  const error = new axios.CanceledError(
    "The workspace session has changed.",
    config
  );

  error.userMessage =
    "The workspace session has changed.";

  error.retryable = false;
  error.retryAfter = null;
  error.staleSession = true;

  return error;
}


// Extract readable backend error messages.
function extractErrorMessage(data) {
  if (!data) return null;

  if (
    typeof data.error?.message === "string"
  ) {
    return data.error.message.slice(0, 1000);
  }

  if (typeof data.detail === "string") {
    return data.detail;
  }

  if (typeof data.message === "string") {
    return data.message;
  }

  if (
    typeof data.error?.message === "string"
  ) {
    return data.error.message;
  }

  if (Array.isArray(data.detail)) {
    return data.detail
      .map(
        (item) =>
          item?.msg || "Invalid input"
      )
      .join(", ");
  }

  return null;
}

// Support JSON error responses returned
// by binary report download endpoints.
async function readErrorResponse(data) {
  if (
    typeof Blob !== "undefined" &&
    data instanceof Blob
  ) {
    // Avoid unnecessarily reading large binary responses.
    if (data.size > 1024 * 1024) {
      return null;
    }

    try {
      const text = await data.text();

      return JSON.parse(text);
    } catch {
      return null;
    }
  }

  return data;
}

// Parse Retry-After headers containing either
// a delay in seconds or an HTTP date.
function getRetryAfter(headers) {
  const value = headers?.["retry-after"];

  if (value === undefined || value === null) {
    return 5;
  }

  const seconds = Number(value);

  if (
    Number.isFinite(seconds) &&
    seconds >= 0
  ) {
    return Math.ceil(seconds);
  }

  const timestamp = Date.parse(value);

  if (Number.isFinite(timestamp)) {
    return Math.max(
      0,
      Math.ceil(
        (timestamp - Date.now()) / 1000
      )
    );
  }

  return 5;
}

// Centralized API response and error handling.
api.interceptors.response.use(
  (response) => {
    if (
      isStaleSessionRequest(response.config)
    ) {
      return Promise.reject(
        createStaleSessionError(response.config)
      );
    }

    return response;
  },

  async (error) => {
    if (
      isStaleSessionRequest(error.config)
    ) {
      return Promise.reject(
        createStaleSessionError(error.config)
      );
    }

    const status = error.response?.status;

    // Clear only the session used by this request.
    // A delayed response must not invalidate a newer login.
    if (
      status === 401 &&
      error.config?.workspaceAuthToken &&
      error.config.workspaceAuthToken ===
        getAccessToken()
    ) {
      clearSession();
    }


    const responseData =
      await readErrorResponse(
        error.response?.data
      );

    const serverMessage =
      extractErrorMessage(responseData);

    const createsResource =
      isResourceCreationRequest(
        error.config
      );

    error.retryable = false;

    error.retryAfter = null;

    error.errorCode =
      responseData?.error?.code ||
      null;

    error.requestId =
      error.response?.headers?.[
        "x-request-id"
      ] ||
      responseData?.request_id ||
      responseData?.error?.request_id ||
      null;

    // Cancelled request.
    if (
      axios.isCancel(error) ||
      error.code === "ERR_CANCELED"
    ) {
      error.userMessage =
        "The request was cancelled.";

      return Promise.reject(error);
    }

    // Only classify confirmed timeout signals. Keep cancellations, 502 and 503 separate.
    const insightsRequestTimedOut =
      /\/datasets\/[^/?]+\/insights\/?(?:\?|$)/.test(error.config?.url || "") &&
      (status === 408 || status === 504 ||
        (!error.response && ["ECONNABORTED", "ETIMEDOUT"].includes(error.code)));

    if (insightsRequestTimedOut) {
      error.userMessage = error.response
        ? "The server timed out while preparing AI Insights. Try again in a moment."
        : "The browser stopped waiting for AI Insights. The server may still be working. Try again in a moment.";
      error.retryable = true;
      return Promise.reject(error);
    }

    // Network and timeout errors.
    if (!error.response) {
      const timedOut =
        error.code === "ECONNABORTED" ||
        error.code === "ETIMEDOUT";

      if (timedOut) {
        error.userMessage = createsResource
          ? "The request timed out. The server may still be processing your operation. Check your dataset library or report history before retrying."
          : "The request took longer than expected. Please try again.";
      } else {
        error.userMessage = createsResource
          ? "The connection was interrupted. Check your dataset library or report history before retrying."
          : "Unable to connect to DataMind AI. Check that the backend is running.";
      }

      error.retryable = !createsResource;

      return Promise.reject(error);
    }

    switch (status) {
      case 400:
      case 422:
        error.userMessage =
          serverMessage ||
          "Please check the submitted information.";
        break;

      case 401:
        error.userMessage =
          serverMessage ||
          "Authentication is required.";
        break;

      case 403:
        error.userMessage =
          serverMessage ||
          "You do not have permission to perform this action.";
        break;

      case 404:
        error.userMessage =
          serverMessage ||
          "The requested dataset or resource was not found.";
        break;

      case 408:
        error.userMessage = createsResource
          ? "The request timed out. Check whether the operation completed before retrying."
          : "The server took too long to respond.";

        error.retryable = !createsResource;
        break;

      case 409:
        error.userMessage =
          serverMessage ||
          "The operation conflicts with the current resource state.";
        break;

      case 413:
        error.userMessage =
          serverMessage ||
          "The uploaded file exceeds the allowed size.";
        break;

      case 415:
        error.userMessage =
          serverMessage ||
          "The submitted file format is not supported.";
        break;

      case 429:
        error.userMessage =
          serverMessage ||
          "Too many requests. Please wait before trying again.";

        error.retryable = !createsResource;

        error.retryAfter = getRetryAfter(
          error.response.headers
        );
        break;

      case 500:
        error.userMessage = createsResource
          ? "An unexpected server error occurred. Check whether the operation completed before retrying."
          : "An unexpected server error occurred. Please try again.";
        break;

      case 502:
      case 504:
        error.userMessage = createsResource
          ? "An external service failed or timed out. Check whether the operation completed before retrying."
          : serverMessage ||
            (
              status === 504
                ? "The external service took too long to respond."
                : "The external service is temporarily unavailable."
            );

        error.retryable =
          !createsResource &&
          responseData?.error?.retryable !== false;

        break;

      case 503:
        error.userMessage =
          serverMessage ||
          "DataMind AI is currently busy. Please try again shortly.";

        error.retryable =
          !createsResource &&
          responseData?.error?.retryable === true;

        error.retryAfter = getRetryAfter(
          error.response.headers
        );
        break;

      case 507:
        error.userMessage =
          serverMessage ||
          "Workspace storage capacity has been exceeded. Free some storage before trying again.";

        error.retryable = false;
        break;

      default:
        error.userMessage =
          serverMessage ||
          "Something went wrong. Please try again.";
    }

    return Promise.reject(error);
  }
);

export default api;