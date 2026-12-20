
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class TypeConversionRule(BaseModel):
    column: str = Field(min_length=1, max_length=256)
    target_type: Literal[
        "integer",
        "bigint",
        "double",
        "varchar",
        "boolean",
        "date",
        "timestamp",
    ]
    date_format: str | None = Field(default=None, max_length=100)

    model_config = {"extra": "forbid", "str_strip_whitespace": True}


class TextTransformationRule(BaseModel):
    column: str = Field(min_length=1, max_length=256)
    operations: list[
        Literal[
            "trim",
            "lowercase",
            "uppercase",
            "collapse_whitespace",
            "remove_extra_spaces",
            "null_if_empty",
        ]
    ] = Field(min_length=1, max_length=6)

    model_config = {"extra": "forbid", "str_strip_whitespace": True}

    @model_validator(mode="after")
    def validate_unique_operations(self):
        if len(self.operations) != len(set(self.operations)):
            raise ValueError("Duplicate text operations are not allowed.")
        return self


class DateExtractionRule(BaseModel):
    source_column: str = Field(min_length=1, max_length=256)
    new_column: str = Field(min_length=1, max_length=256)
    part: Literal[
        "year",
        "quarter",
        "month",
        "month_name",
        "day",
        "day_name",
    ]

    model_config = {"extra": "forbid", "str_strip_whitespace": True}


class RenameColumnRule(BaseModel):
    old_name: str = Field(min_length=1, max_length=256)
    new_name: str = Field(min_length=1, max_length=256)

    model_config = {"extra": "forbid", "str_strip_whitespace": True}


class DerivedColumnRule(BaseModel):
    new_column: str = Field(min_length=1, max_length=256)

    operation: Literal[
        "add",
        "subtract",
        "multiply",
        "divide",
        "concat",
        "constant",
    ]

    columns: list[str] = Field(default_factory=list, max_length=10)

    value: str | int | float | bool | None = None

    separator: str = Field(default="", max_length=100)

    model_config = {"extra": "forbid", "str_strip_whitespace": True}

    @model_validator(mode="after")
    def validate_operation(self):
        if self.operation in {"add", "subtract", "multiply", "divide"}:
            if len(self.columns) != 2:
                raise ValueError(
                    "Arithmetic operations require exactly two columns."
                )

            if self.value is not None:
                raise ValueError(
                    "A value is not allowed for arithmetic operations."
                )

        elif self.operation == "concat":
            if len(self.columns) < 2:
                raise ValueError(
                    "Concatenation requires at least two columns."
                )

            if self.value is not None:
                raise ValueError(
                    "A value is not allowed for concatenation."
                )

        elif self.operation == "constant":
            if self.columns:
                raise ValueError(
                    "Constant operations cannot use source columns."
                )

            if self.value is None:
                raise ValueError(
                    "A value is required for constant operations."
                )

        if len(self.columns) != len(set(self.columns)):
            raise ValueError("Duplicate source columns are not allowed.")

        return self


class TransformationRequest(BaseModel):
    type_conversions: list[TypeConversionRule] = Field(
        default_factory=list,
        max_length=200,
    )

    text_transformations: list[TextTransformationRule] = Field(
        default_factory=list,
        max_length=200,
    )

    date_extractions: list[DateExtractionRule] = Field(
        default_factory=list,
        max_length=200,
    )

    rename_columns: list[RenameColumnRule] = Field(
        default_factory=list,
        max_length=200,
    )

    drop_columns: list[str] = Field(
        default_factory=list,
        max_length=200,
    )

    column_order: list[str] = Field(
        default_factory=list,
        max_length=200,
    )

    derived_columns: list[DerivedColumnRule] = Field(
        default_factory=list,
        max_length=200,
    )

    model_config = {"extra": "forbid"}

    @model_validator(mode="after")
    def validate_unique_rules(self):
        for rules, field_name in [
            (self.type_conversions, "type_conversions"),
            (self.text_transformations, "text_transformations"),
            (self.date_extractions, "date_extractions"),
            (self.rename_columns, "rename_columns"),
            (self.derived_columns, "derived_columns"),
        ]:
            if field_name == "date_extractions":
                names = [rule.new_column for rule in rules]
            elif field_name == "rename_columns":
                names = [rule.old_name for rule in rules]
            elif field_name == "derived_columns":
                names = [rule.new_column for rule in rules]
            else:
                names = [rule.column for rule in rules]

            if len(names) != len(set(names)):
                raise ValueError(
                    f"Duplicate column rules are not allowed in {field_name}."
                )

        if len(self.drop_columns) != len(set(self.drop_columns)):
            raise ValueError("Duplicate columns in drop_columns.")

        if len(self.column_order) != len(set(self.column_order)):
            raise ValueError("Duplicate columns in column_order.")

        return self
