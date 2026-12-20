from app.services.gemini_service import GeminiServiceError


import logging
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from app.services.dataset_store import (
    get_dataset_path,
    get_or_create_column_types,
)

from app.services.duckdb_manager import (
    duckdb_query_slot,
    dataset_locked,
    DuckDBCapacityError,
)

from app.services.chat_analytics import (
    calculate_chat_answer,
    ChatAnalyticsError,
)

from app.services.chat_response_service import (
    generate_chat_response,
    ChatResponseError,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/datasets",
    tags=["Data Chat"],
)


class ChatRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Question about the uploaded dataset.",
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError(
                "Question cannot be empty or contain only whitespace."
            )

        if len(value) > 500:
            raise ValueError(
                "Question cannot exceed 500 characters."
            )

        return value


@router.post("/{dataset_id}/chat")
@dataset_locked
def chat_with_dataset(
    dataset_id: str,
    request: ChatRequest,
):
    """Answer dataset questions using DuckDB and Gemini."""

    # 1. Validate dataset identifier.
    try:
        UUID(dataset_id)

    except (ValueError, TypeError, AttributeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset ID.",
        )

    # 2. Retrieve persistent Parquet dataset.
    try:
        parquet_path = get_dataset_path(dataset_id)

    except Exception:
        logger.exception(
            "Dataset lookup failed for dataset ID %s.",
            dataset_id,
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve the dataset.",
        )

    if parquet_path is None or not parquet_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Dataset not found. Please upload the dataset again.",
        )

    # 3. Calculate using DuckDB under the concurrency limit.
    try:
        with duckdb_query_slot():

            column_types = get_or_create_column_types(
                dataset_id,
                parquet_path,
            )

            calculation_result = calculate_chat_answer(
                request.question,
                parquet_path,
                column_types=column_types,
            )

    except DuckDBCapacityError:
        raise

    except ChatAnalyticsError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception:
        logger.exception(
            "Dataset analysis failed for dataset ID %s.",
            dataset_id,
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to analyze the dataset.",
        )

    # 4. Generate explanation after releasing the DuckDB slot.
    try:
        explanation = generate_chat_response(
            request.question,
            calculation_result,
        )

    except GeminiServiceError:
        raise

    except ChatResponseError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc

    except Exception:
        logger.exception(
            "Chat response generation failed for dataset ID %s.",
            dataset_id,
        )
        raise HTTPException(
            status_code=502,
            detail="Unable to generate an explanation. Please try again.",
        )

    # 5. Return verified calculation and explanation.
    return {
        "success": True,
        "dataset_id": dataset_id,
        "question": request.question,
        "answer": explanation,
        "calculation": calculation_result,
    }
