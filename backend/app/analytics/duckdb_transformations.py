
from pathlib import Path
from uuid import uuid4
import math

from app.schemas.transformation import TransformationRequest
from app.services.dataset_store import (
    DATASETS_DIR,
    _write_metadata,
    get_dataset_metadata,
    get_dataset_path,
)
from app.services.duckdb_manager import get_duckdb_connection
from app.analytics.duckdb_column_detector import quote_identifier


# ---------------------------------------------------------
# SQL SAFETY HELPERS
# ---------------------------------------------------------

TARGET_TYPES = {
    "integer": "INTEGER",
    "bigint": "BIGINT",
    "double": "DOUBLE",
    "varchar": "VARCHAR",
    "boolean": "BOOLEAN",
    "date": "DATE",
    "timestamp": "TIMESTAMP",
}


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
            raise ValueError("Transformation values must be finite.")
        return repr(value)

    if isinstance(value, str):
        return _sql_string(value)

    raise ValueError("Unsupported transformation value.")


def _count(connection, query: str) -> int:
    return int(connection.execute(query).fetchone()[0] or 0)


def _describe(connection, query: str) -> list[dict]:
    rows = connection.execute(
        f"DESCRIBE {query}"
    ).fetchall()

    return [
        {
            "name": row[0],
            "data_type": row[1],
        }
        for row in rows
    ]


def _get_columns(connection, stage: str) -> list[dict]:
    return _describe(
        connection,
        f"SELECT * FROM {stage}",
    )


# ---------------------------------------------------------
# TRANSFORMATION EXPRESSIONS
# ---------------------------------------------------------


def _type_value_expression(rule) -> str:
    column = quote_identifier(rule.column)
    target = TARGET_TYPES[rule.target_type]

    if rule.target_type in {"date", "timestamp"} and rule.date_format:
        parsed = (
            f"TRY_STRPTIME("
            f"CAST({column} AS VARCHAR), "
            f"{_sql_string(rule.date_format)}"
            f")"
        )

        return f"TRY_CAST({parsed} AS {target})"

    return f"TRY_CAST({column} AS {target})"


def _type_expression(rule) -> str:
    column = quote_identifier(rule.column)

    return (
        f"{_type_value_expression(rule)} "
        f"AS {column}"
    )



def _text_expression(rule) -> str:
    column = quote_identifier(rule.column)

    expression = f"CAST({column} AS VARCHAR)"

    for operation in rule.operations:
        if operation == "trim":
            expression = f"TRIM({expression})"

        elif operation == "lowercase":
            expression = f"LOWER({expression})"

        elif operation == "uppercase":
            expression = f"UPPER({expression})"

        elif operation == "collapse_whitespace":
            expression = (
                f"REGEXP_REPLACE("
                f"TRIM({expression}), "
                f"'[[:space:]]+', "
                f"' ', "
                f"'g'"
                f")"
            )

        elif operation == "remove_extra_spaces":
            expression = (
                f"REGEXP_REPLACE("
                f"{expression}, "
                f"'[[:space:]]+', "
                f"'', "
                f"'g'"
                f")"
            )

        elif operation == "null_if_empty":
            expression = (
                f"NULLIF(TRIM({expression}), '')"
            )

    return f"{expression} AS {column}"


def _date_expression(rule) -> str:
    source = quote_identifier(rule.source_column)
    target = quote_identifier(rule.new_column)

    date_value = f"TRY_CAST({source} AS TIMESTAMP)"

    if rule.part == "year":
        expression = f"EXTRACT(YEAR FROM {date_value})"

    elif rule.part == "quarter":
        expression = f"EXTRACT(QUARTER FROM {date_value})"

    elif rule.part == "month":
        expression = f"EXTRACT(MONTH FROM {date_value})"

    elif rule.part == "month_name":
        expression = f"STRFTIME({date_value}, '%B')"

    elif rule.part == "day":
        expression = f"EXTRACT(DAY FROM {date_value})"

    elif rule.part == "day_name":
        expression = f"STRFTIME({date_value}, '%A')"

    else:
        raise ValueError("Unsupported date extraction.")

    return f"{expression} AS {target}"


def _derived_expression(rule) -> str:
    target = quote_identifier(rule.new_column)

    if rule.operation in {
        "add",
        "subtract",
        "multiply",
        "divide",
    }:
        left = quote_identifier(rule.columns[0])
        right = quote_identifier(rule.columns[1])

        left_value = f"TRY_CAST({left} AS DOUBLE)"
        right_value = f"TRY_CAST({right} AS DOUBLE)"

        if rule.operation == "add":
            expression = f"({left_value} + {right_value})"

        elif rule.operation == "subtract":
            expression = f"({left_value} - {right_value})"

        elif rule.operation == "multiply":
            expression = f"({left_value} * {right_value})"

        else:
            expression = (
                f"({left_value} / NULLIF({right_value}, 0))"
            )

        return f"{expression} AS {target}"

    if rule.operation == "concat":
        columns = [
            f"COALESCE(CAST({quote_identifier(column)} AS VARCHAR), '')"
            for column in rule.columns
        ]

        expression = (
            f"CONCAT_WS("
            f"{_sql_string(rule.separator)}, "
            f"{', '.join(columns)}"
            f")"
        )

        return f"{expression} AS {target}"

    if rule.operation == "constant":
        return (
            f"{_sql_literal(rule.value)} "
            f"AS {target}"
        )

    raise ValueError("Unsupported derived-column operation.")


# ---------------------------------------------------------
# VALIDATION
# ---------------------------------------------------------


def _validate_request(connection, parquet_path, request):
    schema = _describe(
        connection,
        f"SELECT * FROM read_parquet({_sql_string(str(parquet_path))})",
    )

    original_columns = [item["name"] for item in schema]

    original_types = {
        item["name"]: item["data_type"]
        for item in schema
    }

    if not (
        request.type_conversions
        or request.text_transformations
        or request.date_extractions
        or request.rename_columns
        or request.drop_columns
        or request.column_order
        or request.derived_columns
    ):
        raise ValueError(
            "Select at least one transformation operation."
        )

    def require_column(column):
        if column not in original_columns:
            raise ValueError(
                f"Column '{column}' does not exist in the dataset."
            )

    for rule in request.type_conversions:
        require_column(rule.column)

        if rule.date_format and rule.target_type not in {
            "date",
            "timestamp",
        }:
            raise ValueError(
                "Date format is only supported for date and timestamp conversions."
            )

    for rule in request.text_transformations:
        require_column(rule.column)

    for rule in request.date_extractions:
        require_column(rule.source_column)

    for rule in request.rename_columns:
        require_column(rule.old_name)

    for rule in request.derived_columns:
        for column in rule.columns:
            require_column(column)

    for rules, name in [
        (request.type_conversions, "type conversion"),
        (request.text_transformations, "text transformation"),
    ]:
        names = [rule.column for rule in rules]

        if len(names) != len(set(names)):
            raise ValueError(
                f"A column can have only one {name} rule."
            )

    rename_map = {
        rule.old_name: rule.new_name
        for rule in request.rename_columns
    }

    rename_targets = list(rename_map.values())

    if len(rename_targets) != len(set(rename_targets)):
        raise ValueError(
            "Rename operations cannot produce duplicate column names."
        )

    final_columns = [
        rename_map.get(column, column)
        for column in original_columns
    ]

    if len(final_columns) != len(set(final_columns)):
        raise ValueError(
            "Column renaming creates conflicting column names."
        )

    for rule in request.date_extractions:
        if rule.new_column in final_columns:
            raise ValueError(
                f"Date extraction column '{rule.new_column}' already exists."
            )

        final_columns.append(rule.new_column)

    for rule in request.derived_columns:
        if rule.new_column in final_columns:
            raise ValueError(
                f"Derived column '{rule.new_column}' already exists."
            )

        final_columns.append(rule.new_column)

    if len(request.drop_columns) != len(set(request.drop_columns)):
        raise ValueError("Duplicate columns in drop_columns.")

    for column in request.drop_columns:
        if column not in final_columns:
            raise ValueError(
                f"Column '{column}' does not exist at the dropping stage."
            )

    final_columns = [
        column
        for column in final_columns
        if column not in request.drop_columns
    ]

    if not final_columns:
        raise ValueError(
            "At least one column must remain in the dataset."
        )

    if request.column_order:
        if (
            len(request.column_order) != len(final_columns)
            or set(request.column_order) != set(final_columns)
        ):
            raise ValueError(
                "Column order must contain every final column exactly once."
            )

    return {
        "original_columns": original_columns,
        "original_types": original_types,
        "final_columns": final_columns,
        "rename_map": rename_map,
    }


# ---------------------------------------------------------
# TRANSFORMATION PLAN
# ---------------------------------------------------------

def _build_transformation_plan(
    connection,
    parquet_path: Path,
    request: TransformationRequest,
):
    validation = _validate_request(
        connection,
        parquet_path,
        request,
    )

    connection.execute(
        """
        CREATE TEMP TABLE transform_stage_0 AS
        SELECT * FROM read_parquet(?)
        """,
        [str(parquet_path)],
    )

    current_stage = "transform_stage_0"
    stage_number = 0

    def create_stage(select_query):
        nonlocal current_stage, stage_number

        stage_number += 1
        next_stage = f"transform_stage_{stage_number}"

        connection.execute(
            f"CREATE TEMP TABLE {next_stage} AS {select_query}"
        )

        current_stage = next_stage

    original_rows = _count(
        connection,
        f"SELECT COUNT(*) FROM {current_stage}",
    )

    conversion_results = []
    text_results = []
    date_results = []
    derived_results = []

    # 1. Data type conversions.
    for rule in request.type_conversions:
        column = quote_identifier(rule.column)
        expression = _type_expression(rule)


        converted_expression = _type_value_expression(rule)

        failed_count = _count(
            connection,
            f"""
            SELECT COUNT(*)
            FROM {current_stage}
            WHERE {column} IS NOT NULL
              AND TRIM(CAST({column} AS VARCHAR)) <> ''
              AND ({converted_expression}) IS NULL
            """,
        )

        projections = [
            expression if name == rule.column
            else quote_identifier(name)
            for name in validation["original_columns"]
        ]

        create_stage(
            f"SELECT {', '.join(projections)} FROM {current_stage}"
        )

        conversion_results.append({
            "column": rule.column,
            "target_type": rule.target_type,
            "failed_conversions": failed_count,
            "date_format": rule.date_format,
        })

    # 2. Text transformations.
    for rule in request.text_transformations:
        expression = _text_expression(rule)

        projections = [
            expression if name == rule.column
            else quote_identifier(name)
            for name in validation["original_columns"]
        ]

        create_stage(
            f"SELECT {', '.join(projections)} FROM {current_stage}"
        )

        text_results.append({
            "column": rule.column,
            "operations": rule.operations,
        })

    # 3. Date extraction.
    for rule in request.date_extractions:
        expression = _date_expression(rule)

        create_stage(
            f"""
            SELECT *,
                   {expression}
            FROM {current_stage}
            """
        )

        date_results.append({
            "source_column": rule.source_column,
            "new_column": rule.new_column,
            "part": rule.part,
        })

    # 4. Derived columns.
    for rule in request.derived_columns:
        expression = _derived_expression(rule)

        create_stage(
            f"""
            SELECT *,
                   {expression}
            FROM {current_stage}
            """
        )

        derived_results.append({
            "new_column": rule.new_column,
            "operation": rule.operation,
            "source_columns": rule.columns,
        })

    # 5. Rename columns.
    if request.rename_columns:
        rename_map = validation["rename_map"]

        projections = [
            (
                f"{quote_identifier(column)} "
                f"AS {quote_identifier(rename_map[column])}"
            )
            if column in rename_map
            else quote_identifier(column)
            for column in validation["original_columns"]
        ]

        for rule in request.date_extractions:
            projections.append(
                quote_identifier(rule.new_column)
            )

        for rule in request.derived_columns:
            projections.append(
                quote_identifier(rule.new_column)
            )

        create_stage(
            f"SELECT {', '.join(projections)} FROM {current_stage}"
        )

    # 6. Drop columns.
    if request.drop_columns:
        current_columns = [
            item["name"]
            for item in _get_columns(connection, current_stage)
        ]

        remaining_columns = [
            column
            for column in current_columns
            if column not in request.drop_columns
        ]

        if not remaining_columns:
            raise ValueError(
                "At least one column must remain in the dataset."
            )

        projections = [
            quote_identifier(column)
            for column in remaining_columns
        ]

        create_stage(
            f"SELECT {', '.join(projections)} FROM {current_stage}"
        )

    # 7. Reorder columns.
    if request.column_order:
        projections = [
            quote_identifier(column)
            for column in request.column_order
        ]

        create_stage(
            f"SELECT {', '.join(projections)} FROM {current_stage}"
        )

    final_schema = _get_columns(
        connection,
        current_stage,
    )

    final_rows = _count(
        connection,
        f"SELECT COUNT(*) FROM {current_stage}",
    )

    return {
        "query": f"SELECT * FROM {current_stage}",
        "original_rows": original_rows,
        "final_rows": final_rows,
        "original_columns": len(validation["original_columns"]),
        "final_columns": len(final_schema),
        "final_schema": final_schema,
        "conversion_results": conversion_results,
        "text_results": text_results,
        "date_results": date_results,
        "derived_results": derived_results,
    }


# ---------------------------------------------------------
# PREVIEW RESPONSE
# ---------------------------------------------------------

def _build_preview(plan):
    failed_conversions = sum(
        item["failed_conversions"]
        for item in plan["conversion_results"]
    )

    return {
        "before": {
            "total_rows": plan["original_rows"],
            "total_columns": plan["original_columns"],
        },
        "after": {
            "total_rows": plan["final_rows"],
            "total_columns": plan["final_columns"],
        },
        "summary": {
            "original_rows": plan["original_rows"],
            "remaining_rows": plan["final_rows"],
            "rows_changed": 0,
            "columns_before": plan["original_columns"],
            "columns_after": plan["final_columns"],
            "failed_conversions": failed_conversions,
        },
        "conversion_operations": plan["conversion_results"],
        "text_operations": plan["text_results"],
        "date_operations": plan["date_results"],
        "derived_column_operations": plan["derived_results"],
        "final_columns": plan["final_schema"],
        "final_schema": plan["final_schema"],
    }


# ---------------------------------------------------------
# PUBLIC PREVIEW FUNCTION
# ---------------------------------------------------------

def preview_parquet_transformations(
    parquet_path: str | Path,
    request: TransformationRequest,
) -> dict:
    """Preview transformations without publishing or modifying files."""

    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        raise FileNotFoundError(
            "Dataset Parquet file was not found."
        )

    connection = get_duckdb_connection()

    try:
        plan = _build_transformation_plan(
            connection,
            parquet_path,
            request,
        )

        return _build_preview(plan)

    finally:
        connection.close()


# ---------------------------------------------------------
# PUBLIC APPLY FUNCTION
# ---------------------------------------------------------

def apply_parquet_transformations(
    dataset_id: str,
    request: TransformationRequest,
) -> dict:
    """Create and publish a new transformed dataset."""

    source_path = get_dataset_path(dataset_id)

    if source_path is None or not source_path.exists():
        raise FileNotFoundError(
            "Source dataset was not found."
        )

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
        plan = _build_transformation_plan(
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
                "Transformation output file was not created."
            )

        actual_schema = _describe(
            connection,
            f"SELECT * FROM read_parquet({_sql_string(str(temp_path))})",
        )

        actual_rows = _count(
            connection,
            f"""
            SELECT COUNT(*)
            FROM read_parquet({_sql_string(str(temp_path))})
            """,
        )

        if actual_rows != plan["final_rows"]:
            raise RuntimeError(
                "Transformed dataset row count does not match preview."
            )

        original_filename = source_metadata.get(
            "filename",
            "dataset",
        )

        original_path = Path(original_filename)

        filename = (
            f"{original_path.stem}_transformed"
            f"{original_path.suffix or '.parquet'}"
        )

        output_columns = [
            item["name"] for item in actual_schema
        ]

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
            "transformation_summary": _build_preview(plan),
        }

    except Exception:
        for path in (temp_path, final_path, metadata_path):
            if path is not None and path.exists():
                path.unlink()

        raise

    finally:
        connection.close()
