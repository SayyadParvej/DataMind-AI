from app.core.config import settings
from app.services.gemini_service import GeminiServiceError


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

from app.services.insight_service import (
    generate_dataset_insights,
    InsightGenerationError,
)


router = APIRouter(
    prefix="/api/v1/datasets",
    tags=["AI Insights"],
)


@router.post("/{dataset_id}/insights")
@dataset_locked
def generate_insights(dataset_id: str):
    """Generate AI-powered insights without loading the full dataset."""

    # 1. Retrieve the persistent Parquet dataset.
    try:
        parquet_path = get_dataset_path(dataset_id)

    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found. Please upload the dataset again.",
        )

    if parquet_path is None or not parquet_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Dataset not found. Please upload the dataset again.",
        )

    # 2. Analyze Parquet using DuckDB and cached classifications.
    try:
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

    except DuckDBCapacityError:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to analyze the dataset.",
        )

    # 3. Generate AI insights after releasing the DuckDB slot.
    try:
        insights = generate_dataset_insights(
            analysis,
            timeout_seconds=settings.gemini_insights_timeout_seconds,
        )

        return {
            "success": True,
            "dataset_id": dataset_id,
            "insights": insights,
        }

    except GeminiServiceError:
        raise

    except InsightGenerationError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate dataset insights.",
        )
