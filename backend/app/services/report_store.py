import json
import re
import logging

from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from uuid import uuid4

from app.core.config import BACKEND_DIR

from app.core.storage_security import (
    StorageSecurityError,
    is_valid_storage_id,
    is_link_or_junction,
    safe_storage_path,
)

from app.services.storage_capacity import (
    ensure_storage_capacity,
)


logger = logging.getLogger(__name__)

REPORTS_DIR = BACKEND_DIR / "storage" / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

_REPORT_LOCK = RLock()

ALLOWED_REPORT_FORMATS = {"pdf", "xlsx"}

MAX_REPORT_METADATA_BYTES = 1024 * 1024


def _valid_uuid(value: str) -> bool:
    """Validate canonical report and dataset identifiers."""

    return is_valid_storage_id(value)


def _dataset_report_dir(
    dataset_id: str,
    create: bool = False,
) -> Path:

    if not _valid_uuid(dataset_id):
        raise ValueError("Invalid dataset ID.")

    if (
        is_link_or_junction(REPORTS_DIR.parent)
        or is_link_or_junction(REPORTS_DIR)
    ):
        raise StorageSecurityError(
            "Unsafe report storage directory."
        )

    root = REPORTS_DIR.resolve(strict=True)

    directory = root / dataset_id

    if is_link_or_junction(directory):
        raise StorageSecurityError(
            "Unsafe dataset report directory."
        )

    if directory.resolve().parent != root:
        raise StorageSecurityError(
            "Report directory is outside the storage root."
        )

    if create:
        directory.mkdir(
            parents=False,
            exist_ok=True,
        )

    if directory.exists() and not directory.is_dir():
        raise StorageSecurityError(
            "Invalid dataset report directory."
        )

    return directory


def create_report_id() -> str:
    return str(uuid4())


def sanitize_filename(filename: str) -> str:
    """Create a safe report filename component."""

    filename = str(filename).replace("\\", "/")

    name = Path(filename).stem

    name = re.sub(
        r"[^a-zA-Z0-9_-]+",
        "_",
        name,
    )

    name = name.strip("_")

    return (name or "dataset")[:80]


def _safe_report_filename(
    filename: str,
    report_format: str,
) -> str:

    return (
        f"{sanitize_filename(filename)}."
        f"{report_format}"
    )


def _validate_report_metadata(
    metadata: dict,
    dataset_id: str,
    report_id: str,
) -> bool:

    if not isinstance(metadata, dict):
        return False

    if metadata.get("dataset_id") != dataset_id:
        return False

    if metadata.get("report_id") != report_id:
        return False

    report_format = metadata.get("format")

    if report_format not in ALLOWED_REPORT_FORMATS:
        return False

    filename = metadata.get("filename")

    if not isinstance(filename, str):
        return False

    if not re.fullmatch(
        r"[a-zA-Z0-9_-]{1,160}\.(pdf|xlsx)",
        filename,
    ):
        return False

    if not filename.endswith(f".{report_format}"):
        return False

    file_size = metadata.get("file_size")

    if type(file_size) is not int or file_size <= 0:
        return False

    created_at = metadata.get("created_at")

    if not isinstance(created_at, str):
        return False

    try:
        timestamp = datetime.fromisoformat(created_at)

        if timestamp.tzinfo is None:
            return False

    except ValueError:
        return False

    return True


def _read_report_metadata(
    directory: Path,
    dataset_id: str,
    report_id: str,
) -> dict | None:

    if not _valid_uuid(report_id):
        return None

    if not directory.is_dir():
        return None

    try:
        metadata_path = safe_storage_path(
            directory,
            f"{report_id}.json",
        )

        if not metadata_path.is_file():
            return None

        with metadata_path.open("rb") as file:
            content = file.read(
                MAX_REPORT_METADATA_BYTES + 1
            )

        if len(content) > MAX_REPORT_METADATA_BYTES:
            return None

        metadata = json.loads(
            content.decode("utf-8")
        )

        if not _validate_report_metadata(
            metadata,
            dataset_id,
            report_id,
        ):
            return None

        return metadata

    except (
        OSError,
        ValueError,
        UnicodeError,
        RecursionError,
    ):
        return None


def _cleanup_report_files(paths) -> None:
    """Remove files created by an unsuccessful write."""

    for path in paths:
        try:
            path.unlink(missing_ok=True)

        except OSError:
            logger.warning(
                "Unable to clean up a report storage file."
            )


def save_report(
    dataset_id: str,
    report_id: str,
    filename: str,
    report_format: str,
    content: bytes,
    metadata: dict,
) -> dict:
    """Securely save a report and its metadata."""

    if not _valid_uuid(dataset_id):
        raise ValueError("Invalid dataset ID.")

    if not _valid_uuid(report_id):
        raise ValueError("Invalid report ID.")

    if report_format not in ALLOWED_REPORT_FORMATS:
        raise ValueError("Unsupported report format.")

    if not isinstance(content, bytes) or not content:
        raise ValueError("Generated report is empty.")

    if not isinstance(metadata, dict):
        raise ValueError("Invalid report metadata.")

    if report_format == "pdf":
        if not content.startswith(b"%PDF-"):
            raise ValueError("Invalid generated PDF report.")

    elif report_format == "xlsx":
        if not content.startswith(b"PK\x03\x04"):
            raise ValueError("Invalid generated Excel report.")

    safe_filename = _safe_report_filename(
        filename,
        report_format,
    )

    complete_metadata = {
        **metadata,
        "report_id": report_id,
        "dataset_id": dataset_id,
        "filename": safe_filename,
        "format": report_format,
        "file_size": len(content),
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),
    }

    metadata_content = json.dumps(
        complete_metadata,
        ensure_ascii=False,
        indent=2,
        default=str,
    ).encode("utf-8")

    if len(metadata_content) > MAX_REPORT_METADATA_BYTES:
        raise ValueError(
            "Report metadata exceeds the allowed size."
        )

    with _REPORT_LOCK:

        ensure_storage_capacity(
            len(content) + len(metadata_content)
        )

        directory = _dataset_report_dir(
            dataset_id,
            create=True,
        )

        report_path = safe_storage_path(
            directory,
            f"{report_id}.{report_format}",
        )

        metadata_path = safe_storage_path(
            directory,
            f"{report_id}.json",
        )

        # Prevent overwriting an existing report.
        for extension in ("pdf", "xlsx", "json"):

            existing_path = safe_storage_path(
                directory,
                f"{report_id}.{extension}",
            )

            if existing_path.exists():
                raise ValueError(
                    "Report identifier already exists."
                )

        temp_id = uuid4().hex

        temp_path = safe_storage_path(
            directory,
            f"{report_id}.{temp_id}.tmp.{report_format}",
        )

        temp_metadata_path = safe_storage_path(
            directory,
            f"{report_id}.{temp_id}.tmp.json",
        )

        created_paths = []

        try:
            with temp_path.open("xb") as file:
                created_paths.append(temp_path)

                file.write(content)
                file.flush()

            with temp_metadata_path.open("xb") as file:
                created_paths.append(temp_metadata_path)

                file.write(metadata_content)
                file.flush()

            # Temporary files are already included in
            # the workspace storage usage calculation.
            ensure_storage_capacity()

            temp_path.replace(report_path)
            created_paths.append(report_path)

            temp_metadata_path.replace(metadata_path)
            created_paths.append(metadata_path)

            return complete_metadata

        except Exception:
            _cleanup_report_files(created_paths)
            raise


def get_report_path(
    dataset_id: str,
    report_id: str,
) -> Path | None:

    if not _valid_uuid(dataset_id):
        return None

    if not _valid_uuid(report_id):
        return None

    with _REPORT_LOCK:

        try:
            directory = _dataset_report_dir(dataset_id)

            metadata = _read_report_metadata(
                directory,
                dataset_id,
                report_id,
            )

            if metadata is None:
                return None

            report_format = metadata["format"]

            report_path = safe_storage_path(
                directory,
                f"{report_id}.{report_format}",
            )

            if not report_path.is_file():
                return None

            if (
                report_path.stat().st_size
                != metadata["file_size"]
            ):
                return None

            return report_path

        except (OSError, ValueError):
            return None


def get_report_metadata(
    dataset_id: str,
    report_id: str,
) -> dict | None:

    if not _valid_uuid(dataset_id):
        return None

    if not _valid_uuid(report_id):
        return None

    with _REPORT_LOCK:

        try:
            directory = _dataset_report_dir(dataset_id)

            metadata = _read_report_metadata(
                directory,
                dataset_id,
                report_id,
            )

            if metadata is None:
                return None

            if get_report_path(
                dataset_id,
                report_id,
            ) is None:
                return None

            return metadata

        except (OSError, ValueError):
            return None


def list_dataset_reports(
    dataset_id: str,
) -> list[dict]:

    if not _valid_uuid(dataset_id):
        raise ValueError("Invalid dataset ID.")

    reports = []

    with _REPORT_LOCK:

        directory = _dataset_report_dir(dataset_id)

        if not directory.is_dir():
            return reports

        for metadata_path in directory.glob("*.json"):

            report_id = metadata_path.stem

            # Ignore temporary and malformed metadata files.
            if not _valid_uuid(report_id):
                continue

            metadata = get_report_metadata(
                dataset_id,
                report_id,
            )

            if metadata is not None:
                reports.append(metadata)

    return sorted(
        reports,
        key=lambda item: item.get("created_at", ""),
        reverse=True,
    )


def delete_dataset_report(
    dataset_id: str,
    report_id: str,
) -> bool:

    if not _valid_uuid(dataset_id):
        return False

    if not _valid_uuid(report_id):
        return False

    with _REPORT_LOCK:

        try:
            directory = _dataset_report_dir(dataset_id)

            if not directory.is_dir():
                return False

            report_path = get_report_path(
                dataset_id,
                report_id,
            )

            if report_path is None:
                return False

            metadata_path = safe_storage_path(
                directory,
                f"{report_id}.json",
            )

            report_path.unlink()
            metadata_path.unlink(missing_ok=True)

            return True

        except StorageSecurityError:
            return False