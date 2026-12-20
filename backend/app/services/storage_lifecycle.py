import logging
import re
import time

from pathlib import Path

from app.core.config import BACKEND_DIR

from app.core.storage_security import (
    StorageSecurityError,
    is_link_or_junction,
)


logger = logging.getLogger(__name__)

STORAGE_ROOT = BACKEND_DIR / "storage"

TEMP_ROOT = STORAGE_ROOT / "temp"

UPLOAD_TEMP_DIR = TEMP_ROOT / "uploads"
XLSX_TEMP_DIR = TEMP_ROOT / "xlsx"
DUCKDB_TEMP_DIR = TEMP_ROOT / "duckdb"

DATASETS_DIR = STORAGE_ROOT / "datasets"
REPORTS_DIR = STORAGE_ROOT / "reports"

TEMP_FILE_MAX_AGE_SECONDS = 24 * 60 * 60

UUID_PATTERN = (
    r"[0-9a-f]{8}-"
    r"[0-9a-f]{4}-"
    r"[0-9a-f]{4}-"
    r"[0-9a-f]{4}-"
    r"[0-9a-f]{12}"
)

DATASET_TEMP_PATTERN = re.compile(
    rf"{UUID_PATTERN}"
    rf"(?:\.[0-9a-f]{{32}})?"
    rf"\.tmp\.(?:parquet|json)"
)

REPORT_TEMP_PATTERN = re.compile(
    rf"{UUID_PATTERN}"
    rf"(?:\.[0-9a-f]{{32}})?"
    rf"\.tmp\.(?:pdf|xlsx|json)"
)


def _ensure_directory(directory: Path) -> Path:
    """Create an application-owned storage directory."""

    relative = directory.relative_to(STORAGE_ROOT)

    current = STORAGE_ROOT

    if is_link_or_junction(current):
        raise StorageSecurityError(
            "Unsafe storage root."
        )

    current.mkdir(
        parents=True,
        exist_ok=True,
    )

    for part in relative.parts:

        current = current / part

        if is_link_or_junction(current):
            raise StorageSecurityError(
                "Unsafe temporary storage directory."
            )

        current.mkdir(exist_ok=True)

        if not current.is_dir():
            raise StorageSecurityError(
                "Invalid temporary storage directory."
            )

    return directory


def initialize_storage_directories() -> None:
    """Initialize all required workspace directories."""

    for directory in (
        DATASETS_DIR,
        REPORTS_DIR,
        UPLOAD_TEMP_DIR,
        XLSX_TEMP_DIR,
        DUCKDB_TEMP_DIR,
    ):
        _ensure_directory(directory)


def get_upload_temp_dir() -> Path:
    return _ensure_directory(UPLOAD_TEMP_DIR)


def get_xlsx_temp_dir() -> Path:
    return _ensure_directory(XLSX_TEMP_DIR)


def get_duckdb_temp_dir() -> Path:
    return _ensure_directory(DUCKDB_TEMP_DIR)


def _is_expired(
    path: Path,
    cutoff: float,
) -> bool:

    try:
        if is_link_or_junction(path):
            return False

        if not path.is_file():
            return False

        return path.stat().st_mtime < cutoff

    except OSError:
        return False


def _cleanup_directory(
    directory: Path,
    matcher,
    cutoff: float,
) -> dict:

    result = {
        "removed_files": 0,
        "reclaimed_bytes": 0,
        "failed_files": 0,
    }

    if not directory.is_dir():
        return result

    if is_link_or_junction(directory):
        return result

    for path in directory.iterdir():

        if not matcher(path.name):
            continue

        if not _is_expired(path, cutoff):
            continue

        try:
            file_size = path.stat().st_size

            path.unlink()

            result["removed_files"] += 1
            result["reclaimed_bytes"] += file_size

        except FileNotFoundError:
            continue

        except OSError:
            result["failed_files"] += 1

            logger.warning(
                "Unable to remove a stale temporary file."
            )

    return result


def cleanup_stale_temporary_files() -> dict:
    """
    Remove recognized temporary files during startup.

    Intended for a single backend process with exclusive
    ownership of its workspace storage.
    """

    initialize_storage_directories()

    cutoff = (
        time.time() - TEMP_FILE_MAX_AGE_SECONDS
    )

    summary = {
        "removed_files": 0,
        "reclaimed_bytes": 0,
        "failed_files": 0,
    }

    def merge(result):
        for key in summary:
            summary[key] += result[key]

    # Abandoned uploaded files.
    merge(
        _cleanup_directory(
            UPLOAD_TEMP_DIR,
            lambda name: name.startswith(
                "datamind_upload_"
            ),
            cutoff,
        )
    )

    # Abandoned Excel conversion files.
    merge(
        _cleanup_directory(
            XLSX_TEMP_DIR,
            lambda name: (
                name.startswith("datamind_xlsx_")
                and name.endswith(".csv")
            ),
            cutoff,
        )
    )

    # Incomplete dataset publications.
    merge(
        _cleanup_directory(
            DATASETS_DIR,
            lambda name: bool(
                DATASET_TEMP_PATTERN.fullmatch(name)
            ),
            cutoff,
        )
    )

    # Incomplete report publications.
    for directory in REPORTS_DIR.iterdir():

        if is_link_or_junction(directory):
            continue

        if not directory.is_dir():
            continue

        if not re.fullmatch(
            UUID_PATTERN,
            directory.name,
        ):
            continue

        merge(
            _cleanup_directory(
                directory,
                lambda name: bool(
                    REPORT_TEMP_PATTERN.fullmatch(name)
                ),
                cutoff,
            )
        )

    removed_directories = (
        cleanup_empty_duckdb_directories()
    )

    logger.info(
        "Empty DuckDB directories removed: %s",
        removed_directories,
    )

    return summary


def cleanup_empty_duckdb_directories() -> int:
    directory = get_duckdb_temp_dir()

    cutoff = (
        time.time() - TEMP_FILE_MAX_AGE_SECONDS
    )

    removed = 0

    for path in directory.iterdir():

        if not re.fullmatch(
            r"[0-9a-f]{32}",
            path.name,
        ):
            continue

        try:
            if is_link_or_junction(path):
                continue

            if not path.is_dir():
                continue

            if path.stat().st_mtime >= cutoff:
                continue

            # rmdir never recursively deletes files.
            path.rmdir()

            removed += 1

        except OSError:
            continue

    return removed
