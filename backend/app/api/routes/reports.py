from app.services.gemini_service import GeminiServiceError

from app.services.report_store import get_report_metadata

from app.services.storage_capacity import (
    StorageCapacityError,
    ensure_storage_capacity,
)


from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.analytics.duckdb_analyzer import analyze_parquet_dataset

from app.schemas.reports import ReportGenerationRequest

from app.services.dataset_store import (
    get_dataset_path,
    get_dataset_metadata,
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

from app.services.report_store import (
    create_report_id,
    save_report,
    list_dataset_reports,
    get_report_path,
    delete_dataset_report,
    sanitize_filename,
)

from app.services.pdf_report import generate_pdf_report
from app.services.excel_report import generate_excel_report


router = APIRouter(
    prefix="/api/v1/datasets",
    tags=["Reports"],
)


def _get_dataset_or_404(dataset_id: str):
    """Retrieve and validate an existing dataset."""

    parquet_path = get_dataset_path(dataset_id)

    if parquet_path is None or not parquet_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Dataset not found. Please upload the dataset again.",
        )

    metadata = get_dataset_metadata(dataset_id)

    if metadata is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset metadata was not found.",
        )

    return parquet_path, metadata


@router.post("/{dataset_id}/reports")
@dataset_locked
def generate_report(
    dataset_id: str,
    request: ReportGenerationRequest,
):
    """Generate and store a PDF or Excel analysis report."""

    parquet_path, metadata = _get_dataset_or_404(dataset_id)

    # Reject report generation when storage is unavailable.
    ensure_storage_capacity(1)

    # 1. Calculate analytics while holding the DuckDB query slot.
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

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to analyze the dataset for report generation.",
        )

    # 2. Generate AI insights after releasing the DuckDB query slot.
    insights = {
        "executive_summary": (
            "AI-generated executive summary was not requested."
        ),
        "key_insights": [],
        "recommendations": [],
        "data_quality_notes": [],
    }

    needs_ai = any([
        request.include_ai_insights,
        request.include_recommendations,
        request.include_data_quality,
    ])

    if needs_ai:
        try:
            insights = generate_dataset_insights(analysis)

        except GeminiServiceError:
            raise

        except InsightGenerationError as exc:
            raise HTTPException(
                status_code=502,
                detail=str(exc),
            ) from exc

    # 3. Respect the requested report sections.
    report_insights = dict(insights)

    if not request.include_ai_insights:
        report_insights["key_insights"] = []

    if not request.include_recommendations:
        report_insights["recommendations"] = []

    if not request.include_data_quality:
        report_insights["data_quality_notes"] = []

    report_options = request.model_dump()

    # 4. Generate the requested file.
    dataset_filename = metadata.get("filename", "dataset")

    try:
        if request.format == "pdf":
            content = generate_pdf_report(
                analysis=analysis,
                insights=report_insights,
                dataset_filename=dataset_filename,
                options=report_options,
            )

        else:
            content = generate_excel_report(
                analysis=analysis,
                insights=report_insights,
                dataset_filename=dataset_filename,
                options=report_options,
            )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate the requested report.",
        )

    # 5. Save the generated report and its metadata.
    report_id = create_report_id()

    safe_dataset_name = sanitize_filename(dataset_filename)

    report_filename = (
        f"{safe_dataset_name}_analysis_report_{report_id[:8]}."
        f"{request.format}"
    )

    try:
        saved_metadata = save_report(
            dataset_id=dataset_id,
            report_id=report_id,
            filename=report_filename,
            report_format=request.format,
            content=content,
            metadata={
                "include_ai_insights": request.include_ai_insights,
                "include_recommendations": request.include_recommendations,
                "include_data_quality": request.include_data_quality,
                "include_statistics": request.include_statistics,
                "include_business_metrics": request.include_business_metrics,
            },
        )

    except StorageCapacityError:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to save the generated report.",
        )

    return {
        "success": True,
        "report_id": saved_metadata["report_id"],
        "dataset_id": saved_metadata["dataset_id"],
        "filename": saved_metadata["filename"],
        "format": saved_metadata["format"],
        "created_at": saved_metadata["created_at"],
        "file_size": saved_metadata["file_size"],
    }


@router.get("/{dataset_id}/reports")
def get_report_history(dataset_id: str):
    """Return report history for a dataset."""

    _get_dataset_or_404(dataset_id)

    try:
        reports = list_dataset_reports(dataset_id)

        return {
            "success": True,
            "dataset_id": dataset_id,
            "total_reports": len(reports),
            "reports": reports,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve report history.",
        )


@router.get("/{dataset_id}/reports/{report_id}/download")
def download_report(dataset_id: str, report_id: str):
    """Download a previously generated report."""

    _get_dataset_or_404(dataset_id)

    try:
        report_path = get_report_path(dataset_id, report_id)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    if report_path is None:
        raise HTTPException(
            status_code=404,
            detail="Report not found.",
        )

    report_metadata = get_report_metadata(
        dataset_id,
        report_id,
    )

    if report_metadata is None:
        raise HTTPException(
            status_code=404,
            detail="Report not found.",
        )

    media_types = {
        ".pdf": "application/pdf",
        ".xlsx": (
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
    }

    return FileResponse(
        path=report_path,
        media_type=media_types[report_path.suffix],
        filename=report_metadata["filename"],
        content_disposition_type="attachment",
        headers={
            "Cache-Control": "no-store, private",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
        },
    )


@router.delete("/{dataset_id}/reports/{report_id}")
def delete_report(dataset_id: str, report_id: str):
    """Delete a generated report."""

    _get_dataset_or_404(dataset_id)

    try:
        deleted = delete_dataset_report(dataset_id, report_id)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Report not found.",
        )

    return {
        "success": True,
        "message": "Report deleted successfully.",
        "report_id": report_id,
    }
