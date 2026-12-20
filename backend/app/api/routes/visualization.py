
from fastapi import APIRouter, HTTPException

from app.services.dataset_store import (
    get_dataset_path,
    get_or_create_column_types,
    get_cached_visualizations,
    save_cached_visualizations,
)

from app.services.duckdb_manager import (
    duckdb_query_slot,
    dataset_locked,
    DuckDBCapacityError,
)

from app.visualization.duckdb_chart_selector import (
    generate_parquet_chart_recommendations,
)

from app.visualization.duckdb_chart_builder import (
    build_parquet_chart_config,
)


router = APIRouter(
    prefix="/api/v1/datasets",
    tags=["Data Visualization"],
)


def _get_parquet_path(dataset_id: str):
    """Retrieve the stored Parquet path for a dataset."""

    try:
        parquet_path = get_dataset_path(dataset_id)

    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found. Please upload it again.",
        )

    if parquet_path is None or not parquet_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Dataset not found. Please upload it again.",
        )

    return parquet_path


@router.get("/{dataset_id}/visualizations/recommendations")
@dataset_locked
def get_visualization_recommendations(dataset_id: str):
    """Generate chart recommendations using cached classifications."""

    parquet_path = _get_parquet_path(dataset_id)

    try:
        with duckdb_query_slot():
            column_types = get_or_create_column_types(
                dataset_id,
                parquet_path,
            )

            recommendations = generate_parquet_chart_recommendations(
                parquet_path,
                column_types=column_types,
            )

        return {
            "success": True,
            "dataset_id": dataset_id,
            "total_recommendations": len(recommendations),
            "recommendations": recommendations,
        }

    except DuckDBCapacityError:
        raise

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate chart recommendations.",
        )


@router.get("/{dataset_id}/visualizations/charts")
@dataset_locked
def get_generated_charts(dataset_id: str):
    """Return cached charts or generate and cache them."""

    parquet_path = _get_parquet_path(dataset_id)

    try:
        # Fast path: return cached charts without acquiring a query slot.
        cached_response = get_cached_visualizations(
            dataset_id,
            parquet_path,
        )

        if cached_response is not None:
            return cached_response

        with duckdb_query_slot():

            # Recheck after acquiring the slot to avoid duplicate generation.
            cached_response = get_cached_visualizations(
                dataset_id,
                parquet_path,
            )

            if cached_response is not None:
                return cached_response

            column_types = get_or_create_column_types(
                dataset_id,
                parquet_path,
            )

            recommendations = generate_parquet_chart_recommendations(
                parquet_path,
                column_types=column_types,
            )

            generated_charts = []
            failed_charts = []

            for recommendation in recommendations:
                try:
                    chart_config = build_parquet_chart_config(
                        parquet_path,
                        recommendation,
                        column_types=column_types,
                    )

                    generated_charts.append(chart_config)

                except DuckDBCapacityError:
                    raise

                except Exception:
                    failed_charts.append({
                        "chart_id": recommendation.get("chart_id"),
                        "title": recommendation.get("title"),
                        "reason": (
                            "Unable to generate this chart from "
                            "the available data."
                        ),
                    })

            response = {
                "success": True,
                "dataset_id": dataset_id,
                "total_recommendations": len(recommendations),
                "total_generated": len(generated_charts),
                "total_failed": len(failed_charts),
                "charts": generated_charts,
                "failed_charts": failed_charts,
            }

            if not failed_charts:
                save_cached_visualizations(
                    dataset_id,
                    parquet_path,
                    response,
                )

        return response

    except DuckDBCapacityError:
        raise

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate visualizations.",
        )
