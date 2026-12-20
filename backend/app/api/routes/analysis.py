
from fastapi import APIRouter, HTTPException

from app.analytics.duckdb_analyzer import analyze_parquet_dataset

from app.services.dataset_store import (
    get_dataset_path,
    get_or_create_column_types,
)

from app.services.duckdb_manager import (
    duckdb_query_slot,
    dataset_locked,
    DuckDBCapacityError,
)


router = APIRouter(
    prefix="/api/v1/datasets",
    tags=["Dataset Analysis"],
)


@router.get("/{dataset_id}/analysis")
@dataset_locked
def get_dataset_analysis(dataset_id: str):
    """Analyze a stored dataset using DuckDB and cached metadata."""

    try:
        parquet_path = get_dataset_path(dataset_id)

        if parquet_path is None or not parquet_path.exists():
            raise HTTPException(
                status_code=404,
                detail="Dataset not found. Please upload it again.",
            )

        with duckdb_query_slot():

            column_types = get_or_create_column_types(
                dataset_id,
                parquet_path,
            )

            analysis = analyze_parquet_dataset(
                parquet_path,
                column_types=column_types,
                dataset_id=dataset_id,
            )

        return {
            "success": True,
            "dataset_id": dataset_id,
            "analysis": analysis,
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
            detail="Analysis failed. Please check the dataset and try again.",
        )
