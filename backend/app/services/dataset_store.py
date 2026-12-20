
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from uuid import uuid4


from app.core.config import BACKEND_DIR

from app.services.storage_capacity import (
    ensure_storage_capacity,
)

from app.core.storage_security import (
    StorageSecurityError,
    is_valid_storage_id,
    safe_storage_path,
    validate_dataset_metadata,
)
from app.services.duckdb_manager import get_duckdb_connection


# ============================================================
# STORAGE CONFIGURATION
# ============================================================

STORAGE_DIR = BACKEND_DIR / "storage"
DATASETS_DIR = STORAGE_DIR / "datasets"

DATASETS_DIR.mkdir(parents=True, exist_ok=True)

# Protect metadata read-modify-write operations across threads.
_METADATA_LOCK = RLock()


# ============================================================
# DATASET IDENTIFICATION
# ============================================================

def _is_valid_dataset_id(dataset_id: str) -> bool:
    """Validate a canonical dataset UUID."""
    return is_valid_storage_id(dataset_id)


def _sql_string(value: str) -> str:
    """Safely quote a SQL string literal."""
    return "'" + str(value).replace("'", "''") + "'"


def get_dataset_path(dataset_id: str) -> Path | None:
    """Return the Parquet file path for a valid dataset ID."""
    if not _is_valid_dataset_id(dataset_id):
        return None

    try:
        return safe_storage_path(
            DATASETS_DIR,
            f"{dataset_id}.parquet",
        )
    except StorageSecurityError:
        return None


def _get_metadata_path(dataset_id: str) -> Path | None:
    """Return the JSON metadata path for a valid dataset ID."""
    if not _is_valid_dataset_id(dataset_id):
        return None

    try:
        return safe_storage_path(
            DATASETS_DIR,
            f"{dataset_id}.json",
        )
    except StorageSecurityError:
        return None


# ============================================================
# METADATA MANAGEMENT
# ============================================================

def get_dataset_metadata(dataset_id: str) -> dict | None:
    """Retrieve metadata for a dataset."""

    metadata_path = _get_metadata_path(dataset_id)

    if metadata_path is None or not metadata_path.exists():
        return None

    try:
        with open(metadata_path, "r", encoding="utf-8") as file:
            metadata = json.load(file)

        if not validate_dataset_metadata(
            metadata,
            dataset_id,
        ):
            return None

        return metadata

    except (OSError, UnicodeError, json.JSONDecodeError):
        return None


def _update_metadata(dataset_id: str, updater) -> dict:
    """
    Safely update metadata without overwriting concurrent changes.

    Reads the latest metadata while holding the process-level lock,
    applies the update, and atomically publishes the JSON file.
    """

    metadata_path = _get_metadata_path(dataset_id)

    if metadata_path is None:
        raise ValueError("Invalid dataset ID.")

    with _METADATA_LOCK:
        metadata = get_dataset_metadata(dataset_id)

        if metadata is None:
            raise ValueError("Dataset metadata was not found.")

        updater(metadata)

        temp_metadata_path = metadata_path.with_name(
            f"{metadata_path.stem}.{uuid4().hex}.tmp.json"
        )

        try:
            with open(
                temp_metadata_path,
                "w",
                encoding="utf-8",
            ) as file:
                json.dump(
                    metadata,
                    file,
                    indent=4,
                    ensure_ascii=False,
                )

            os.replace(temp_metadata_path, metadata_path)

        finally:
            if temp_metadata_path.exists():
                temp_metadata_path.unlink()

        return metadata


def _write_metadata(
    dataset_id: str,
    filename: str,
    row_count: int,
    columns: list,
) -> None:
    """Write initial metadata and atomically publish dataset files."""

    parquet_path = get_dataset_path(dataset_id)
    metadata_path = _get_metadata_path(dataset_id)

    if parquet_path is None or metadata_path is None:
        raise ValueError("Invalid dataset ID.")

    temp_parquet_path = DATASETS_DIR / f"{dataset_id}.tmp.parquet"
    temp_metadata_path = DATASETS_DIR / f"{dataset_id}.tmp.json"

    metadata = {
        "dataset_id": dataset_id,
        "filename": filename,
        "row_count": int(row_count),
        "column_count": len(columns),
        "columns": [str(column) for column in columns],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        with open(
            temp_metadata_path,
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                metadata,
                file,
                indent=4,
                ensure_ascii=False,
            )

        ensure_storage_capacity()

        os.replace(temp_parquet_path, parquet_path)
        os.replace(temp_metadata_path, metadata_path)

    except Exception:
        for path in (
            temp_parquet_path,
            temp_metadata_path,
            parquet_path,
            metadata_path,
        ):
            if path.exists():
                path.unlink()

        raise


# ============================================================
# DATASET STORAGE
# ============================================================

def save_csv_file(
    csv_path: str | Path,
    filename: str,
    max_rows: int = 5_000_000,
    max_columns: int = 200,
) -> str:
    import duckdb

    ensure_storage_capacity(1)

    csv_path = Path(csv_path).resolve()

    if not csv_path.is_file():
        raise FileNotFoundError(
            "CSV file was not found."
        )

    if max_rows < 1 or max_columns < 1:
        raise ValueError(
            "Invalid dataset limits."
        )

    dataset_id = str(uuid4())

    temp_parquet_path = (
        DATASETS_DIR
        / f"{dataset_id}.tmp.parquet"
    )

    connection = None

    try:
        connection = get_duckdb_connection()

        source_path = csv_path.as_posix()
        output_path = (
            temp_parquet_path.resolve().as_posix()
        )

        def ingest(encoding):

            csv_source = (
                f"read_csv_auto("
                f"{_sql_string(source_path)}, "
                f"header=true, "
                f"encoding='{encoding}')"
            )

            schema = connection.execute(
                f"DESCRIBE SELECT * FROM {csv_source}"
            ).fetchall()

            columns = [row[0] for row in schema]

            if not columns:
                raise ValueError(
                    "The CSV contains no columns."
                )

            if len(columns) > max_columns:
                raise ValueError(
                    f"Dataset exceeds the "
                    f"{max_columns} column limit."
                )

            csv_query = (
                f"SELECT * FROM {csv_source} "
                f"LIMIT {max_rows + 1}"
            )

            connection.execute(
                f"COPY ({csv_query}) "
                f"TO {_sql_string(output_path)} "
                f"(FORMAT PARQUET)"
            )

            return columns

        try:
            columns = ingest("utf-8")

        except duckdb.Error as exc:

            message = str(exc).lower()

            encoding_error = any(
                marker in message
                for marker in (
                    "invalid unicode",
                    "invalid utf-8",
                    "invalid utf8",
                    "not valid utf-8",
                    "not valid utf8",
                )
            )

            if not encoding_error:
                raise

            temp_parquet_path.unlink(
                missing_ok=True
            )

            columns = ingest("latin-1")

        ensure_storage_capacity()

        row_count = connection.execute(
            "SELECT COUNT(*) FROM read_parquet(?)",
            [str(temp_parquet_path)],
        ).fetchone()[0]

        row_count = int(row_count)

        if row_count == 0:
            raise ValueError(
                "The uploaded CSV contains no data rows."
            )

        if row_count > max_rows:
            raise ValueError(
                f"Dataset exceeds the "
                f"{max_rows:,} row limit."
            )

        connection.close()
        connection = None

        _write_metadata(
            dataset_id=dataset_id,
            filename=filename,
            row_count=row_count,
            columns=columns,
        )

        return dataset_id

    except Exception:

        if connection is not None:
            connection.close()

        temp_parquet_path.unlink(
            missing_ok=True
        )

        raise


# ============================================================
# DATASET RETRIEVAL
# ============================================================

def list_datasets() -> list[dict]:
    """List datasets with valid metadata and Parquet files."""

    datasets = []

    for metadata_path in DATASETS_DIR.glob("*.json"):
        dataset_id = metadata_path.stem
        parquet_path = get_dataset_path(dataset_id)

        if parquet_path is None or not parquet_path.exists():
            continue

        metadata = get_dataset_metadata(dataset_id)

        if metadata is not None:
            datasets.append(metadata)

    datasets.sort(
        key=lambda item: item.get("created_at", ""),
        reverse=True,
    )

    return datasets


def delete_dataset(dataset_id: str) -> bool:
    """Delete a dataset's Parquet file and metadata."""

    parquet_path = get_dataset_path(dataset_id)
    metadata_path = _get_metadata_path(dataset_id)

    if parquet_path is None or metadata_path is None:
        return False

    with _METADATA_LOCK:
        existed = (
            parquet_path.exists()
            or metadata_path.exists()
        )

        if parquet_path.exists():
            parquet_path.unlink()

        if metadata_path.exists():
            metadata_path.unlink()

    return existed


# ============================================================
# COLUMN CLASSIFICATION CACHE
# ============================================================

def get_or_create_column_types(
    dataset_id: str,
    parquet_path: str | Path,
) -> dict:
    """
    Return cached column classifications or calculate and persist them.

    Cached classifications are validated against the actual Parquet schema.
    """

    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        raise FileNotFoundError(
            "Dataset Parquet file was not found."
        )

    metadata = get_dataset_metadata(dataset_id)

    connection = get_duckdb_connection()

    try:
        schema = connection.execute(
            "DESCRIBE SELECT * FROM read_parquet(?)",
            [str(parquet_path)],
        ).fetchall()

        actual_columns = [row[0] for row in schema]

    finally:
        connection.close()

    if not actual_columns:
        raise ValueError(
            "Dataset does not contain any columns."
        )

    if metadata is not None:
        cached_types = metadata.get("column_types")

        if isinstance(cached_types, dict):
            expected_categories = {
                "numerical",
                "categorical",
                "datetime",
                "boolean",
                "identifier",
                "high_cardinality",
            }

            if set(cached_types.keys()) == expected_categories:
                valid = all(
                    isinstance(cached_types[key], list)
                    and all(
                        isinstance(column, str)
                        for column in cached_types[key]
                    )
                    for key in expected_categories
                )

                if valid:
                    classified_columns = [
                        column
                        for key in expected_categories
                        for column in cached_types[key]
                    ]

                    valid = (
                        len(classified_columns)
                        == len(set(classified_columns))
                        and set(classified_columns)
                        == set(actual_columns)
                    )

                if valid:
                    return cached_types

    from app.analytics.duckdb_column_detector import (
        classify_parquet_columns,
    )

    column_types = classify_parquet_columns(parquet_path)

    if metadata is not None:
        _update_metadata(
            dataset_id,
            lambda current: current.update({
                "column_types": column_types,
            }),
        )

    return column_types


# ============================================================
# DATASET PROFILE CACHE
# ============================================================

def get_or_create_dataset_profile(
    dataset_id: str,
    parquet_path: str | Path,
) -> dict:
    """
    Return cached dataset profiling or calculate and persist it.
    """

    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        raise FileNotFoundError(
            "Dataset Parquet file was not found."
        )

    metadata = get_dataset_metadata(dataset_id)

    if metadata is None:
        raise ValueError(
            "Dataset metadata was not found."
        )

    cached_profile = metadata.get("profile")

    if isinstance(cached_profile, dict):
        overview = cached_profile.get("overview")
        columns = cached_profile.get("columns")

        if (
            isinstance(overview, dict)
            and isinstance(columns, list)
            and overview.get("total_rows") == metadata.get("row_count")
            and overview.get("total_columns") == metadata.get("column_count")
            and len(columns) == metadata.get("column_count")
        ):
            return cached_profile

    from app.services.duckdb_profiling import (
        profile_parquet_dataset,
    )

    profile = profile_parquet_dataset(parquet_path)

    _update_metadata(
        dataset_id,
        lambda current: current.update({
            "profile": profile,
        }),
    )

    return profile


# ============================================================
# VISUALIZATION CACHE
# ============================================================

def get_cached_visualizations(
    dataset_id: str,
    parquet_path: str | Path,
) -> dict | None:
    """Return cached chart results when the dataset file is unchanged."""

    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        return None

    metadata = get_dataset_metadata(dataset_id)

    if metadata is None:
        return None

    cached = metadata.get("visualizations")

    if not isinstance(cached, dict):
        return None

    stat = parquet_path.stat()

    if (
        cached.get("parquet_size") != stat.st_size
        or cached.get("parquet_mtime_ns") != stat.st_mtime_ns
        or not isinstance(cached.get("response"), dict)
    ):
        return None

    return cached["response"]


def save_cached_visualizations(
    dataset_id: str,
    parquet_path: str | Path,
    response: dict,
) -> None:
    """Persist generated chart results in dataset metadata."""

    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        raise FileNotFoundError(
            "Dataset Parquet file was not found."
        )

    stat = parquet_path.stat()

    _update_metadata(
        dataset_id,
        lambda current: current.update({
            "visualizations": {
                "parquet_size": stat.st_size,
                "parquet_mtime_ns": stat.st_mtime_ns,
                "response": response,
            },
        }),
    )
