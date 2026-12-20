import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";


export default function useDatasetResource(
  datasetId,
  read
) {
  const [result, setResult] = useState(null);

  const latest = useRef(null);


  // Only the latest request may update the page.
  const request = useCallback(
    (forceRefresh) => {
      const token = Symbol();

      latest.current = token;

      function finish(data, failure) {
        if (latest.current === token) {
          setResult({
            datasetId,
            data,
            failure,
          });
        }
      }

      return read(datasetId, {
        forceRefresh,
      }).then(
        (data) => finish(data, null),
        (err) => finish(undefined, err)
      );
    },
    [datasetId, read]
  );


  // Load the selected dataset through the API cache.
  useEffect(() => {
    if (datasetId) {
      request(false);
    }

    return () => {
      latest.current = null;
    };
  }, [datasetId, request]);


  // Explicit refresh bypasses cached results.
  function refresh() {
    if (!datasetId || latest.current === null) {
      return;
    }

    setResult(null);

    return request(true);
  }


  // Apply local updates such as report deletion.
  function updateData(updater) {
    setResult((previous) => {
      if (
        !previous ||
        previous.datasetId !== datasetId ||
        previous.failure
      ) {
        return previous;
      }

      return {
        ...previous,
        data: updater(previous.data),
      };
    });
  }


  // Prevent data from another dataset being displayed.
  const current =
    result?.datasetId === datasetId
      ? result
      : null;

  return {
    data: current?.data,

    loading:
      Boolean(datasetId) && !current,

    failure: current?.failure,

    refresh,

    updateData,
  };
}
