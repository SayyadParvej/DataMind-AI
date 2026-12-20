from app.services.storage_capacity import StorageCapacityError

import logging

from fastapi import APIRouter, HTTPException

from app.schemas.transformation import TransformationRequest

from app.services.dataset_store import get_dataset_path

from app.services.duckdb_manager import (
    duckdb_query_slot,
    dataset_locked,
    DuckDBCapacityError,
)

from app.analytics.duckdb_transformations import (
    preview_parquet_transformations,
    apply_parquet_transformations,
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/v1/datasets",
    tags=["Data Transformations"],
)


def _get_valid_dataset_path(dataset_id: str):
    try:
        path = get_dataset_path(dataset_id)

        if path is None or not path.exists():
            raise HTTPException(
                status_code=404,
                detail="Dataset not found.",
            )

        return path

    except HTTPException:
        raise

    except (ValueError, FileNotFoundError):
        raise HTTPException(
            status_code=404,
            detail="Dataset not found.",
        )


@router.post("/{dataset_id}/transformations/preview")
@dataset_locked
def preview_transformations(
    dataset_id: str,
    request: TransformationRequest,
):
    parquet_path = _get_valid_dataset_path(dataset_id)

    try:
        with duckdb_query_slot():
            result = preview_parquet_transformations(
                parquet_path=parquet_path,
                request=request,
            )

        return {
            "success": True,
            "dataset_id": dataset_id,
            "preview": result,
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
            detail="Dataset not found.",
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        logger.exception(
            "Transformation preview failed for dataset %s",
            dataset_id,
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to preview dataset transformations.",
        ) from exc


@router.post("/{dataset_id}/transformations/apply")
@dataset_locked
def apply_transformations(
    dataset_id: str,
    request: TransformationRequest,
):
    _get_valid_dataset_path(dataset_id)

    try:
        with duckdb_query_slot():
            result = apply_parquet_transformations(
                dataset_id=dataset_id,
                request=request,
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
            detail="Dataset not found.",
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        logger.exception(
            "Transformation apply failed for dataset %s",
            dataset_id,
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to apply dataset transformations.",
        ) from exc