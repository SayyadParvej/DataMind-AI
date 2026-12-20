from app.services.storage_lifecycle import get_upload_temp_dir


import tempfile
from pathlib import Path

import pandas as pd

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
)

from starlette.concurrency import run_in_threadpool

from app.core.config import settings

from app.core.file_security import (
    FileSecurityError,
    validate_uploaded_file,
)

from app.services.storage_capacity import (
    StorageCapacityError,
    ensure_storage_capacity,
    ensure_temporary_disk_capacity,
)

from app.services.duckdb_manager import (
    get_duckdb_connection,
    duckdb_query_slot,
    dataset_locked,
    DuckDBCapacityError,
    UploadCapacityError,
    acquire_upload_slot,
    release_upload_slot,
)

from app.services.duckdb_profiling import (
    profile_parquet_dataset,
)

from app.services.dataset_store import (
    save_csv_file,
    get_dataset_path,
    get_dataset_metadata,
    list_datasets,
    delete_dataset,
)

from app.services.xlsx_ingestion import save_xlsx_file


router = APIRouter(
    prefix="/api/v1/datasets",
    tags=["Dataset Management"],
)


# Upload limits
MAX_CSV_FILE_SIZE = 500 * 1024 * 1024
MAX_XLSX_FILE_SIZE = 50 * 1024 * 1024

MAX_CSV_ROWS = settings.max_csv_rows
MAX_XLSX_ROWS = 100_000

MAX_COLUMNS = settings.max_dataset_columns

UPLOAD_CHUNK_SIZE = 1024 * 1024

ALLOWED_EXTENSIONS = {"csv", "xlsx"}


def get_preview(parquet_path: Path) -> list:
    """Retrieve the first 10 rows directly from Parquet."""

    connection = get_duckdb_connection()

    try:
        preview_df = connection.execute(
            "SELECT * FROM read_parquet(?) LIMIT 10",
            [str(parquet_path)],
        ).fetchdf()

        preview_df = preview_df.astype(object).where(
            pd.notna(preview_df),
            None,
        )

        return preview_df.to_dict(orient="records")

    finally:
        connection.close()


def _process_uploaded_dataset(
    temp_path: Path,
    filename: str,
    extension: str,
):
    """Process an upload and clean up storage if processing fails."""

    dataset_id = None

    try:
        validate_uploaded_file(
            file_path=temp_path,
            extension=extension,
        )

        with duckdb_query_slot():

            if extension == "csv":
                dataset_id = save_csv_file(
                    csv_path=temp_path,
                    filename=filename,
                    max_rows=MAX_CSV_ROWS,
                    max_columns=MAX_COLUMNS,
                )

            else:
                dataset_id = save_xlsx_file(
                    xlsx_path=temp_path,
                    filename=filename,
                    max_rows=MAX_XLSX_ROWS,
                    max_columns=MAX_COLUMNS,
                )

            parquet_path = get_dataset_path(dataset_id)

            if parquet_path is None or not parquet_path.exists():
                raise RuntimeError(
                    "Unable to locate the stored dataset."
                )

            profile = profile_parquet_dataset(parquet_path)
            preview = get_preview(parquet_path)

            return dataset_id, profile, preview

    except Exception:
        if dataset_id is not None:
            try:
                delete_dataset(dataset_id)
            except Exception:
                # Preserve the original processing error.
                pass

        raise


async def save_upload_to_temp_file(
    file: UploadFile,
    extension: str,
    max_file_size: int,
) -> tuple[Path, int]:
    """Stream an uploaded file to temporary disk storage."""

    ensure_storage_capacity(1)

    upload_directory = get_upload_temp_dir()

    ensure_temporary_disk_capacity(
        upload_directory,
    )

    temp_file = tempfile.NamedTemporaryFile(
        dir=upload_directory,
        mode="wb",
        suffix=f".{extension}",
        prefix="datamind_upload_",
        delete=False,
    )

    temp_path = Path(temp_file.name)
    total_size = 0

    try:
        with temp_file:
            while True:
                chunk = await file.read(UPLOAD_CHUNK_SIZE)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > max_file_size:
                    raise HTTPException(
                        status_code=413,
                        detail=(
                            f"File exceeds the "
                            f"{max_file_size // (1024 * 1024)} MB limit."
                        ),
                    )

                ensure_temporary_disk_capacity(
                    temp_path.parent,
                    len(chunk),
                )

                ensure_storage_capacity(
                    len(chunk),
                )

                temp_file.write(chunk)

        if total_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty.",
            )

        return temp_path, total_size

    except Exception:
        if temp_path.exists():
            temp_path.unlink()

        raise


@router.post("/upload")
async def upload_dataset(
    file: UploadFile = File(...),
):
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required.",
        )

    filename = Path(file.filename).name
    extension = filename.lower().rsplit(".", 1)[-1]

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only CSV and XLSX files are supported.",
        )

    max_file_size = (
        MAX_CSV_FILE_SIZE
        if extension == "csv"
        else MAX_XLSX_FILE_SIZE
    )

    temp_path = None
    upload_slot_acquired = False

    try:
        # Reject excess uploads immediately.
        upload_slot_acquired = acquire_upload_slot()

        if not upload_slot_acquired:
            raise UploadCapacityError(
                "Upload capacity is currently full. "
                "Please wait for an active upload to finish and retry."
            )

        temp_path, file_size = await save_upload_to_temp_file(
            file=file,
            extension=extension,
            max_file_size=max_file_size,
        )

        dataset_id, profile, preview = await run_in_threadpool(
            _process_uploaded_dataset,
            temp_path,
            filename,
            extension,
        )

        return {
            "success": True,
            "message": "Dataset uploaded successfully.",
            "dataset_id": dataset_id,
            "filename": filename,
            "preview": preview,
            "profile": profile,
        }

    except StorageCapacityError:
        raise

    except UploadCapacityError:
        raise

    except DuckDBCapacityError:
        raise

    except HTTPException:
        raise

    except FileSecurityError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except (ValueError, UnicodeError) as exc:
        message = str(exc)

        if (
            "row limit" in message.lower()
            or "column limit" in message.lower()
        ):
            raise HTTPException(
                status_code=413,
                detail=message,
            )

        raise HTTPException(
            status_code=400,
            detail=message,
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to process the uploaded dataset.",
        )

    finally:
        try:
            if temp_path is not None and temp_path.exists():
                temp_path.unlink()
        finally:
            try:
                await file.close()
            finally:
                if upload_slot_acquired:
                    release_upload_slot()


@router.get("")
def get_all_datasets():
    """List all uploaded datasets."""

    datasets = list_datasets()

    return {
        "success": True,
        "total_datasets": len(datasets),
        "datasets": datasets,
    }


@router.get("/{dataset_id}")
@dataset_locked
def get_dataset_details(dataset_id: str):
    """Get metadata and profile without loading the full dataset."""

    metadata = get_dataset_metadata(dataset_id)
    parquet_path = get_dataset_path(dataset_id)

    if (
        metadata is None
        or parquet_path is None
        or not parquet_path.exists()
    ):
        raise HTTPException(
            status_code=404,
            detail="Dataset not found.",
        )

    try:
        with duckdb_query_slot():
            profile = profile_parquet_dataset(parquet_path)

        return {
            "success": True,
            "dataset": metadata,
            "profile": profile,
        }

    except DuckDBCapacityError:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate dataset profile.",
        )


@router.delete("/{dataset_id}")
@dataset_locked
def remove_dataset(dataset_id: str):
    """Delete a dataset and its metadata."""

    deleted = delete_dataset(dataset_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found.",
        )

    return {
        "success": True,
        "message": "Dataset deleted successfully.",
        "dataset_id": dataset_id,
    }
