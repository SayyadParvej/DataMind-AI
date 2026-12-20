
from math import isfinite
from pathlib import Path

import duckdb

from app.services.duckdb_manager import get_duckdb_connection

from app.analytics.duckdb_column_detector import (
    classify_parquet_columns,
    quote_identifier,
)

from app.services.chat_understanding import understand_question


class ChatAnalyticsError(Exception):
    """Raised when a dataset question cannot be analyzed."""


MAX_CORRELATION_COLUMNS = 20
MAX_RANKING_LIMIT = 20


def _get_dataset_schema(connection, parquet_path: Path) -> list:
    schema = connection.execute(
        "DESCRIBE SELECT * FROM read_parquet(?)",
        [str(parquet_path)],
    ).fetchall()

    columns = [row[0] for row in schema]

    if not columns:
        raise ChatAnalyticsError(
            "The dataset does not contain any columns."
        )

    return columns


def _validate_metric_column(
    metric_column: str,
    columns: list,
    column_types: dict,
) -> None:
    numerical_columns = set(
        column_types.get("numerical", [])
    )

    if (
        not metric_column
        or metric_column not in columns
        or metric_column not in numerical_columns
    ):
        raise ChatAnalyticsError(
            "The selected metric must be a valid numerical column."
        )


def _validate_group_column(
    group_column: str,
    columns: list,
    column_types: dict,
) -> None:
    categorical_columns = set(
        column_types.get("categorical", [])
    )

    identifier_columns = set(
        column_types.get("identifier", [])
    )

    high_cardinality_columns = set(
        column_types.get("high_cardinality", [])
    )

    if (
        not group_column
        or group_column not in columns
        or group_column not in categorical_columns
        or group_column in identifier_columns
        or group_column in high_cardinality_columns
    ):
        raise ChatAnalyticsError(
            "Please select a valid categorical column. "
            "Identifier and high-cardinality columns cannot "
            "be used for grouping."
        )


def _validate_ranking_limit(top_n: int) -> None:
    if (
        type(top_n) is not int
        or top_n < 1
        or top_n > MAX_RANKING_LIMIT
    ):
        raise ChatAnalyticsError(
            f"Ranking limit must be between 1 and "
            f"{MAX_RANKING_LIMIT}."
        )


def _missing_condition(column: str) -> str:
    quoted = quote_identifier(column)
    numeric_value = f"TRY_CAST({quoted} AS DOUBLE)"

    return (
        f"({quoted} IS NULL OR "
        f"({numeric_value} IS NOT NULL "
        f"AND isnan({numeric_value})))"
    )


def _count_missing_values(
    connection,
    parquet_path: Path,
    columns: list,
) -> dict:
    expressions = [
        (
            f"COUNT(*) FILTER "
            f"(WHERE {_missing_condition(column)})"
        )
        for column in columns
    ]

    query = (
        "SELECT "
        + ", ".join(expressions)
        + " FROM read_parquet(?)"
    )

    values = connection.execute(
        query,
        [str(parquet_path)],
    ).fetchone()

    return {
        column: int(value)
        for column, value in zip(columns, values)
        if value > 0
    }


def _count_duplicate_rows(
    connection,
    parquet_path: Path,
) -> int:
    query = """
        WITH source AS MATERIALIZED (
            SELECT * FROM read_parquet(?)
        ),
        distinct_rows AS (
            SELECT DISTINCT * FROM source
        )
        SELECT
            (SELECT COUNT(*) FROM source)
            -
            (SELECT COUNT(*) FROM distinct_rows)
    """

    value = connection.execute(
        query,
        [str(parquet_path)],
    ).fetchone()[0]

    return int(value)


def _get_grouped_metrics(
    connection,
    parquet_path: Path,
    metric_column: str,
    group_column: str,
    top_n: int,
    ascending: bool = False,
    aggregation: str = "sum",
) -> list:
    if aggregation not in {"sum", "mean"}:
        raise ChatAnalyticsError(
            "Unsupported grouped calculation."
        )

    _validate_ranking_limit(top_n)

    metric = quote_identifier(metric_column)
    group = quote_identifier(group_column)

    sql_aggregation = (
        "AVG" if aggregation == "mean" else "SUM"
    )

    direction = "ASC" if ascending else "DESC"

    query = f"""
        SELECT
            CAST({group} AS VARCHAR) AS category,
            {sql_aggregation}(
                TRY_CAST({metric} AS DOUBLE)
            ) AS value
        FROM read_parquet(?)
        WHERE
            {group} IS NOT NULL
            AND TRY_CAST({metric} AS DOUBLE) IS NOT NULL
            AND NOT isnan(
                TRY_CAST({metric} AS DOUBLE)
            )
        GROUP BY {group}
        ORDER BY value {direction} NULLS LAST
        LIMIT ?
    """

    rows = connection.execute(
        query,
        [str(parquet_path), top_n],
    ).fetchall()

    return [
        {
            "category": str(category),
            "value": float(value),
        }
        for category, value in rows
        if value is not None and isfinite(float(value))
    ]


def _get_date_column(column_types: dict):
    datetime_columns = column_types.get("datetime", [])

    if not datetime_columns:
        return None

    return datetime_columns[0]


def _get_numeric_correlation(
    connection,
    parquet_path: Path,
    numerical_columns: list,
):
    if len(numerical_columns) < 2:
        raise ChatAnalyticsError(
            "At least two numerical columns are required for correlation."
        )

    numerical_columns = numerical_columns[
        :MAX_CORRELATION_COLUMNS
    ]

    expressions = []

    for first_column_index, first_column in enumerate(
        numerical_columns
    ):
        for second_column in numerical_columns[
            first_column_index + 1:
        ]:
            first = quote_identifier(first_column)
            second = quote_identifier(second_column)

            expressions.append(
                f"corr("
                f"TRY_CAST({first} AS DOUBLE), "
                f"TRY_CAST({second} AS DOUBLE)"
                f") AS correlation_{len(expressions)}"
            )

    query = (
        "SELECT "
        + ", ".join(expressions)
        + " FROM read_parquet(?)"
    )

    values = connection.execute(
        query,
        [str(parquet_path)],
    ).fetchone()

    matrix = {
        column: {
            other: 1.0 if column == other else 0.0
            for other in numerical_columns
        }
        for column in numerical_columns
    }

    index = 0

    for first_column_index, first_column in enumerate(
        numerical_columns
    ):
        for second_column in numerical_columns[
            first_column_index + 1:
        ]:
            value = values[index]

            if value is None:
                correlation = 0.0
            else:
                correlation = float(value)

                if not isfinite(correlation):
                    correlation = 0.0

            matrix[first_column][second_column] = correlation
            matrix[second_column][first_column] = correlation

            index += 1

    return matrix, numerical_columns


def calculate_chat_answer(
    question: str,
    parquet_path: str | Path,
    column_types: dict | None = None,
) -> dict:
    """Calculate dataset questions directly using DuckDB."""

    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        raise ChatAnalyticsError(
            "Dataset Parquet file was not found."
        )

    connection = None

    try:
        connection = get_duckdb_connection()

        columns = _get_dataset_schema(
            connection,
            parquet_path,
        )

        row_count = int(
            connection.execute(
                "SELECT COUNT(*) FROM read_parquet(?)",
                [str(parquet_path)],
            ).fetchone()[0]
        )

        if row_count == 0:
            raise ChatAnalyticsError(
                "The dataset is empty."
            )

        # Use cached classifications when supplied.
        # Fall back to classification for direct callers.
        if column_types is None:
            column_types = classify_parquet_columns(
                parquet_path
            )

        if not isinstance(column_types, dict):
            raise ChatAnalyticsError(
                "Column classification did not return valid metadata."
            )

        intent = understand_question(
            question,
            columns,
            column_types,
            row_count,
        )

        operation = intent["intent"]
        metric_column = intent["metric_column"]
        group_column = intent["group_column"]
        top_n = intent["top_n"]
        time_granularity = intent["time_granularity"]
        aggregation = intent["aggregation"]

        result = {
            "question": question,
            "intent": operation,
            "metric_column": metric_column,
            "group_column": group_column,
            "answer": "",
            "data": {},
        }

        # Dataset summary.
        if operation == "summary":

            missing_by_column = _count_missing_values(
                connection,
                parquet_path,
                columns,
            )

            total_missing = sum(
                missing_by_column.values()
            )

            duplicate_count = _count_duplicate_rows(
                connection,
                parquet_path,
            )

            result["answer"] = (
                f"The dataset contains {row_count} rows "
                f"and {len(columns)} columns."
            )

            result["data"] = {
                "row_count": row_count,
                "column_count": len(columns),
                "columns": columns,
                "missing_values": total_missing,
                "duplicate_rows": duplicate_count,
            }

        # Row count.
        elif operation == "row_count":

            result["answer"] = (
                f"The dataset contains {row_count} rows."
            )

            result["data"] = {
                "row_count": row_count,
            }

        # Missing values.
        elif operation == "missing_values":

            missing_by_column = _count_missing_values(
                connection,
                parquet_path,
                columns,
            )

            total_missing = sum(
                missing_by_column.values()
            )

            result["answer"] = (
                f"The dataset contains {total_missing} missing values."
            )

            result["data"] = {
                "total_missing_values": total_missing,
                "columns": missing_by_column,
            }

        # Duplicate rows.
        elif operation == "duplicates":

            duplicate_count = _count_duplicate_rows(
                connection,
                parquet_path,
            )

            result["answer"] = (
                f"The dataset contains {duplicate_count} duplicate rows."
            )

            result["data"] = {
                "duplicate_rows": duplicate_count,
            }

        # Numerical calculations.
        elif operation in {
            "sum",
            "average",
            "median",
            "maximum",
            "minimum",
        }:

            _validate_metric_column(
                metric_column,
                columns,
                column_types,
            )

            metric = quote_identifier(metric_column)

            functions = {
                "sum": "SUM",
                "average": "AVG",
                "median": "MEDIAN",
                "maximum": "MAX",
                "minimum": "MIN",
            }

            query = f"""
    SELECT
        {functions[operation]}(
            TRY_CAST({metric} AS DOUBLE)
        ) FILTER (
            WHERE
                TRY_CAST({metric} AS DOUBLE) IS NOT NULL
                AND NOT isnan(
                    TRY_CAST({metric} AS DOUBLE)
                )
        ),
        COUNT(
            TRY_CAST({metric} AS DOUBLE)
        ) FILTER (
            WHERE
                TRY_CAST({metric} AS DOUBLE) IS NOT NULL
                AND NOT isnan(
                    TRY_CAST({metric} AS DOUBLE)
                )
        )
    FROM read_parquet(?)
"""

            value, valid_records = connection.execute(
                query,
                [str(parquet_path)],
            ).fetchone()

            if (
                value is None
                or valid_records == 0
                or not isfinite(float(value))
            ):
                raise ChatAnalyticsError(
                    f"Column '{metric_column}' has no valid "
                    f"numerical values."
                )

            calculated_value = float(value)

            labels = {
                "sum": "Total",
                "average": "Average",
                "median": "Median",
                "maximum": "Maximum",
                "minimum": "Minimum",
            }

            result["answer"] = (
                f"{labels[operation]} {metric_column}: "
                f"{calculated_value:,.2f}"
            )

            result["data"] = {
                "column": metric_column,
                "operation": operation,
                "value": calculated_value,
                "valid_records": int(valid_records),
            }

        # Top and bottom rankings.
        elif operation in {"top_n", "bottom_n"}:

            _validate_metric_column(
                metric_column,
                columns,
                column_types,
            )

            _validate_group_column(
                group_column,
                columns,
                column_types,
            )

            grouped = _get_grouped_metrics(
                connection,
                parquet_path,
                metric_column,
                group_column,
                top_n,
                ascending=(operation == "bottom_n"),
            )

            if not grouped:
                raise ChatAnalyticsError(
                    "No valid grouped data was found."
                )

            best = grouped[0]

            result["answer"] = (
                f"{best['category']} has the "
                f"{'lowest' if operation == 'bottom_n' else 'highest'} "
                f"total {metric_column}: {best['value']:,.2f}."
            )

            result["data"] = {
                "rankings": grouped,
                "group_column": group_column,
                "metric_column": metric_column,
                "aggregation": "sum",
            }

        # Grouped totals and averages.
        elif operation == "group_by":

            _validate_metric_column(
                metric_column,
                columns,
                column_types,
            )

            _validate_group_column(
                group_column,
                columns,
                column_types,
            )

            grouped = _get_grouped_metrics(
                connection,
                parquet_path,
                metric_column,
                group_column,
                top_n,
                aggregation=aggregation,
            )

            if not grouped:
                raise ChatAnalyticsError(
                    "No valid grouped data was found."
                )

            aggregation_label = (
                "average" if aggregation == "mean" else "total"
            )

            result["answer"] = (
                f"Calculated {aggregation_label} {metric_column} "
                f"across {group_column} categories."
            )

            result["data"] = {
                "comparison": grouped,
                "group_column": group_column,
                "metric_column": metric_column,
                "aggregation": aggregation,
            }

        # Date trends.
        elif operation == "trend":

            _validate_metric_column(
                metric_column,
                columns,
                column_types,
            )

            date_column = _get_date_column(
                column_types
            )

            if (
                date_column is None
                or date_column not in columns
            ):
                raise ChatAnalyticsError(
                    "I could not identify a usable date column."
                )

            date = quote_identifier(date_column)
            metric = quote_identifier(metric_column)

            period_formats = {
                "daily": (
                    "CAST(TRY_CAST({date} AS TIMESTAMP) AS DATE)"
                ),
                "monthly": (
                    "DATE_TRUNC('month', "
                    "TRY_CAST({date} AS TIMESTAMP))"
                ),
                "yearly": (
                    "DATE_TRUNC('year', "
                    "TRY_CAST({date} AS TIMESTAMP))"
                ),
            }

            granularity = (
                time_granularity
                if time_granularity in period_formats
                else "daily"
            )

            period_expression = period_formats[
                granularity
            ].format(date=date)

            query = f"""
                SELECT
                    CAST({period_expression} AS VARCHAR) AS period,
                    SUM(TRY_CAST({metric} AS DOUBLE)) AS value
                FROM read_parquet(?)
                WHERE
                    TRY_CAST({date} AS TIMESTAMP) IS NOT NULL
                    AND TRY_CAST({metric} AS DOUBLE) IS NOT NULL
                    AND NOT isnan(
                        TRY_CAST({metric} AS DOUBLE)
                    )
                GROUP BY 1
                ORDER BY 1
            """

            rows = connection.execute(
                query,
                [str(parquet_path)],
            ).fetchall()

            trend_data = [
                {
                    "date": str(period),
                    "value": float(value),
                }
                for period, value in rows
                if value is not None and isfinite(float(value))
            ]

            if not trend_data:
                raise ChatAnalyticsError(
                    "There is insufficient valid date and numerical data."
                )

            result["answer"] = (
                f"Generated a {granularity} {metric_column} trend "
                f"across {len(trend_data)} time groups."
            )

            result["data"] = {
                "date_column": date_column,
                "metric_column": metric_column,
                "time_granularity": granularity,
                "trend": trend_data,
            }

        # Pearson correlation.
        elif operation == "correlation":

            numerical_columns = column_types.get(
                "numerical",
                [],
            )

            numerical_columns = [
                column
                for column in numerical_columns
                if column in columns
                and column not in column_types.get("identifier", [])
            ]

            matrix, numerical_columns = _get_numeric_correlation(
                connection,
                parquet_path,
                numerical_columns,
            )

            result["answer"] = (
                "Calculated Pearson correlations between numerical columns. "
                "Correlation does not establish causation."
            )

            result["data"] = {
                "correlation_matrix": matrix,
                "columns": numerical_columns,
                "interpretation_note": (
                    "Correlation measures statistical association, "
                    "not causation."
                ),
            }

        else:
            raise ChatAnalyticsError(
                "I couldn't understand that question yet. "
                "Try asking about total sales, average profit, "
                "most profitable products, regional comparisons, trends, "
                "missing values, or dataset summary."
            )

        return result

    except ChatAnalyticsError:
        raise

    except Exception as exc:
        raise ChatAnalyticsError(
            f"Unable to analyze the question: {str(exc)}"
        ) from exc

    finally:
        if connection is not None:
            connection.close()
