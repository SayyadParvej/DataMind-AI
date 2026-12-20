import {
  useState,
  useCallback,
  useSyncExternalStore,
} from "react";

import {
  subscribeWorkspace,
  getWorkspaceState,
  setWorkspaceState,
  isWorkspaceRequestPending,
} from "../services/cache/workspaceState";

/**
 * Dataset-specific state that survives
 * page navigation and asynchronous updates.
 */
export default function useWorkspaceState(
  datasetId,
  stateKey,
  initialValue
) {
  const [fallback] = useState(() =>
    typeof initialValue === "function"
      ? initialValue()
      : initialValue
  );

  const getSnapshot = useCallback(
    () =>
      getWorkspaceState(
        datasetId,
        stateKey,
        fallback
      ),
    [datasetId, stateKey, fallback]
  );

  const state = useSyncExternalStore(
    subscribeWorkspace,
    getSnapshot,
    getSnapshot
  );

  const setState = useCallback(
    (value) => {
      setWorkspaceState(
        datasetId,
        stateKey,
        value,
        fallback
      );
    },
    [datasetId, stateKey, fallback]
  );

  return [state, setState];
}

/**
 * Observe a dataset-specific asynchronous request.
 *
 * Loading status survives navigation while
 * the request is running.
 */
export function useWorkspaceRequest(
  datasetId,
  requestKey
) {
  const getSnapshot = useCallback(
    () =>
      isWorkspaceRequestPending(
        datasetId,
        requestKey
      ),
    [datasetId, requestKey]
  );

  return useSyncExternalStore(
    subscribeWorkspace,
    getSnapshot,
    getSnapshot
  );
}