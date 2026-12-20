import os
import shutil

from pathlib import Path
from threading import RLock

from app.core.config import BACKEND_DIR, settings


STORAGE_ROOT = BACKEND_DIR / "storage"

_STORAGE_LOCK = RLock()

MIB = 1024 * 1024


class StorageCapacityError(Exception):
    """Raised when insufficient storage capacity is available."""


def get_storage_usage() -> int:
    """Calculate workspace storage usage without following links."""

    total_bytes = 0

    if not STORAGE_ROOT.exists():
        return 0

    for directory, subdirectories, filenames in os.walk(
        STORAGE_ROOT,
        followlinks=False,
    ):
        directory_path = Path(directory)

        safe_directories = []

        for name in subdirectories:
            candidate = directory_path / name

            if candidate.is_symlink():
                continue

            if candidate.is_junction():
                continue

            safe_directories.append(name)

        subdirectories[:] = safe_directories

        for filename in filenames:
            path = directory_path / filename

            try:
                if path.is_symlink():
                    continue

                if path.is_file():
                    total_bytes += path.stat().st_size

            except FileNotFoundError:
                # A concurrent operation removed the file.
                continue

    return total_bytes


def get_storage_capacity() -> dict:
    """Return workspace quota and disk capacity information."""

    with _STORAGE_LOCK:
        STORAGE_ROOT.mkdir(
            parents=True,
            exist_ok=True,
        )

        usage = get_storage_usage()

        disk = shutil.disk_usage(STORAGE_ROOT)

        quota = settings.max_storage_mb * MIB

        minimum_free = (
            settings.min_free_disk_mb * MIB
        )

        available = max(
            0,
            min(
                quota - usage,
                disk.free - minimum_free,
            ),
        )

        return {
            "used_bytes": usage,
            "quota_bytes": quota,
            "available_bytes": available,
            "disk_free_bytes": disk.free,
            "minimum_free_bytes": minimum_free,
            "usage_percentage": round(
                usage / quota * 100,
                2,
            ),
        }


def ensure_storage_capacity(
    required_bytes: int = 0,
) -> None:
    """Reject new writes when storage capacity is insufficient."""

    if type(required_bytes) is not int:
        raise ValueError(
            "Required storage size must be an integer."
        )

    if required_bytes < 0:
        raise ValueError(
            "Required storage size cannot be negative."
        )

    with _STORAGE_LOCK:
        capacity = get_storage_capacity()

        if (
            capacity["used_bytes"] + required_bytes
            > capacity["quota_bytes"]
        ):
            raise StorageCapacityError(
                "Workspace storage quota exceeded. "
                "Delete unused datasets or reports and retry."
            )

        if (
            capacity["disk_free_bytes"] - required_bytes
            < capacity["minimum_free_bytes"]
        ):
            raise StorageCapacityError(
                "Insufficient disk space. "
                "Free some storage space and retry."
            )


def ensure_temporary_disk_capacity(
    directory: str | Path,
    required_bytes: int = 0,
) -> None:
    """Check disk capacity for temporary processing files."""

    if type(required_bytes) is not int or required_bytes < 0:
        raise ValueError(
            "Invalid required storage size."
        )

    disk = shutil.disk_usage(directory)

    minimum_free = (
        settings.min_free_disk_mb * MIB
    )

    if disk.free - required_bytes < minimum_free:
        raise StorageCapacityError(
            "Insufficient temporary disk space "
            "to process the dataset."
        )