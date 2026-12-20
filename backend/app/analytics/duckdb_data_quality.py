
from pathlib import Path

from app.services.duckdb_manager import get_duckdb_connection
from app.services.duckdb_profiling import profile_parquet_dataset
from app.analytics.duckdb_column_detector import (
    classify_parquet_columns,
    quote_identifier,
)
from app.analytics.duckdb_outliers import detect_parquet_outliers
from app.services.dataset_store import get_or_create_dataset_profile


def _get_additional_column_metrics(parquet_path: Path) -> dict:
    """Count blank strings, NaN values and distinct non-missing values."""

    connection = get_duckdb_connection()

    try:
        schema = connection.execute(
            "DESCRIBE SELECT * FROM read_parquet(?)",
            [str(parquet_path)],
        ).fetchall()

        expressions = []

        for index, row in enumerate(schema):
            quoted = quote_identifier(row[0])
            numeric_value = f"TRY_CAST({quoted} AS DOUBLE)"
            is_nan = f"COALESCE(isnan({numeric_value}), FALSE)"

            expressions.extend([
                f"""
                COUNT(*) FILTER (
                    WHERE {quoted} IS NOT NULL
                    AND TRIM(CAST({quoted} AS VARCHAR)) = ''
                ) AS empty_{index}
                """,
                f"""
                COUNT(*) FILTER (
                    WHERE {quoted} IS NOT NULL
                    AND {is_nan}
                ) AS nan_{index}
                """,
                f"""
                COUNT(DISTINCT CASE
                    WHEN {quoted} IS NULL
                    OR TRIM(CAST({quoted} AS VARCHAR)) = ''
                    OR {is_nan}
                    THEN NULL
                    ELSE CAST({quoted} AS VARCHAR)
                END) AS unique_non_missing_{index}
                """,
            ])

        if not expressions:
            return {}

        query = (
            "SELECT "
            + ", ".join(expressions)
            + " FROM read_parquet(?)"
        )

        result = connection.execute(
            query,
            [str(parquet_path)],
        ).fetchone()

        metrics = {}

        for index, row in enumerate(schema):
            offset = index * 3

            metrics[row[0]] = {
                "empty_string_count": int(result[offset] or 0),
                "nan_count": int(result[offset + 1] or 0),
                "unique_non_missing_values": int(
                    result[offset + 2] or 0
                ),
            }

        return metrics

    finally:
        connection.close()


def analyze_parquet_data_quality(
    parquet_path: str | Path,
    dataset_id: str | None = None,
) -> dict:
    """Generate a read-only data quality report using DuckDB."""

    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        raise FileNotFoundError(
            "Dataset Parquet file was not found."
        )

    if dataset_id:
        profile = get_or_create_dataset_profile(
            dataset_id,
            parquet_path,
        )
    else:
        profile = profile_parquet_dataset(parquet_path)

    column_types = classify_parquet_columns(parquet_path)

    outliers = detect_parquet_outliers(
        parquet_path,
        column_types["numerical"],
    )

    additional_metrics = _get_additional_column_metrics(
        parquet_path
    )

    overview = profile["overview"]
    total_rows = int(overview["total_rows"])
    total_columns = int(overview["total_columns"])
    total_cells = total_rows * total_columns

    columns = []
    constant_columns = []

    total_empty_strings = 0
    total_nan_values = 0
    total_missing_values = 0

    for column in profile["columns"]:
        name = column["column_name"]

        extra = additional_metrics.get(
            name,
            {
                "empty_string_count": 0,
                "nan_count": 0,
                "unique_non_missing_values": column["unique_values"],
            },
        )

        empty_count = extra["empty_string_count"]
        nan_count = extra["nan_count"]

        missing_count = (
            int(column["missing_count"])
            + empty_count
            + nan_count
        )

        missing_percentage = (
            round((missing_count / total_rows) * 100, 2)
            if total_rows > 0
            else 0.0
        )

        unique_count = extra["unique_non_missing_values"]

        effective_non_missing = (
            int(column["non_null_count"])
            - empty_count
            - nan_count
        )

        is_constant = (
            effective_non_missing > 0
            and unique_count <= 1
        )

        if is_constant:
            constant_columns.append(name)

        total_empty_strings += empty_count
        total_nan_values += nan_count
        total_missing_values += missing_count

        classification = next(
            (
                category
                for category, names in column_types.items()
                if name in names
            ),
            "categorical",
        )

        columns.append({
            **column,
            "missing_count": missing_count,
            "missing_percentage": missing_percentage,
            "empty_string_count": empty_count,
            "nan_count": nan_count,
            "unique_values": unique_count,
            "is_constant": is_constant,
            "classification": classification,
        })

    completeness = (
        round(
            ((total_cells - total_missing_values) / total_cells) * 100,
            2,
        )
        if total_cells > 0
        else 100.0
    )

    columns_with_outliers = sum(
        1
        for result in outliers.values()
        if result["outlier_count"] > 0
    )

    return {
        "overview": {
            "total_rows": total_rows,
            "total_columns": total_columns,
            "total_cells": total_cells,
            "duplicate_rows": int(overview["duplicate_rows"]),
            "total_missing_values": total_missing_values,
            "total_empty_strings": total_empty_strings,
            "total_nan_values": total_nan_values,
            "data_completeness_percentage": completeness,
            "constant_columns_count": len(constant_columns),
            "columns_with_outliers": columns_with_outliers,
        },
        "column_types": column_types,
        "columns": columns,
        "constant_columns": constant_columns,
        "outliers": outliers,
    }
