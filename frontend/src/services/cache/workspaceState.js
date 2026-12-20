const MAX_DATASETS = 5;

const workspaceStore = new Map();
const listeners = new Set();
const activeRequests = new Map();

function normalizeDatasetId(datasetId) {
  return String(datasetId || "no-dataset");
}

function notifyListeners() {
  for (const listener of listeners) {
    listener();
  }
}

function hasActiveRequest(datasetId) {
  return (activeRequests.get(datasetId)?.size || 0) > 0;
}

function enforceDatasetLimit() {
  while (workspaceStore.size > MAX_DATASETS) {
    const oldestKey = [...workspaceStore.keys()].find(
      (key) => !hasActiveRequest(key)
    );

    if (oldestKey === undefined) {
      break;
    }

    workspaceStore.delete(oldestKey);
  }
}

function touchDataset(datasetId) {
  const key = normalizeDatasetId(datasetId);

  let dataset = workspaceStore.get(key);

  if (!dataset) {
    dataset = new Map();
  }

  workspaceStore.delete(key);
  workspaceStore.set(key, dataset);

  enforceDatasetLimit();

  return dataset;
}

/**
 * Subscribe to workspace state changes.
 */
export function subscribeWorkspace(listener) {
  listeners.add(listener);

  return () => {
    listeners.delete(listener);
  };
}

/**
 * Retrieve saved workspace state.
 */
export function getWorkspaceState(
  datasetId,
  stateKey,
  initialValue
) {
  const key = normalizeDatasetId(datasetId);

  const dataset = workspaceStore.get(key);

  if (dataset?.has(stateKey)) {
    return dataset.get(stateKey);
  }

  return typeof initialValue === "function"
    ? initialValue()
    : initialValue;
}

/**
 * Save workspace state.
 *
 * Supports ordinary values and functional updates.
 */
export function setWorkspaceState(
  datasetId,
  stateKey,
  value,
  initialValue
) {
  const previous = getWorkspaceState(
    datasetId,
    stateKey,
    initialValue
  );

  const nextValue =
    typeof value === "function"
      ? value(previous)
      : value;

  const dataset = touchDataset(datasetId);

  dataset.set(stateKey, nextValue);

  notifyListeners();

  return nextValue;
}

/**
 * Check whether a workspace request is running.
 */
export function isWorkspaceRequestPending(
  datasetId,
  requestKey
) {
  const key = normalizeDatasetId(datasetId);

  return (
    activeRequests.get(key)?.has(requestKey) ||
    false
  );
}

/**
 * Acquire a dataset-specific request lock.
 */
export function beginWorkspaceRequest(
  datasetId,
  requestKey
) {
  const key = normalizeDatasetId(datasetId);

  let requests = activeRequests.get(key);

  if (!requests) {
    requests = new Map();

    activeRequests.set(key, requests);
  }

  if (requests.has(requestKey)) {
    return null;
  }

  const token = Symbol(requestKey);

  requests.set(requestKey, token);

  touchDataset(key);

  notifyListeners();

  return token;
}

/**
 * Verify that a request is still valid.
 */
export function isWorkspaceRequestCurrent(
  datasetId,
  requestKey,
  token
) {
  const key = normalizeDatasetId(datasetId);

  return (
    activeRequests.get(key)?.get(requestKey) ===
    token
  );
}

/**
 * Release a request lock.
 */
export function endWorkspaceRequest(
  datasetId,
  requestKey,
  token
) {
  const key = normalizeDatasetId(datasetId);

  const requests = activeRequests.get(key);

  if (requests?.get(requestKey) !== token) {
    return;
  }

  requests.delete(requestKey);

  if (requests.size === 0) {
    activeRequests.delete(key);
  }

  enforceDatasetLimit();

  notifyListeners();
}

/**
 * Remove a specific workspace state.
 */
export function removeWorkspaceState(
  datasetId,
  stateKey
) {
  const key = normalizeDatasetId(datasetId);

  const dataset = workspaceStore.get(key);

  if (!dataset) return;

  dataset.delete(stateKey);

  if (dataset.size === 0) {
    workspaceStore.delete(key);
  }

  notifyListeners();
}

/**
 * Clear all saved state and request locks
 * associated with a dataset.
 */
export function clearDatasetWorkspace(datasetId) {
  const key = normalizeDatasetId(datasetId);

  workspaceStore.delete(key);
  activeRequests.delete(key);

  notifyListeners();
}

/**
 * Clear the complete workspace.
 */
export function clearWorkspaceState() {
  workspaceStore.clear();
  activeRequests.clear();

  notifyListeners();
}

/**
 * Return workspace diagnostics.
 */
export function getWorkspaceStateStats() {
  let savedStates = 0;
  let pendingRequests = 0;

  for (const dataset of workspaceStore.values()) {
    savedStates += dataset.size;
  }

  for (const requests of activeRequests.values()) {
    pendingRequests += requests.size;
  }

  return {
    cachedDatasets: workspaceStore.size,
    savedStates,
    pendingRequests,
    maxDatasets: MAX_DATASETS,
  };
}