import hashlib
import logging

from contextlib import contextmanager
from functools import wraps
from threading import BoundedSemaphore, RLock
from uuid import uuid4

import duckdb

from fastapi import HTTPException

from app.core.config import settings

from app.core.storage_security import (
    is_valid_storage_id,
)

from app.services.storage_lifecycle import (
    get_duckdb_temp_dir,
)


logger = logging.getLogger(__name__)

QUERY_SLOT_TIMEOUT = 30

DATASET_LOCK_POOL_SIZE = 256


_query_semaphore = BoundedSemaphore(
    settings.duckdb_max_concurrent_queries
)

_upload_semaphore = BoundedSemaphore(
    settings.max_concurrent_uploads
)


# Fixed-size lock pool prevents unlimited memory growth.
_dataset_locks = tuple(
    RLock()
    for _ in range(DATASET_LOCK_POOL_SIZE)
)


class DuckDBCapacityError(Exception):
    """Raised when no DuckDB query slot becomes available."""


class UploadCapacityError(Exception):
    """Raised when all upload slots are occupied."""


def acquire_upload_slot() -> bool:
    """Acquire an upload slot without blocking."""

    return _upload_semaphore.acquire(
        blocking=False
    )


def release_upload_slot():
    """Release an acquired upload slot."""

    _upload_semaphore.release()


def get_dataset_lock(dataset_id: str) -> RLock:
    """Return a stable lock from the bounded lock pool."""

    if not is_valid_storage_id(dataset_id):
        raise HTTPException(
            status_code=404,
            detail="Dataset not found.",
        )

    digest = hashlib.blake2b(
        dataset_id.encode("utf-8"),
        digest_size=8,
    ).digest()

    index = (
        int.from_bytes(digest, "big")
        % DATASET_LOCK_POOL_SIZE
    )

    return _dataset_locks[index]


@contextmanager
def dataset_access(dataset_id: str):
    """Protect dataset access across application threads."""

    lock = get_dataset_lock(dataset_id)

    acquired = lock.acquire(
        timeout=QUERY_SLOT_TIMEOUT
    )

    if not acquired:
        raise DuckDBCapacityError(
            "The dataset is currently busy. "
            "Please retry shortly."
        )

    try:
        yield

    finally:
        lock.release()


def dataset_locked(function):
    """Protect dataset-specific API operations."""

    @wraps(function)
    def wrapper(*args, **kwargs):

        dataset_id = kwargs.get("dataset_id")

        if dataset_id is None and args:
            dataset_id = args[0]

        if not is_valid_storage_id(dataset_id):
            raise HTTPException(
                status_code=404,
                detail="Dataset not found.",
            )

        with dataset_access(dataset_id):
            return function(*args, **kwargs)

    return wrapper


@contextmanager
def duckdb_query_slot(
    timeout: float = QUERY_SLOT_TIMEOUT,
):
    """Reserve a bounded DuckDB processing slot."""

    acquired = _query_semaphore.acquire(
        timeout=timeout
    )

    if not acquired:
        raise DuckDBCapacityError(
            "Data processing is currently busy. "
            "Please retry your request shortly."
        )

    try:
        yield

    finally:
        _query_semaphore.release()


def get_duckdb_connection():
    """Create a resource-limited DuckDB connection."""

    connection = duckdb.connect(":memory:")

    temp_directory = None

    try:
        connection.execute(
            f"SET memory_limit = "
            f"'{settings.duckdb_memory_limit}'"
        )

        connection.execute(
            f"SET threads = "
            f"{settings.duckdb_threads}"
        )

        temp_directory = (
            get_duckdb_temp_dir()
            / uuid4().hex
        )

        temp_directory.mkdir(exist_ok=False)

        safe_directory = (
            temp_directory.as_posix()
            .replace("'", "''")
        )

        connection.execute(
            f"SET temp_directory = '{safe_directory}'"
        )

        connection.execute(
            "SET max_temp_directory_size = "
            f"'{settings.duckdb_max_temp_directory_size}'"
        )

        return connection

    except Exception:

        connection.close()

        if temp_directory is not None:
            try:
                temp_directory.rmdir()

            except OSError:
                pass

        raise