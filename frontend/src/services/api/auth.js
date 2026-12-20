import api from "./axios";

import {
  saveSession,
  clearSession,
  restoreSession,
  getSession,
  getSessionGeneration,
} from "../auth/session";


export async function getAuthenticationStatus() {
  const response = await api.get(
    "/auth/status",
    {
      timeout: 10000,
    }
  );

  const data = response.data;

  if (
    data?.success !== true ||
    typeof data.auth_enabled !== "boolean"
  ) {
    throw new Error(
      "Invalid authentication configuration."
    );
  }

  return data;
}


export async function loginWorkspace(password) {
  if (
    typeof password !== "string" ||
    !password ||
    password.length > 256
  ) {
    throw new Error(
      "Please enter a valid workspace password."
    );
  }

  const generation = getSessionGeneration();

  const response = await api.post(
    "/auth/login",
    {
      password,
    },
    {
      timeout: 15000,
    }
  );

  if (generation !== getSessionGeneration()) {
    throw new Error(
      "The authentication request is no longer active."
    );
  }

  if (response.data?.success !== true) {
    throw new Error(
      "Unable to authenticate the workspace."
    );
  }

  return saveSession(response.data);
}


export async function validateWorkspaceSession() {
  const response = await api.get(
    "/auth/session",
    {
      timeout: 10000,
    }
  );

  const data = response.data;

  if (
    data?.success !== true ||
    data.authenticated !== true
  ) {
    throw new Error(
      "Unable to validate the workspace session."
    );
  }

  return data;
}


export async function initializeAuthentication() {
  const status = await getAuthenticationStatus();

  if (!status.auth_enabled) {
    clearSession();

    return {
      authEnabled: false,
      authenticated: true,
    };
  }

  const session = restoreSession();

  if (!session) {
    return {
      authEnabled: true,
      authenticated: false,
    };
  }

  const generation = getSessionGeneration();

  try {
    await validateWorkspaceSession();

    return {
      authEnabled: true,
      authenticated: Boolean(getSession()),
    };

  } catch (error) {

    if (
      error.response?.status === 401 ||
      error.staleSession
    ) {
      if (
        error.response?.status === 401 &&
        generation === getSessionGeneration()
      ) {
        clearSession();
      }

      return {
        authEnabled: true,
        authenticated: false,
      };
    }

    throw error;
  }
}


export function logoutWorkspace() {
  clearSession();
}