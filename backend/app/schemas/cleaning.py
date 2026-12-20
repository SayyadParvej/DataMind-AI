
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class MissingValueRule(BaseModel):
    """Configuration for handling missing values in one column."""

    column: str = Field(min_length=1, max_length=256)

    strategy: Literal[
        "mean",
        "median",
        "mode",
        "constant",
    ]

    value: str | int | float | bool | None = None

    model_config = {
        "extra": "forbid",
        "str_strip_whitespace": True,
    }

    @model_validator(mode="after")
    def validate_fill_value(self):
        if self.strategy == "constant" and self.value is None:
            raise ValueError(
                "A fill value is required for the constant strategy."
            )

        if self.strategy != "constant" and self.value is not None:
            raise ValueError(
                "A fill value is only allowed with the constant strategy."
            )

        return self


class OutlierRule(BaseModel):
    """Configuration for handling numerical outliers."""

    column: str = Field(min_length=1, max_length=256)

    action: Literal[
        "remove",
        "cap",
    ]

    method: Literal["iqr"] = "iqr"

    multiplier: float = Field(
        default=1.5,
        ge=0.1,
        le=5.0,
    )

    model_config = {
        "extra": "forbid",
        "str_strip_whitespace": True,
    }


class CleaningRequest(BaseModel):
    """Validated cleaning operations for a dataset."""

    remove_duplicates: bool = False

    remove_missing_rows: bool = False

    missing_values: list[MissingValueRule] = Field(
        default_factory=list,
        max_length=200,
    )

    outlier_rules: list[OutlierRule] = Field(
        default_factory=list,
        max_length=200,
    )

    model_config = {
        "extra": "forbid",
    }

    @model_validator(mode="after")
    def validate_unique_columns(self):
        missing_columns = [
            rule.column for rule in self.missing_values
        ]

        outlier_columns = [
            rule.column for rule in self.outlier_rules
        ]

        if len(missing_columns) != len(set(missing_columns)):
            raise ValueError(
                "Each column can have only one missing-value rule."
            )

        if len(outlier_columns) != len(set(outlier_columns)):
            raise ValueError(
                "Each column can have only one outlier rule."
            )

        return self
