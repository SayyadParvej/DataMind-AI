
from fastapi import APIRouter, HTTPException

from app.analytics.duckdb_data_quality import (
    analyze_parquet_data_quality,
)

from app.services.dataset_store import get_dataset_path

from app.services.duckdb_manager import (
    duckdb_query_slot,
    dataset_locked,
    DuckDBCapacityError,
)


router = APIRouter(
    prefix="/api/v1/datasets",
    tags=["Data Quality"],
)


@router.get("/{dataset_id}/quality")
@dataset_locked
def get_dataset_quality(dataset_id: str):
    """Generate a data quality report for a stored dataset."""

    try:
        parquet_path = get_dataset_path(dataset_id)

        if parquet_path is None or not parquet_path.exists():
            raise HTTPException(
                status_code=404,
                detail="Dataset not found. Please upload it again.",
            )

        with duckdb_query_slot():
            quality = analyze_parquet_data_quality(
                parquet_path,
                dataset_id=dataset_id,
            )

        return {
            "success": True,
            "dataset_id": dataset_id,
            "quality": quality,
        }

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
            detail="Data quality analysis failed. Please try again.",
        )
