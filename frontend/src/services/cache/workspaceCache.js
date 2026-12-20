const MAX_CACHE_ENTRIES = 100;
const DEFAULT_TTL = 30 * 60 * 1000;

const cache = new Map();
const pendingRequests = new Map();

/**
 * Create a dataset-specific cache key.
 */
export function createCacheKey(
  datasetId,
  resource,
  variant = ""
) {
  return JSON.stringify([
    String(datasetId || ""),
    String(resource),
    String(variant),
  ]);
}

/**
 * Determine whether a response is cacheable.
 */
function isCacheable(data) {
  if (data === null || data === undefined) {
    return false;
  }

  if (
    typeof data === "object" &&
    data.success === false
  ) {
    return false;
  }

  return true;
}

/**
 * Remove expired cache entries.
 */
function removeExpiredEntries() {
  const now = Date.now();

  for (const [key, entry] of cache.entries()) {
    if (entry.expiresAt <= now) {
      cache.delete(key);
    }
  }
}

/**
 * Enforce least recently used eviction.
 */
function enforceCacheLimit() {
  removeExpiredEntries();

  while (cache.size > MAX_CACHE_ENTRIES) {
    const oldestKey = cache.keys().next().value;

    cache.delete(oldestKey);
  }
}

/**
 * Retrieve a valid cached resource.
 */
export function getCachedData(key) {
  const entry = cache.get(key);

  if (!entry) {
    return undefined;
  }

  if (entry.expiresAt <= Date.now()) {
    cache.delete(key);

    return undefined;
  }

  // Update least recently used ordering.
  cache.delete(key);
  cache.set(key, entry);

  return entry.data;
}

/**
 * Store a successful resource in memory.
 */
export function setCachedData(
  key,
  data,
  ttl = DEFAULT_TTL
) {
  if (
    !isCacheable(data) ||
    !Number.isFinite(ttl) ||
    ttl <= 0
  ) {
    return data;
  }

  const now = Date.now();

  cache.delete(key);

  cache.set(key, {
    data,
    createdAt: now,
    expiresAt: now + ttl,
  });

  enforceCacheLimit();

  return data;
}

/**
 * Check whether a valid cached resource exists.
 */
export function hasCachedData(key) {
  return getCachedData(key) !== undefined;
}

/**
 * Invalidate a specific resource.
 *
 * Detach pending requests so that outdated
 * responses cannot repopulate the cache.
 */
export function invalidateCache(key) {
  cache.delete(key);
  pendingRequests.delete(key);
}

/**
 * Invalidate every cached resource for a dataset.
 */
export function invalidateDatasetCache(datasetId) {
  const normalizedId = String(datasetId || "");

  const keys = new Set([
    ...cache.keys(),
    ...pendingRequests.keys(),
  ]);

  for (const key of keys) {
    try {
      const [cachedDatasetId] = JSON.parse(key);

      if (cachedDatasetId === normalizedId) {
        invalidateCache(key);
      }
    } catch {
      continue;
    }
  }
}

/**
 * Clear all cached resources and pending references.
 */
export function clearWorkspaceCache() {
  cache.clear();
  pendingRequests.clear();
}

/**
 * Retrieve cached data or execute a request.
 *
 * Concurrent normal requests share a Promise.
 * Explicit refresh bypasses the existing cache.
 * Failed responses are not cached.
 */
export async function fetchWithCache(
  key,
  fetcher,
  options = {}
) {
  const {
    forceRefresh = false,
    ttl = DEFAULT_TTL,
  } = options;

  if (forceRefresh) {
    invalidateCache(key);
  } else {
    const cachedData = getCachedData(key);

    if (cachedData !== undefined) {
      return cachedData;
    }

    if (pendingRequests.has(key)) {
      return pendingRequests.get(key);
    }
  }

  const request = Promise.resolve()
    .then(() => fetcher())
    .then((data) => {
      // Only the current request may update the cache.
      if (
        pendingRequests.get(key) === request &&
        isCacheable(data)
      ) {
        setCachedData(key, data, ttl);
      }

      return data;
    })
    .finally(() => {
      if (pendingRequests.get(key) === request) {
        pendingRequests.delete(key);
      }
    });

  pendingRequests.set(key, request);

  return request;
}

/**
 * Return cache diagnostics.
 */
export function getCacheStats() {
  removeExpiredEntries();

  return {
    cachedEntries: cache.size,
    pendingRequests: pendingRequests.size,
    maxEntries: MAX_CACHE_ENTRIES,
    defaultTtlMinutes: DEFAULT_TTL / 60000,
  };
}