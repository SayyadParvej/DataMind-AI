import {
  clearWorkspaceCache,
} from "../cache/workspaceCache";

import {
  clearWorkspaceState,
} from "../cache/workspaceState";


const SESSION_KEY = "datamind_auth_session";

export const AUTH_CHANGED_EVENT =
  "datamind:auth-changed";


let expiryTimer = null;

let sessionGeneration = 0;

let storageBlocked = false;


export function getSessionGeneration() {
  return sessionGeneration;
}


function notifyAuthChanged() {
  window.dispatchEvent(
    new Event(AUTH_CHANGED_EVENT)
  );
}


function cancelExpiryTimer() {
  if (expiryTimer !== null) {
    window.clearTimeout(expiryTimer);
    expiryTimer = null;
  }
}


function clearWorkspaceData() {
  try {
    localStorage.removeItem(
      "datamind_dataset_id"
    );

    localStorage.removeItem(
      "datamind_filename"
    );
  } catch {
    // Browser storage may be unavailable.
  }

  clearWorkspaceCache();
  clearWorkspaceState();
}


function isValidSession(session) {
  return (
    typeof session?.accessToken === "string" &&
    Boolean(session.accessToken) &&
    session.accessToken.length <= 4096 &&
    Number.isFinite(session.expiresAt) &&
    session.expiresAt * 1000 > Date.now()
  );
}


function scheduleExpiry(session) {
  cancelExpiryTimer();

  const generation = sessionGeneration;

  const remainingTime =
    session.expiresAt * 1000 - Date.now();

  if (remainingTime <= 0) {
    clearSession();
    return;
  }

  expiryTimer = window.setTimeout(() => {
    if (generation === sessionGeneration) {
      checkSessionExpiry();
    }
  }, Math.min(remainingTime, 2147483647));
}


// Read-only session lookup.
// Never dispatch events or modify React state.
export function getSession() {
  if (storageBlocked) {
    return null;
  }

  try {
    const stored = sessionStorage.getItem(
      SESSION_KEY
    );

    if (!stored) return null;

    const session = JSON.parse(stored);

    return isValidSession(session)
      ? session
      : null;

  } catch {
    return null;
  }
}


export function getAccessToken() {
  return getSession()?.accessToken || null;
}


// Explicit expiry check for timers and browser events.
export function checkSessionExpiry() {
  const session = getSession();

  if (!session) {
    clearSession();
    return null;
  }

  scheduleExpiry(session);

  return session;
}


export function saveSession(data) {
  const session = {
    accessToken: data?.access_token,
    expiresAt: data?.expires_at,
  };

  if (!isValidSession(session)) {
    throw new Error(
      "The server returned an invalid session."
    );
  }

  try {
    sessionStorage.setItem(
      SESSION_KEY,
      JSON.stringify(session)
    );

    storageBlocked = false;

  } catch {
    clearSession();

    throw new Error(
      "Browser session storage is unavailable. " +
      "Please enable browser storage and try again."
    );
  }

  sessionGeneration += 1;

  clearWorkspaceData();

  scheduleExpiry(session);

  notifyAuthChanged();

  return session;
}


export function restoreSession() {
  return checkSessionExpiry();
}


export function clearSession() {
  cancelExpiryTimer();

  sessionGeneration += 1;

  storageBlocked = true;

  try {
    sessionStorage.removeItem(
      SESSION_KEY
    );
  } catch {
    // Block access to any retained session.
  }

  clearWorkspaceData();

  notifyAuthChanged();
}