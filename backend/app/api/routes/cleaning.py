from app.services.storage_capacity import StorageCapacityError


from fastapi import APIRouter, HTTPException

from app.schemas.cleaning import CleaningRequest
from app.analytics.duckdb_cleaning import (
    preview_parquet_cleaning,
    apply_parquet_cleaning,
)
from app.services.dataset_store import get_dataset_path
from app.services.duckdb_manager import (
    duckdb_query_slot,
    dataset_locked,
    DuckDBCapacityError,
)


router = APIRouter(
    prefix="/api/v1/datasets",
    tags=["Data Cleaning"],
)


@router.post("/{dataset_id}/cleaning/preview")
@dataset_locked
def preview_dataset_cleaning(
    dataset_id: str,
    request: CleaningRequest,
):
    """Preview cleaning operations without changing the dataset."""

    try:
        parquet_path = get_dataset_path(dataset_id)

        if parquet_path is None or not parquet_path.exists():
            raise HTTPException(
                status_code=404,
                detail="Dataset not found. Please upload it again.",
            )

        with duckdb_query_slot():
            preview = preview_parquet_cleaning(
                parquet_path,
                request,
            )

        return {
            "success": True,
            "dataset_id": dataset_id,
            "preview": preview,
        }

    except StorageCapacityError:
        raise

    except DuckDBCapacityError:
        raise

    except HTTPException:
        raise

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset file not found. Please upload it again.",
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Cleaning preview failed. Please try again.",
        )


@router.post("/{dataset_id}/cleaning/apply")
@dataset_locked
def apply_dataset_cleaning(
    dataset_id: str,
    request: CleaningRequest,
):
    """Create a separate dataset containing cleaned data."""

    try:
        parquet_path = get_dataset_path(dataset_id)

        if parquet_path is None or not parquet_path.exists():
            raise HTTPException(
                status_code=404,
                detail="Dataset not found. Please upload it again.",
            )

        with duckdb_query_slot():
            result = apply_parquet_cleaning(
                dataset_id,
                request,
            )

        return result

    except StorageCapacityError:
        raise

    except DuckDBCapacityError:
        raise

    except HTTPException:
        raise

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset file not found. Please upload it again.",
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Dataset cleaning failed. Please try again.",
        )
