
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ReportGenerationRequest(BaseModel):
    """Configuration for generating a dataset report."""

    model_config = ConfigDict(extra="forbid")

    format: Literal["pdf", "xlsx"] = "pdf"

    include_ai_insights: bool = True

    include_recommendations: bool = True

    include_data_quality: bool = True

    include_statistics: bool = True

    include_business_metrics: bool = True


class ReportGenerationResponse(BaseModel):
    """Report generation metadata."""

    success: bool

    report_id: str

    dataset_id: str

    filename: str

    format: Literal["pdf", "xlsx"]

    created_at: str


class ReportHistoryItem(BaseModel):
    """A previously generated report."""

    report_id: str

    dataset_id: str

    filename: str

    format: Literal["pdf", "xlsx"]

    created_at: str

    file_size: int = Field(ge=0)
