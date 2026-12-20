import os

from pathlib import Path
from uuid import UUID


class StorageSecurityError(ValueError):
    """Raised when an unsafe storage operation is detected."""


def is_valid_storage_id(value: str) -> bool:
    """Accept only canonical lowercase UUID identifiers."""

    if not isinstance(value, str):
        return False

    if len(value) != 36:
        return False

    try:
        parsed = UUID(value)

        return str(parsed) == value

    except (ValueError, TypeError, AttributeError):
        return False


def is_link_or_junction(path: Path) -> bool:
    """Detect symbolic links and Windows directory junctions."""

    if path.is_symlink():
        return True

    is_junction = getattr(path, "is_junction", None)

    if callable(is_junction) and is_junction():
        return True

    return False


def safe_storage_path(
    root: str | Path,
    filename: str,
) -> Path:
    """Resolve a direct child path inside a trusted storage directory."""

    root = Path(root)

    if (
        not isinstance(filename, str)
        or not filename
        or filename in {".", ".."}
        or "/" in filename
        or "\\" in filename
        or ":" in filename
        or "\x00" in filename
        or filename.endswith((" ", "."))
    ):
        raise StorageSecurityError(
            "Invalid storage filename."
        )

    try:
        if is_link_or_junction(root):
            raise StorageSecurityError(
                "Unsafe storage directory."
            )

        resolved_root = root.resolve(strict=True)

        if not resolved_root.is_dir():
            raise StorageSecurityError(
                "Storage directory is unavailable."
            )

        candidate = resolved_root / filename

        if is_link_or_junction(candidate):
            raise StorageSecurityError(
                "Storage links are not allowed."
            )

        resolved_candidate = candidate.resolve()

        if resolved_candidate.parent != resolved_root:
            raise StorageSecurityError(
                "Storage path is outside the allowed directory."
            )

        if candidate.exists() and not candidate.is_file():
            raise StorageSecurityError(
                "Invalid storage file."
            )

        return candidate

    except (OSError, RuntimeError) as exc:
        raise StorageSecurityError(
            "Unable to resolve the storage path."
        ) from exc


def validate_dataset_metadata(
    metadata: dict,
    dataset_id: str,
) -> bool:
    """Validate required dataset metadata fields."""

    if not isinstance(metadata, dict):
        return False

    if not is_valid_storage_id(dataset_id):
        return False

    if metadata.get("dataset_id") != dataset_id:
        return False

    filename = metadata.get("filename")
    row_count = metadata.get("row_count")
    column_count = metadata.get("column_count")
    columns = metadata.get("columns")
    created_at = metadata.get("created_at")

    if not isinstance(filename, str) or not filename.strip():
        return False

    if type(row_count) is not int or row_count < 0:
        return False

    if type(column_count) is not int or column_count < 1:
        return False

    if not isinstance(columns, list):
        return False

    if len(columns) != column_count:
        return False

    if not all(
        isinstance(column, str)
        for column in columns
    ):
        return False

    if not isinstance(created_at, str) or not created_at:
        return False

    return True