
from pathlib import Path
from uuid import uuid4
import math

from app.schemas.cleaning import CleaningRequest
from app.services.dataset_store import (
    DATASETS_DIR,
    _write_metadata,
    get_dataset_metadata,
    get_dataset_path,
)
from app.services.duckdb_manager import get_duckdb_connection
from app.analytics.duckdb_column_detector import (
    classify_parquet_columns,
    quote_identifier,
)


def _sql_string(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _sql_literal(value) -> str:
    if value is None:
        return "NULL"

    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"

    if isinstance(value, int):
        return str(value)

    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("Cleaning values must be finite.")
        return repr(value)

    if isinstance(value, str):
        return _sql_string(value)

    raise ValueError("Unsupported cleaning value.")


def _missing_condition(column: str) -> str:
    quoted = quote_identifier(column)
    numeric = f"TRY_CAST({quoted} AS DOUBLE)"

    return (
        f"({quoted} IS NULL "
        f"OR TRIM(CAST({quoted} AS VARCHAR)) = '' "
        f"OR COALESCE(isnan({numeric}), FALSE))"
    )


def _count(connection, query: str) -> int:
    return int(connection.execute(query).fetchone()[0] or 0)


def _get_schema(connection, parquet_path: Path) -> list[dict]:
    rows = connection.execute(
        "DESCRIBE SELECT * FROM read_parquet(?)",
        [str(parquet_path)],
    ).fetchall()

    if not rows:
        raise ValueError("Dataset does not contain any columns.")

    return [
        {"name": row[0], "data_type": row[1]}
        for row in rows
    ]


def _validate_request(connection, parquet_path, request):
    schema = _get_schema(connection, parquet_path)

    actual_columns = {
        item["name"]: item["data_type"]
        for item in schema
    }

    column_types = classify_parquet_columns(parquet_path)

    for rule in request.missing_values:
        if rule.column not in actual_columns:
            raise ValueError(
                f"Column '{rule.column}' does not exist in the dataset."
            )

        if (
            rule.strategy in {"mean", "median"}
            and rule.column not in column_types["numerical"]
        ):
            raise ValueError(
                f"{rule.strategy} requires a numerical column: "
                f"'{rule.column}'."
            )

    for rule in request.outlier_rules:
        if rule.column not in actual_columns:
            raise ValueError(
                f"Column '{rule.column}' does not exist in the dataset."
            )

        if rule.column not in column_types["numerical"]:
            raise ValueError(
                f"Outlier handling requires a numerical column: "
                f"'{rule.column}'."
            )

    return schema, column_types


def _get_fill_value(connection, stage, column, strategy):
    quoted = quote_identifier(column)
    missing = _missing_condition(column)

    if strategy == "mode":
        result = connection.execute(
            f"""
            SELECT {quoted}
            FROM {stage}
            WHERE NOT {missing}
            GROUP BY {quoted}
            ORDER BY COUNT(*) DESC,
                     CAST({quoted} AS VARCHAR) ASC
            LIMIT 1
            """
        ).fetchone()

        if result is None:
            raise ValueError(
                f"Cannot calculate mode for column '{column}'."
            )

        return result[0]

    if strategy == "mean":
        expression = f"AVG(TRY_CAST({quoted} AS DOUBLE))"
    elif strategy == "median":
        expression = f"MEDIAN(TRY_CAST({quoted} AS DOUBLE))"
    else:
        raise ValueError("Unsupported missing-value strategy.")

    result = connection.execute(
        f"""
        SELECT {expression}
        FROM {stage}
        WHERE NOT {missing}
        """
    ).fetchone()

    if result is None or result[0] is None:
        raise ValueError(
            f"Cannot calculate {strategy} for column '{column}'."
        )

    value = result[0]

    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(
            f"Calculated fill value for '{column}' is not finite."
        )

    return value


def _build_cleaning_plan(connection, parquet_path, request):
    """Create temporary DuckDB stages shared by preview and apply."""

    if not (
        request.remove_duplicates
        or request.remove_missing_rows
        or request.missing_values
        or request.outlier_rules
    ):
        raise ValueError("Select at least one cleaning operation.")

    schema, column_types = _validate_request(
        connection,
        parquet_path,
        request,
    )

    columns = [item["name"] for item in schema]
    data_types = {
        item["name"]: item["data_type"]
        for item in schema
    }

    connection.execute(
        """
        CREATE TEMP TABLE clean_stage_0 AS
        SELECT * FROM read_parquet(?)
        """,
        [str(parquet_path)],
    )

    current_stage = "clean_stage_0"
    stage_number = 0

    def create_stage(select_query):
        nonlocal current_stage, stage_number

        stage_number += 1
        next_stage = f"clean_stage_{stage_number}"

        connection.execute(
            f"CREATE TEMP TABLE {next_stage} AS {select_query}"
        )

        current_stage = next_stage

    original_rows = _count(
        connection,
        f"SELECT COUNT(*) FROM {current_stage}",
    )

    fill_results = []

    # 1. Fill configured missing values.
    if request.missing_values:
        fill_expressions = {}

        for rule in request.missing_values:
            column = rule.column
            quoted = quote_identifier(column)
            missing = _missing_condition(column)

            if rule.strategy == "constant":
                fill_value = rule.value

                literal = _sql_literal(fill_value)

                # Validate that the constant can be cast to
                # the original column type.
                try:
                    connection.execute(
                        f"SELECT CAST({literal} AS {data_types[column]})"
                    ).fetchone()
                except Exception as exc:
                    raise ValueError(
                        f"Fill value is incompatible with column "
                        f"'{column}'."
                    ) from exc

            else:
                fill_value = _get_fill_value(
                    connection,
                    current_stage,
                    column,
                    rule.strategy,
                )
                literal = _sql_literal(fill_value)

            affected_cells = _count(
                connection,
                f"""
                SELECT COUNT(*)
                FROM {current_stage}
                WHERE {missing}
                """,
            )

            fill_expressions[column] = (
                f"""
                CASE
                    WHEN {missing}
                    THEN CAST({literal} AS {data_types[column]})
                    ELSE {quoted}
                END AS {quoted}
                """
            )

            fill_results.append({
                "column": column,
                "strategy": rule.strategy,
                "fill_value": fill_value,
                "affected_cells": affected_cells,
            })

        projections = [
            fill_expressions.get(
                column,
                quote_identifier(column),
            )
            for column in columns
        ]

        create_stage(
            f"SELECT {', '.join(projections)} FROM {current_stage}"
        )

    # 2. Remove rows with remaining missing values.
    missing_rows_removed = 0

    if request.remove_missing_rows:
        conditions = [
            _missing_condition(column)
            for column in columns
        ]

        where_clause = " AND ".join(
            f"NOT {condition}"
            for condition in conditions
        )

        missing_rows_removed = _count(
            connection,
            f"""
            SELECT COUNT(*)
            FROM {current_stage}
            WHERE NOT ({where_clause})
            """,
        )

        create_stage(
            f"SELECT * FROM {current_stage} WHERE {where_clause}"
        )

    # 3. Handle outliers using the IQR method.
    outlier_results = []
    remove_conditions = []
    cap_expressions = {}

    for rule in request.outlier_rules:
        column = rule.column
        quoted = quote_identifier(column)
        numeric = f"TRY_CAST({quoted} AS DOUBLE)"

        summary = connection.execute(
            f"""
            SELECT
                COUNT({numeric}),
                QUANTILE_CONT({numeric}, 0.25),
                QUANTILE_CONT({numeric}, 0.75)
            FROM {current_stage}
            WHERE isfinite({numeric})
            """
        ).fetchone()

        valid_count = int(summary[0] or 0)
        q1 = summary[1]
        q3 = summary[2]

        lower_bound = None
        upper_bound = None
        outlier_count = 0

        if valid_count >= 4 and q1 is not None and q3 is not None:
            iqr = float(q3) - float(q1)

            lower_bound = float(q1) - rule.multiplier * iqr
            upper_bound = float(q3) + rule.multiplier * iqr

            if iqr != 0:
                outlier_count = _count(
                    connection,
                    f"""
                    SELECT COUNT(*)
                    FROM {current_stage}
                    WHERE {numeric} IS NOT NULL
                      AND isfinite({numeric})
                      AND (
                          {numeric} < {lower_bound}
                          OR {numeric} > {upper_bound}
                      )
                    """,
                )

        if lower_bound is not None and upper_bound is not None:
            if rule.action == "remove" and outlier_count:
                remove_conditions.append(
                    f"""
                    (
                        {numeric} IS NULL
                        OR NOT isfinite({numeric})
                        OR (
                            {numeric} >= {lower_bound}
                            AND {numeric} <= {upper_bound}
                        )
                    )
                    """
                )

            elif rule.action == "cap" and outlier_count:
                lower_literal = _sql_literal(lower_bound)
                upper_literal = _sql_literal(upper_bound)
                data_type = data_types[column]

                cap_expressions[column] = (
                    f"""
                    CASE
                        WHEN {numeric} < {lower_literal}
                            THEN CAST({lower_literal} AS {data_type})
                        WHEN {numeric} > {upper_literal}
                            THEN CAST({upper_literal} AS {data_type})
                        ELSE {quoted}
                    END AS {quoted}
                    """
                )

        outlier_results.append({
            "column": column,
            "action": rule.action,
            "method": rule.method,
            "multiplier": rule.multiplier,
            "outlier_count": outlier_count,
            "lower_bound": lower_bound,
            "upper_bound": upper_bound,
        })

    outlier_rows_removed = 0

    if remove_conditions:
        where_clause = " AND ".join(remove_conditions)

        outlier_rows_removed = _count(
            connection,
            f"""
            SELECT COUNT(*)
            FROM {current_stage}
            WHERE NOT ({where_clause})
            """,
        )

        create_stage(
            f"SELECT * FROM {current_stage} WHERE {where_clause}"
        )

    if cap_expressions:
        projections = [
            cap_expressions.get(
                column,
                quote_identifier(column),
            )
            for column in columns
        ]

        create_stage(
            f"SELECT {', '.join(projections)} FROM {current_stage}"
        )

    # 4. Remove duplicate rows.
    duplicates_removed = 0

    if request.remove_duplicates:
        before = _count(
            connection,
            f"SELECT COUNT(*) FROM {current_stage}",
        )

        after = _count(
            connection,
            f"""
            SELECT COUNT(*)
            FROM (
                SELECT DISTINCT *
                FROM {current_stage}
            ) AS distinct_rows
            """,
        )

        duplicates_removed = before - after

        create_stage(
            f"SELECT DISTINCT * FROM {current_stage}"
        )

    final_rows = _count(
        connection,
        f"SELECT COUNT(*) FROM {current_stage}",
    )

    return {
        "query": f"SELECT * FROM {current_stage}",
        "original_rows": original_rows,
        "final_rows": final_rows,
        "rows_removed": original_rows - final_rows,
        "missing_rows_removed": missing_rows_removed,
        "outlier_rows_removed": outlier_rows_removed,
        "duplicates_removed": duplicates_removed,
        "fill_results": fill_results,
        "outlier_results": outlier_results,
        "column_count": len(columns),
        "columns": columns,
        "column_types": column_types,
    }



def _build_preview(plan):
    changed_cells = sum(
        item["affected_cells"]
        for item in plan["fill_results"]
    )

    changed_cells += sum(
        item["outlier_count"]
        for item in plan["outlier_results"]
        if item["action"] == "cap"
    )

    return {
        "before": {
            "total_rows": plan["original_rows"],
            "total_columns": plan["column_count"],
        },
        "after": {
            "total_rows": plan["final_rows"],
            "total_columns": plan["column_count"],
        },
        "summary": {
            "original_rows": plan["original_rows"],
            "remaining_rows": plan["final_rows"],
            "rows_removed": plan["rows_removed"],
            "cells_modified": changed_cells,
        },
        "available_columns": plan["columns"],
        "numerical_columns": plan["column_types"]["numerical"],
        "rows_removed": plan["rows_removed"],
        "missing_rows_removed": plan["missing_rows_removed"],
        "outlier_rows_removed": plan["outlier_rows_removed"],
        "duplicate_rows_removed": plan["duplicates_removed"],
        "cells_modified": changed_cells,
        "missing_value_operations": plan["fill_results"],
        "outlier_operations": plan["outlier_results"],
    }



def preview_parquet_cleaning(
    parquet_path: str | Path,
    request: CleaningRequest,
) -> dict:
    """Preview cleaning without publishing or modifying files."""

    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        raise FileNotFoundError(
            "Dataset Parquet file was not found."
        )

    connection = get_duckdb_connection()

    try:
        plan = _build_cleaning_plan(
            connection,
            parquet_path,
            request,
        )

        return _build_preview(plan)

    finally:
        connection.close()


def apply_parquet_cleaning(
    dataset_id: str,
    request: CleaningRequest,
) -> dict:
    """Create and publish a new cleaned dataset."""

    source_path = get_dataset_path(dataset_id)

    if source_path is None or not source_path.exists():
        raise FileNotFoundError("Source dataset was not found.")

    source_metadata = get_dataset_metadata(dataset_id)

    if source_metadata is None:
        raise FileNotFoundError(
            "Source dataset metadata was not found."
        )

    new_dataset_id = str(uuid4())
    temp_path = DATASETS_DIR / f"{new_dataset_id}.tmp.parquet"
    final_path = get_dataset_path(new_dataset_id)
    metadata_path = DATASETS_DIR / f"{new_dataset_id}.json"

    connection = get_duckdb_connection()

    try:
        plan = _build_cleaning_plan(
            connection,
            source_path,
            request,
        )

        connection.execute(
            f"""
            COPY ({plan["query"]})
            TO {_sql_string(str(temp_path))}
            (FORMAT PARQUET, COMPRESSION ZSTD)
            """
        )

        if not temp_path.exists():
            raise RuntimeError(
                "Cleaning output file was not created."
            )

        output_schema = connection.execute(
            "DESCRIBE SELECT * FROM read_parquet(?)",
            [str(temp_path)],
        ).fetchall()

        output_columns = [row[0] for row in output_schema]

        actual_rows = _count(
            connection,
            "SELECT COUNT(*) FROM read_parquet("
            + _sql_string(str(temp_path))
            + ")",
        )

        if actual_rows != plan["final_rows"]:
            raise RuntimeError(
                "Cleaned dataset row count does not match preview."
            )

        original_filename = source_metadata.get(
            "filename",
            "dataset",
        )

        original_path = Path(original_filename)

        filename = (
            f"{original_path.stem}_cleaned"
            f"{original_path.suffix or '.parquet'}"
        )

        _write_metadata(
            new_dataset_id,
            filename,
            actual_rows,
            output_columns,
        )

        return {
            "success": True,
            "dataset_id": new_dataset_id,
            "filename": filename,
            "cleaning_summary": _build_preview(plan),
        }

    except Exception:
        for path in (temp_path, final_path, metadata_path):
            if path is not None and path.exists():
                path.unlink()

        raise

    finally:
        connection.close()
